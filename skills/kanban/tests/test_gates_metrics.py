"""Selftest: Definition of Ready and Done, approvals, notifications, metrics, card stories."""

import contextlib
import io
import json
import os
import re
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from datetime import date

from kanban.base import BoardError, git
from kanban.cards import _bell, _desktop, notify, notify_log
from kanban.cli import run
from kanban.config import DEFAULTS, DONE_ITEMS, READY_ITEMS, RELEASES_URL, check_setup, load_config, semver, update_check
from kanban.flow import pane_data
from kanban.metrics import flow_metrics, metrics_cache_path, metrics_text
from kanban.model import Board
from kanban.scratchpad import gaps
from kanban.story import card_story
from kanban.web import WEB, make_server
from .support import KANBAN_DIR, patch


def check_12_definition_of_ready_gate_before_bu(cap, git_repo, read, write):
        # Definition of Ready (gate before build) and Definition of Done (ship, approval ship)
        assert DEFAULTS["ready"] == ["size", "accept"] and DEFAULTS["done"] == ["tests", "checks", "release"]
        dd_head = '- **Dd** (asked 2026-01-01) \u2014 user: "x". Size: %s. Phase: %s. Branch: `feat/dd`. Scratchpad: `docs/superpowers/scratchpads/dd.md`.\n%s'
        dd_board = "# P\n\nBoard: running\n\n## Doing\n\n%s\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"
        dd_accept = "  Accept: a works; b works.\n"

        def dd_repo(size="small", phase="build", accept=dd_accept, config=None, pad=""):
            files = {"backlog.md": dd_board % (dd_head % (size, phase, accept)), "docs/superpowers/scratchpads/dd.md": "# Scratchpad: Dd\n\n## Branch\n\nfeat/dd\n\n" + pad}
            if config is not None:
                files[".claude/kanban.json"] = json.dumps(config)
            return git_repo(files)
        good_pad = "## Evidence\n\n- Tests: `make test` -> 12 passed (on abc1234)\n- Diff: 1 file\n- [x] a works \u2014 ran\n- [x] b works \u2014 ran\n\n## Release\n\nDd now works.\n"
        code, out = cap(["gate"], dd_repo())
        assert code == 0 and "Go on." in out, "sized card with Accept passes the default ready checklist: " + out
        code, out = cap(["gate"], dd_repo(accept=""))
        assert code == 1 and out == "Not ready: no Accept line (write it at sizing)\n", out
        code, out = cap(["gate"], dd_repo(size="?"))
        assert code == 1 and out.startswith("Not ready: not sized") and "Accept" not in out, out
        code, out = cap(["gate"], dd_repo(size="?", accept=""))
        assert code == 1 and "not sized" in out and "no Accept line" in out, "every missing item is named: " + out
        assert cap(["gate"], dd_repo(accept="", phase="intake"))[0] == 0, "ready is checked only at the build phase"
        assert cap(["gate"], dd_repo(size="?", accept="", config={"ready": []}))[0] == 0, "an empty ready list turns the check off"
        code, out = cap(["gate"], dd_repo(size="?", accept="", config={"ready": ["accept"]}))
        assert code == 1 and "no Accept line" in out and "not sized" not in out, "a trimmed list checks only what is left: " + out
        assert cap(["gate"], dd_repo(accept="  Accept: \"q\".\n"))[0] == 1, "an invalid Accept line is not ready"
        # done: each item refused on its own, then all met
        for pad, want, absent in (("", ("tests", "checks", "release"), ()),
                                  (good_pad.replace("- Tests: `make test` -> 12 passed (on abc1234)\n", ""), ("tests",), ("checks", "release")),
                                  (good_pad.replace("- Tests: `make test` -> 12 passed", "- Tests: `make test` -> 2 failed"), ("tests",), ("checks", "release")),
                                  (good_pad.replace("- [x] b works \u2014 ran\n", ""), ("checks",), ("tests", "release")),
                                  (good_pad.replace("Dd now works.", "none"), ("release",), ("tests", "checks"))):
            d = dd_repo(pad=pad)
            code, out = cap(["approval", "dd", "ship"], d)
            assert code != 0 and "cannot ship: not done: " in out, (want, code, out)
            for item in want:
                assert "%s: " % item in out, (item, out)
            for item in absent:
                assert "%s: " % item not in out, (item, out)
        assert "1 of 2 Accept items" in cap(["approval", "dd", "ship"], dd_repo(pad=good_pad.replace("- [x] b works \u2014 ran\n", "")))[1]
        code, out = cap(["approval", "dd", "ship"], dd_repo(pad=good_pad))
        assert code == 0 and "not done" not in out, "all done items met: " + out
        assert cap(["approval", "dd", "ship"], dd_repo(config={"done": []}))[0] == 0, "an empty done list turns the check off"
        code, out = cap(["approval", "dd", "ship"], dd_repo(config={"done": ["release"]}, pad=good_pad.replace("Dd now works.", "")))
        assert code != 0 and "release: " in out and "tests: " not in out, out
        # the real starting state: this repo's backlog.md, a Doing card that is sized and has Accept
        real_backlog = os.path.join(KANBAN_DIR, "..", "..", "backlog.md")
        if os.path.isfile(real_backlog):
            real = read(real_backlog)
            for sec, body in (("Doing", "\n" + dd_head % ("small", "build", dd_accept) + "\n"), ("Ready for review", "\n"), ("QA", "\n")):  # whatever the live board holds, only the inserted card is in flight
                real = re.sub(r"(?s)(^## %s\n).*?(?=^## )" % sec, lambda m: m.group(1) + body, real, count=1, flags=re.M)
            assert dd_head % ("small", "build", dd_accept) in real, "the real backlog has a Doing section to fill"
            d = git_repo({"backlog.md": real, "docs/superpowers/scratchpads/dd.md": "# Scratchpad: Dd\n"})
            code, out = cap(["gate"], d)
            assert code == 0 and "Go on." in out, "the real board passes ready for a sized card with Accept: " + out
            d = git_repo({"backlog.md": real.replace(dd_accept, ""), "docs/superpowers/scratchpads/dd.md": "# Scratchpad: Dd\n"})
            assert cap(["gate"], d)[0] == 1, "and refuses it without Accept"
        base_cfg = {"framework": "none", "models": {"orchestrator": {"model": "sonnet"}}}
        for key, known in (("ready", READY_ITEMS), ("done", DONE_ITEMS)):
            assert key not in check_setup(base_cfg)[0], "an absent list is left out, so the saved value stays"
            assert check_setup({**base_cfg, key: []})[0][key] == [], "an empty list is kept: it turns the check off"
            assert check_setup({**base_cfg, key: [known[-1], known[0]]})[0][key] == [known[0], known[-1]], "kept in the built-in order"
            for bad in (["nope"], "size", [1], [known[0], "x"], {"a": 1}):
                try:
                    check_setup({**base_cfg, key: bad})
                except BoardError as e:
                    assert str(e).startswith(key + " must be a list of: "), e
                else:
                    raise AssertionError("check_setup accepted %s=%r" % (key, bad))
        setup_js, setup_html = read(os.path.join(WEB, "setup.js")), read(os.path.join(WEB, "setup.html"))
        for key, box in (("ready", "ready-list"), ("done", "done-list")):
            assert 'id="%s"' % box in setup_html and 'id="err-%s"' % key in setup_html and '"%s"' % box in setup_js and "%s: Array" % key in setup_js, key

        # approval gates: the card waits on the user unless the gate is off or approved
        ag_card = ('- **Ag** (asked 2026-01-01) \u2014 user: "x". Size: small. Phase: build. Branch: `feat/ag`. '
                   'Scratchpad: `docs/superpowers/scratchpads/ag.md`.\n  Prompt: P.\n')
        ag_board = "# P\n\nBoard: running\n\n## Doing\n\n" + ag_card + "\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"

        def ag_repo(gates, files=("a.txt",), approved=""):
            d = git_repo({"backlog.md": ag_board.replace("\n## Backlog", approved + "\n## Backlog", 1) if approved else ag_board, "a0.txt": "0\n"})
            git(d, "checkout", "-q", "-b", "feat/ag")
            for f in files:
                write("x\n", os.path.join(d, f))
            git(d, "add", "-A")
            git(d, "commit", "-qm", "work")
            git(d, "checkout", "-q", "main")
            if gates is not None:
                write(json.dumps({"gates": gates, "ready": [], "done": []}), os.path.join(d, ".claude", "kanban.json"))
            return d
        d = ag_repo(None)
        assert load_config(d)["gates"] == [] and cap(["approval", "ag", "ship"], d)[0] == 0, "no gates: pass"
        assert "approve" not in read(os.path.join(d, "backlog.md")), "nothing written"
        d = ag_repo(["ship"])
        code, out = cap(["approval", "ag", "ship", "--why", "release v1"], d)
        bl = read(os.path.join(d, "backlog.md"))
        assert code == 1 and "Waits on you: approve ship" in out, (code, out)
        assert bl.split("## Blocked")[1].count("**Ag**") == 1 and "**Ag**" not in bl.split("## Blocked")[0].split("## Doing")[1], bl
        assert "Waits on you: approve ship \u2014 release v1." in bl and "Branch: `feat/ag`" in bl and "Prompt: P." in bl, bl
        assert git(d, "log", "-1", "--format=%s").stdout.startswith("backlog.md: Ag blocked"), git(d, "log", "-1").stdout
        assert cap(["approval", "ag", "spec"], ag_repo(["ship"]))[0] == 0, "an unlisted gate passes"
        assert cap(["approval", "ag", "bogus"], d)[0] == 2 and cap(["approval", "../x", "ship"], d)[0] == 2, "errors exit 2, not 1"
        assert cap(["approval", "zz", "ship"], d)[0] == 2, "not the Doing card is an error"
        d = ag_repo(["ship"], approved="  Approved (you, 2026-11-28): ship\n")
        assert cap(["approval", "ag", "ship"], d)[0] == 0 and "Blocked" not in cap(["approval", "ag", "ship"], d)[1], "approved passes"

        # notifications: logged always, delivered only when kanban.json asks; card text never reaches a shell
        sent = {"bell": 0, "desktop": []}
        real_bell, real_desktop = _bell, _desktop
        patch("_bell", lambda: sent.__setitem__("bell", sent["bell"] + 1))
        patch("_desktop", lambda t, m: sent["desktop"].append((t, m)))
        try:
            d = ag_repo(None)
            nlog = notify_log(d)
            assert nlog == os.path.join(os.path.realpath(d), ".git", "kanban-notify.jsonl"), nlog
            assert load_config(d)["notify"] == {"desktop": False, "bell": False, "command": ""}, "off by default"
            assert cap(["notify", "shipped", "T1", "--detail", "v1"], d)[0] == 0
            row = json.loads(read(nlog).splitlines()[-1])
            assert (row["event"], row["title"], row["detail"]) == ("shipped", "T1", "v1") and row["ts"] > 0
            assert sent == {"bell": 0, "desktop": []}, "disabled by default does nothing else"
            assert cap(["notify", "bogus", "T"], d)[0] == 1
            assert len(read(nlog).splitlines()) == 1, "unknown event not logged"
            for i in range(450):
                notify(d, "blocked", "n%d" % i)
            lines = read(nlog).splitlines()
            assert len(lines) <= 400 and [json.loads(l)["title"] for l in lines[-200:]] == ["n%d" % i for i in range(250, 450)], "trimmed lazily, last 200 intact"
            write(json.dumps({"notify": {"bell": True, "desktop": True, "command": "printf '%s|%s|%s' \"$KANBAN_EVENT\" \"$KANBAN_TITLE\" \"$KANBAN_DETAIL\" > out.txt; touch pwned"}}),
                  os.path.join(d, ".claude", "kanban.json"))
            evil = "x $(touch hacked); `touch hacked2` \"; touch hacked3 #"
            notify(d, "blocked", evil, "a'b")
            assert sent["bell"] == 1 and sent["desktop"] == [("Kanban: blocked", evil + ": a'b")], sent
            assert read(os.path.join(d, "out.txt")) == "blocked|%s|a'b" % evil, "card text arrives only through env vars"
            assert not any(os.path.exists(os.path.join(d, f)) for f in ("hacked", "hacked2", "hacked3")), "no shell interpolation"
            assert os.path.exists(os.path.join(d, "pwned")), "the user's own command ran"
            write(json.dumps({"notify": {"command": "exec sleep 5"}}), os.path.join(d, ".claude", "kanban.json"))
            t0 = time.time()
            notify(d, "shipped", "slow", timeout=0.3)
            assert time.time() - t0 < 3 and json.loads(read(nlog).splitlines()[-1])["title"] == "slow", "timeout handled, event kept"
            write(json.dumps({"notify": {"command": "exit 3"}}), os.path.join(d, ".claude", "kanban.json"))
            assert cap(["notify", "shipped", "failing"], d)[0] == 0, "a failing command never fails the board"
            # the approval gate logs a gate event
            d = ag_repo(["ship"])
            assert cap(["approval", "ag", "ship"], d)[0] == 1
            row = json.loads(read(notify_log(d)).splitlines()[-1])
            assert (row["event"], row["title"]) == ("gate", "Ag") and "approve ship" in row["detail"], row
            # /api/digest: token, since filter
            import urllib.error
            import urllib.request
            dsrv, dtok = make_server(d, False)
            threading.Thread(target=dsrv.serve_forever, daemon=True).start()
            try:
                def dcall(path, header=True):
                    req = urllib.request.Request("http://127.0.0.1:%d%s" % (dsrv.server_address[1], path), headers={"X-Token": dtok} if header else {})
                    try:
                        with urllib.request.urlopen(req) as r:
                            return r.status, json.loads(r.read())
                    except urllib.error.HTTPError as e:
                        return e.code, json.loads(e.read())
                assert dcall("/api/digest", header=False)[0] == 403, "digest needs the token"
                st, dg = dcall("/api/digest")
                assert st == 200 and [e["event"] for e in dg["events"]] == ["gate"] and dg["now"] >= dg["events"][0]["ts"], dg
                assert dcall("/api/digest?since=%s" % dg["now"])[1]["events"] == [], "nothing after now"
                assert dcall("/api/digest?since=junk")[1]["events"] == dg["events"], "junk since means everything"
                notify(d, "shipped", "Later")
                assert [e["title"] for e in dcall("/api/digest?since=%s" % dg["now"])[1]["events"]] == ["Later"]
            finally:
                dsrv.shutdown()
                dsrv.server_close()
        finally:
            patch("_bell", real_bell)
            patch("_desktop", real_desktop)
        assert cap(["approval", "ag", "spec"], ag_repo(["spec"], approved="  Approved (you, 2026-11-28): ship\n"))[0] == 1, "another gate's approval does not count"
        for files, hit in ((("package-lock.json",), 1), (("src/requirements-dev.txt",), 1), (("go.mod",), 1), (("a.txt",), 0)):
            code, out = cap(["approval", "ag", "dependency"], ag_repo(["dependency"], files))
            assert code == hit, (files, code, out)
        for files, hit in ((("db/migrations/001.py",), 1), (("q.sql",), 1), (("db/migrate/x.rb",), 1), (("src/migration.py",), 0)):
            code, out = cap(["approval", "ag", "migration"], ag_repo(["migration"], files))
            assert code == hit, (files, code, out)
        assert cap(["approval", "ag", "dependency"], ag_repo(["spec"], ("package.json",)))[0] == 0, "dependency gate off"
        # terminal approve: same move as the web Approve; a quote that says "Waits on you" does not count
        d = ag_repo(["ship"])
        cap(["approval", "ag", "ship"], d)
        assert cap(["approve", "ag", "bogus"], d)[0] == 1 and cap(["approve", "ag", "spec"], d)[0] == 1, "wrong gate refused"
        code, out = cap(["approve", "ag", "ship"], d)
        bl = read(os.path.join(d, "backlog.md"))
        assert code == 0 and bl.split("## Backlog")[1].split("## Blocked")[0].count("**Ag**") == 1, (code, out, bl)
        assert "Approved (you, %s): ship" % date.today().isoformat() in bl and "Waits on you" not in bl, bl
        assert cap(["approve", "ag", "ship"], d)[0] == 1, "no longer blocked"
        assert cap(["approval", "ag", "ship"], d)[0] == 2, "not in Doing: an error, not Blocked"
        code, out = cap(["pick"], d)
        assert out == 'Resume: "Ag" (Phase: build)\n', out

        # flow metrics: derived from backlog.md history with set commit dates; no per-card git calls
        T0 = 1793491200  # 2026-11-01 00:00 UTC

        def fm_commit(d, hours, files, msg="board"):
            for rel, body in files.items():
                write(body, os.path.join(d, rel))
            env = dict(os.environ, GIT_AUTHOR_DATE="%d +0000" % (T0 + hours * 3600), GIT_COMMITTER_DATE="%d +0000" % (T0 + hours * 3600))
            subprocess.run(["git", "-C", d, "add", "-A"], check=True, env=env)
            subprocess.run(["git", "-C", d, "commit", "-q", "--allow-empty", "-m", msg], check=True, env=env)

        def fm_board(doing="", backlog="", blocked="", shipped=""):
            return "# P\n\nBoard: running\n\n## Doing\n\n%s\n## Backlog\n\n%s\n## Blocked\n\n%s\n## Shipped\n\n%s\n" % (doing, backlog, blocked, shipped)

        def fm_card(t, extra=""):
            return '- **%s** (asked 2026-11-01) \u2014 user: "x". Size: small.%s\n' % (t, extra)

        def fm_ship(t, slug):
            return "- **%s** \u2014 v0.1.0 (2026-11-02): done. Story: `docs/superpowers/cards/%s.md`.\n" % (t, slug)

        fm = git_repo({"backlog.md": fm_board(backlog=fm_card("A") + fm_card("B"))})
        fm_commit(fm, 0, {"backlog.md": fm_board(backlog=fm_card("A") + fm_card("B"), shipped="")})
        fm_commit(fm, 1, {"backlog.md": fm_board(doing=fm_card("A"), backlog=fm_card("B"))})
        fm_commit(fm, 11, {"backlog.md": fm_board(backlog=fm_card("B"), blocked=fm_card("A"))})
        fm_commit(fm, 15, {"backlog.md": fm_board(doing=fm_card("A"), backlog=fm_card("B"))})
        story = lambda fix: "# S\n\n## Done\n\n- build \u2014 abc\n%s\n## Notes\n\n- fix in notes does not count\n" % ("- fix wave \u2014 def\n" if fix else "")
        fm_commit(fm, 25, {"backlog.md": fm_board(doing=fm_card("B"), shipped=fm_ship("A", "a")), "docs/superpowers/cards/a.md": story(True)})
        fm_commit(fm, 27, {"backlog.md": fm_board(shipped=fm_ship("B", "b") + fm_ship("A", "a")), "docs/superpowers/cards/b.md": story(False)})
        fm_commit(fm, 30, {"backlog.md": fm_board(backlog=fm_card("B") + fm_card("C", " Follow-up of: `docs/superpowers/cards/a.md` (v0.1.0). Kind: bug."), shipped=fm_ship("A", "a"))})
        fm_commit(fm, 31, {"CHANGELOG.md": "# C\n\n## [0.1.0] - 2026-11-02\n\n### Reverted\n- x\n\n## [0.0.1] - 2026-11-01\n\n### Removed\n- y\n"}, "Revert: x")
        calls = []
        real_git = git
        patch("git", lambda r, *a, **k: (calls.append(a), real_git(r, *a, **k))[1])
        try:
            m = flow_metrics(fm, 30, now=T0 + 40 * 3600)
        finally:
            patch("git", real_git)
        assert sum(1 for a in calls if "-p" in a) == 1, "one history pass, not a git call per card: %s" % calls
        w = m["window"]
        assert w["shipped"]["n"] == 2 and w["cycle"]["n"] == 2, w
        assert w["cycle"]["median"] == 13 * 3600 and w["cycle"]["p85"] == 24 * 3600, w["cycle"]
        assert w["blocked"]["seconds"] == 4 * 3600 and abs(w["blocked"]["share"] - 14400 / 93600) < 0.001, w["blocked"]
        assert w["fix_rounds"]["n"] == 1 and w["fix_rounds"]["with_fix"] == 1 and w["fix_rounds"]["rate"] == 1.0, w["fix_rounds"]
        assert w["reopened"]["count"] == 2, w["reopened"]  # B back in Backlog, A cited by a follow-up card (B has no story line now: not counted in fix rounds)
        assert w["rollbacks"]["count"] == 2 and w["rollbacks"]["n"] == 2, w["rollbacks"]
        assert w["rollbacks"]["text"] == "2 rollbacks in 2 releases", w["rollbacks"]  # Removed is not a rollback
        assert metrics_cache_path(fm).startswith(os.path.realpath(os.path.join(fm, ".git"))) or metrics_cache_path(fm).startswith(os.path.join(fm, ".git")), metrics_cache_path(fm)
        assert not os.path.exists(os.path.join(fm, ".claude", "kanban-metrics.json")), "no cache file in the working tree"
        assert git(fm, "status", "--porcelain").stdout.strip() == "", git(fm, "status", "--porcelain").stdout
        assert w["shipped"]["per_week"] == round(2 / (7 / 7), 2), "span is first ship to now, at least a week: %s" % w["shipped"]
        assert all(v["few"] for v in w.values()) and m["all"]["shipped"]["n"] == 2, "under 5 cards: too few"
        assert "too few cards" in metrics_text(m) and "n=2" in metrics_text(m)
        assert flow_metrics(fm, 1, now=T0 + 100 * 3600)["window"]["shipped"]["n"] == 0, "outside the window"
        head1 = json.load(open(metrics_cache_path(fm)))["head"]
        fm_commit(fm, 33, {"backlog.md": fm_board(backlog=fm_card("B"), shipped=fm_ship("A", "a"))})
        flow_metrics(fm, 30, now=T0 + 40 * 3600)
        cached = json.load(open(metrics_cache_path(fm)))
        assert cached["head"] != head1 and cached["head"] == git(fm, "log", "-1", "--format=%H", "--", "backlog.md").stdout.strip(), "new commit rebuilds the cache"
        code, out = cap(["metrics", "--json", "--days", "30"], fm)
        assert code == 0 and set(json.loads(out)["window"]) == {"shipped", "cycle", "blocked", "fix_rounds", "reopened", "rollbacks"}, out
        code, out = cap(["metrics"], fm)
        assert code == 0 and "Cycle time" in out and "Last 30 days" in out, out
        assert cap(["metrics", "--days", "x"], fm)[0] == 1

        # a title in Shipped and Backlog/Doing at once: reopened, and the second cycle is measured; exact-path follow-ups
        fr = git_repo({"backlog.md": fm_board()})
        fm_commit(fr, 0, {"backlog.md": fm_board(doing=fm_card("D"))})
        fm_commit(fr, 10, {"backlog.md": fm_board(shipped=fm_ship("D", "d")), "docs/superpowers/cards/d.md": "# S\n\n## Done\n\n- review fix \u2014 a\n"})
        fm_commit(fr, 20, {"backlog.md": fm_board(backlog=fm_card("D") + fm_card("Sub", " Follow-up of: `docs/superpowers/cards/dx.md` (v0.1.0)."), shipped=fm_ship("D", "d"))})
        fm_commit(fr, 30, {"backlog.md": fm_board(doing=fm_card("D"), shipped=fm_ship("D", "d"))})
        fm_commit(fr, 36, {"backlog.md": fm_board(shipped=fm_ship("D", "d").replace("**D**", "~~**D**~~"))})
        r = flow_metrics(fr, 30, now=T0 + 40 * 3600)["all"]
        assert r["shipped"]["n"] == 2 and r["cycle"]["n"] == 2 and r["reopened"]["count"] == 1, r
        assert r["cycle"]["median"] == 8 * 3600 and r["cycle"]["p85"] == 10 * 3600, r["cycle"]
        assert r["fix_rounds"]["n"] == 2 and r["fix_rounds"]["with_fix"] == 2, "story_fixed matches 'review fix'; a struck Shipped line still has its story"

        # user words that merely contain "Follow-up of: `...`" never count as a follow-up
        fw = git_repo({"backlog.md": fm_board()})
        fm_commit(fw, 0, {"backlog.md": fm_board(doing=fm_card("E"))})
        fm_commit(fw, 10, {"backlog.md": fm_board(shipped=fm_ship("E", "e")), "docs/superpowers/cards/e.md": "# S\n"})
        words = '- **Talk** (asked 2026-11-01) \u2014 user: "Follow-up of: `docs/superpowers/cards/e.md` hi". Size: small.\n'
        fm_commit(fw, 20, {"backlog.md": fm_board(backlog=words, shipped=fm_ship("E", "e"))})
        assert flow_metrics(fw, 30, now=T0 + 40 * 3600)["all"]["reopened"]["count"] == 0, "words are not a follow-up field"
        fm_commit(fw, 25, {"backlog.md": fm_board(backlog=fm_card("Real", " Follow-up of: `docs/superpowers/cards/e.md` (v0.1.0)."), shipped=fm_ship("E", "e"))})
        assert flow_metrics(fw, 30, now=T0 + 40 * 3600)["all"]["reopened"]["count"] == 1, "the parsed field counts"

        gp = git_repo({"backlog.md": "# Project\n\nBoard: paused\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"
                                     "- **Old card** — v0.3.0 (2026-11-28): did it. Story: `docs/superpowers/cards/old.md`.\n"})
        assert not any("Old card" in m for m in gaps(Board(gp))), gaps(Board(gp))
        return d, r, urllib


def check_13_card_story_and_archive_regressions(cap, read, sample, shutil, write):
    # card_story and archive regressions: a huge prompt ends within the cap; a Shipped slug past 40 resolves;
    # the timeline sorts by absolute time; archive --from a commit without backlog.md fails and writes nothing
    extra = []
    try:
        def mkrepo():
            r = os.path.realpath(tempfile.mkdtemp())
            extra.append(r)
            git(r, "init", "-q", "-b", "main")
            for a in (["config", "user.email", "t@example.com"], ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
                git(r, *a)
            return r

        def story_or_none(root, slug):
            try:
                return card_story(root, slug)
            except BoardError:
                return None

        hr = mkrepo()
        plan = "# Plan\n\n" + "".join("### Task %d: %s\n\nx\n\n" % (n, ("t%05d " % n) + "x" * 52) for n in range(1, 4001))
        write("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n- **Huge card** (asked 2026-01-01) — user: \"big\". Size: small. "
              "Plan: `docs/superpowers/plans/huge.md`.\n  Prompt: Big.\n\n## Blocked\n\n## Shipped\n\n", os.path.join(hr, "backlog.md"))
        write(plan, os.path.join(hr, "docs/superpowers/plans/huge.md"))
        git(hr, "add", "-A")
        git(hr, "commit", "-qm", "start")
        got = {}
        th = threading.Thread(target=lambda: got.update(r=card_story(hr, "huge-card")), daemon=True)
        th.start()
        th.join(5)
        assert not th.is_alive(), "card_story hangs on a Backlog card with a 4000-task plan"
        assert len(json.dumps(got["r"]).encode()) <= 65536 and got["r"]["truncated"] is True, len(json.dumps(got["r"]).encode())

        sr = mkrepo()
        shipped = "".join("- **Card %d** — v0.1.%d (2026-11-28): did %d. Story: `docs/superpowers/cards/card%d.md`.\n" % (n, 46 - n, n, n)
                          for n in range(1, 46))
        write("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n" + shipped, os.path.join(sr, "backlog.md"))
        write("# Scratchpad: Card 45\n\n## Done\n\n- old one\n\n", os.path.join(sr, "docs/superpowers/cards/card45.md"))
        git(sr, "add", "-A")
        git(sr, "commit", "-qm", "start")
        old = story_or_none(sr, "card45")
        assert old is not None and old["column"] == "shipped" and "old one" in old["sections"]["done"], old

        tr = mkrepo()
        write("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n- **Tl card** (asked 2026-01-01) — user: \"tl\". Size: small. "
              "Scratchpad: `docs/superpowers/scratchpads/tl.md`.\n  Prompt: Tl.\n\n## Blocked\n\n## Shipped\n\n", os.path.join(tr, "backlog.md"))
        write("# Scratchpad: Tl card\n\n## Done\n\n- start\n\n", os.path.join(tr, "docs/superpowers/scratchpads/tl.md"))
        git(tr, "add", "-A")
        git(tr, "commit", "-qm", "start")
        for when, msg in (("2026-11-28T10:00:00+05:00", "scratchpad: tl one"), ("2026-11-28T09:00:00+00:00", "scratchpad: tl two")):
            write("# Scratchpad: Tl card\n\n## Done\n\n- %s\n\n" % msg, os.path.join(tr, "docs/superpowers/scratchpads/tl.md"))
            env = dict(os.environ, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
            subprocess.run(["git", "-C", tr, "commit", "-qam", msg], env=env, check=True)
        subs = [t["subject"] for t in card_story(tr, "tl")["timeline"] if t["subject"].startswith("scratchpad: tl")]
        assert subs == ["scratchpad: tl two", "scratchpad: tl one"], subs

        gv = mkrepo()
        ab_back = ("# Project\n\nBoard: running\n\n## Doing\n\n- **Ab card** (asked 2026-01-01) — user: \"ship ab\". Size: small. "
                   "Scratchpad: `docs/superpowers/scratchpads/ab.md`.\n  Prompt: Ship ab.\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n")
        write(ab_back, os.path.join(gv, "backlog.md"))
        write("# Scratchpad: Ab card\n\n## Done\n\n- x\n\n", os.path.join(gv, "docs/superpowers/scratchpads/ab.md"))
        git(gv, "add", "-A")
        git(gv, "commit", "-qm", "start")
        git(gv, "rm", "-q", "backlog.md")
        git(gv, "commit", "-qm", "drop backlog")
        gone = git(gv, "rev-parse", "HEAD").stdout.strip()
        write(ab_back, os.path.join(gv, "backlog.md"))
        code, _ = cap(["archive", "ab", "--from", gone], gv)
        assert code == 1 and not os.path.exists(os.path.join(gv, "docs/superpowers/cards/ab.md")), code
        assert read(os.path.join(gv, "backlog.md")) == ab_back, "--from a commit without backlog.md changed backlog.md"
    finally:
        for r in extra:
            shutil.rmtree(r)
    # update check: semver, 24 h throttle, silence on errors
    assert semver("v0.10.0") > semver("0.9.0") and semver("0.2.0") == semver("v0.2.0") and semver("x") is None
    data = tempfile.mkdtemp()
    saved_env = {k: os.environ.get(k) for k in ("CLAUDE_PLUGIN_DATA", "KANBAN_NO_UPDATE_CHECK")}
    try:
        os.environ["CLAUDE_PLUGIN_DATA"] = data
        os.environ.pop("KANBAN_NO_UPDATE_CHECK", None)

        class Latest(BaseHTTPRequestHandler):
            def do_GET(self):
                body = b'{"tag_name": "v99.0.0"}'
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass
        assert RELEASES_URL == "https://api.github.com/repos/starskrime/openKanban/releases/latest", RELEASES_URL
        fake = ThreadingHTTPServer(("127.0.0.1", 0), Latest)
        threading.Thread(target=fake.serve_forever, daemon=True).start()
        try:
            url = "http://127.0.0.1:%d/" % fake.server_address[1]
            first = update_check(url)
            assert "v99.0.0 is available" in first and "/kanban update" in first
            assert update_check(url) == ""  # inside 24 h
            assert "available" in update_check(url, now=time.time() + 25 * 3600)  # a day later
        finally:
            fake.shutdown()
            fake.server_close()
        os.remove(os.path.join(data, "update-check"))
        assert update_check(url) == ""  # server gone: silent
        os.remove(os.path.join(data, "update-check"))
        os.environ["KANBAN_NO_UPDATE_CHECK"] = "1"
        assert update_check(url) == "" and not os.path.exists(os.path.join(data, "update-check"))
    finally:
        for k, v in saved_env.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        shutil.rmtree(data)
    # a slow pre-commit hook still commits; shipped keeps all 120 structured lines; status lists every shipped version
    nr = os.path.realpath(tempfile.mkdtemp())
    try:
        write(sample, os.path.join(nr, "backlog.md"))
        for args in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"],
                     ["config", "commit.gpgsign", "false"], ["add", "-A"], ["commit", "-qm", "start"]):
            subprocess.run(["git", "-C", nr] + args, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        pc_hook = os.path.join(nr, ".git", "hooks", "pre-commit")
        write("#!/bin/sh\nsleep 1.5\n", pc_hook)
        os.chmod(pc_hook, 0o755)
        t0 = time.monotonic()
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                code = run(["pause"], nr)
        finally:
            os.remove(pc_hook)
        assert time.monotonic() - t0 >= 1.4, "the commit waited for the slow hook"
        assert code == 0 and 'after "Alpha"' in read(os.path.join(nr, "backlog.md")), code
        assert git(nr, "status", "--porcelain").stdout == "" and not os.path.exists(os.path.join(nr, ".git", "index.lock")), "commit cut off"
        # instant: the pause commit path never passes a short timeout (a regression fails here without waiting)
        write(sample, os.path.join(nr, "backlog.md"))
        seen, real_run = [], subprocess.run
        subprocess.run = lambda *a, **k: (seen.append((a[0], k.get("timeout"))), real_run(*a, **k))[1]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                run(["pause"], nr)
        finally:
            subprocess.run = real_run
        commits = [t for c, t in seen if "commit" in c]
        assert commits and all(t is None or t >= 60 for t in commits), commits

        head = "# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"
        many = "".join("- **Card %d** — v1.%d.0 (2026-11-28): did %d. Story: `docs/superpowers/cards/card%d.md`.\n" % (n, n, n, n)
                       for n in range(1, 121))
        write(head + many, os.path.join(nr, "backlog.md"))
        assert len(pane_data(Board(nr))["shipped"]) == 120, len(pane_data(Board(nr))["shipped"])

        write(head + "- **Alpha** — v0.4.0 (2026-11-29): a. Story: `docs/superpowers/cards/a.md`.\n"
                     "- **Beta** — v0.3.0 (2026-11-28): b. Story: `docs/superpowers/cards/b.md`.\n\n"
                     "v0.2.0 (2026-11-27): x. v0.1.0 (2026-11-26): y.\n", os.path.join(nr, "backlog.md"))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            run(["status"], nr)
        assert all(v in out.getvalue() for v in ("0.4.0", "0.3.0", "0.2.0", "0.1.0")), out.getvalue()
    finally:
        shutil.rmtree(nr)
