"""Selftest: the web server and its routes."""

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from datetime import date

from kanban.base import common_file, git, project_name
from kanban.cards import add_event, board_cards, events_path, unread_events
from kanban.cli import run
from kanban.config import check_setup, load_config
from kanban.flow import pane_data
from kanban.lessons import lesson_id
from kanban.model import Board
from kanban.story import followups_of
from kanban.web import SETUP_IDLE, WEB, make_server, pid_file, serve, wait_setup
from .support import BOARD_PY, KANBAN_DIR, patch, wait_until


def check_03_web_a_real_server_on_an_ephemeral():
        # web: a real server on an ephemeral port, in its own repo; no browser
        import urllib.error
        import urllib.request
        web = os.path.realpath(tempfile.mkdtemp())
        return urllib, web


def check_04_setup(g, sample, urllib, web, write):
            for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"],
                      ["config", "commit.gpgsign", "false"]):
                g(*a, at=web)
            write(sample, os.path.join(web, "backlog.md"))
            g("add", "-A", at=web)
            g("commit", "-qm", "start", at=web)

            def call(srv, tok, path, body=None, header=True):
                req = urllib.request.Request("http://127.0.0.1:%d%s" % (srv.server_address[1], path),
                                             data=None if body is None else json.dumps(body).encode(),
                                             headers={"X-Token": tok} if header else {})
                try:
                    with urllib.request.urlopen(req) as r:
                        return r.status, json.loads(r.read())
                except urllib.error.HTTPError as e:
                    return e.code, json.loads(e.read())

            def raw(srv, path, headers=None):
                req = urllib.request.Request("http://127.0.0.1:%d%s" % (srv.server_address[1], path), headers=headers or {})
                try:
                    with urllib.request.urlopen(req) as r:
                        return r.status, r.headers, r.read()
                except urllib.error.HTTPError as e:
                    return e.code, e.headers, e.read()

            srv, tok = make_server(web, False)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            return call, raw, srv, tok


def check_05_setup(alpha, call, g, raw, read, sample, shutil, srv, tok, web, write):
                st, h, body = raw(srv, "/", {})
                assert st == 200 and h["Content-Type"].startswith("text/html"), (st, h)
                assert h["Content-Security-Policy"] == "default-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'", h["Content-Security-Policy"]
                assert h["X-Content-Type-Options"] == "nosniff"
                assert h["Referrer-Policy"] == "no-referrer", h["Referrer-Policy"]
                st, h, body = raw(srv, "/app.css", {})
                assert st == 200 and h["Content-Type"].startswith("text/css"), (st, h)
                assert raw(srv, "/nope.js", {})[0] == 404
                st, h, body = raw(srv, "/api/board?token=" + tok)
                assert st == 403 and h["X-Content-Type-Options"] == "nosniff", (st, h)
                assert call(srv, tok, "/api/board?token=" + tok, header=False)[0] == 403, "token in the query is not accepted"
                assert call(srv, tok, "/api/board", header=False)[0] == 403, "no token, no answer"
                assert call(srv, tok, "/api/board")[1]["project"] == os.path.basename(web)
                with tempfile.TemporaryDirectory() as pn:
                    subprocess.run(["git", "-C", pn, "init", "-q"], check=True)
                    assert project_name(pn) == os.path.basename(pn), "no remote falls back to the folder name"
                    for url in ("https://github.com/o/openKanban.git", "git@github.com:o/openKanban.git",
                                "https://github.com/o/openKanban/", "ssh://git@h/o/openKanban"):
                        subprocess.run(["git", "-C", pn, "remote", "remove", "origin"], stderr=subprocess.DEVNULL)
                        subprocess.run(["git", "-C", pn, "remote", "add", "origin", url], check=True)
                        assert project_name(pn) == "openKanban", (url, project_name(pn))
                    for url, want in (("https://u:t@h/o/openKanban.git", "openKanban"),
                                      ("/srv/x/openKanban/.git", "openKanban"),
                                      ("https://h/o/openKanban.git?x=1#y", "openKanban"),
                                      ("https://h/o/%C3%A9t%C3%A9.git", "\u00e9t\u00e9"),
                                      ("https://u:tok@host", None), ("https://u:tok@host:8443", None),
                                      ("ssh://h:2222/", None)):
                        subprocess.run(["git", "-C", pn, "remote", "remove", "origin"], stderr=subprocess.DEVNULL)
                        subprocess.run(["git", "-C", pn, "remote", "add", "origin", url], check=True)
                        got = project_name(pn)
                        assert got == (want or os.path.basename(pn)), (url, got)
                        assert "@" not in got and "u:tok" not in got, (url, got)
                assert call(srv, "wrong", "/api/board")[0] == 403
                st, mm = call(srv, tok, "/api/metrics")
                assert st == 200 and "window" in mm and "all" in mm, (st, mm)
                assert call(srv, tok, "/api/metrics", header=False)[0] == 403, "metrics need the token like the other GETs"
                assert [c["title"] for c in call(srv, tok, "/api/board")[1]["backlog"]] == ["Held", "Beta"]
                assert call(srv, tok, "/api/board")[1]["pickable"] is True, "a Backlog card without HOLD is pickable"
                write(sample.replace('- **Beta** (asked 2026-01-01) — user: "do not HOLD". Size: small. Phase: intake.\n', ""), os.path.join(web, "backlog.md"))
                assert call(srv, tok, "/api/board")[1]["pickable"] is False, "only HOLD cards in Backlog: nothing to pick"
                write(sample, os.path.join(web, "backlog.md"))
                # graph button: /graph serves graphify's own page only when graphify is on PATH and the page exists
                real_which = shutil.which
                strict = "default-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
                try:
                    shutil.which = lambda name, *a, **k: None if name == "graphify" else real_which(name, *a, **k)
                    assert call(srv, tok, "/api/board")[1].get("graph") is False
                    assert raw(srv, "/graph?token=" + tok, {})[0] == 404
                    os.makedirs(os.path.join(web, "graphify-out"), exist_ok=True)
                    with open(os.path.join(web, "graphify-out", "graph.html"), "w") as f:
                        f.write("<html>hi</html>")
                    assert call(srv, tok, "/api/board")[1].get("graph") is False, "no graphify on PATH, no button"
                    shutil.which = lambda name, *a, **k: "/usr/local/bin/graphify" if name == "graphify" else real_which(name, *a, **k)
                    assert call(srv, tok, "/api/board")[1].get("graph") is True
                    st, h, body = raw(srv, "/graph?token=" + tok, {})
                    assert st == 200 and h["Content-Type"].startswith("text/html") and b"hi" in body, (st, h)
                    script_src = h["Content-Security-Policy"].split("script-src")[1].split(";")[0]
                    assert "https://unpkg.com" in script_src, h["Content-Security-Policy"]
                    assert "sandbox allow-scripts" in h["Content-Security-Policy"], h["Content-Security-Policy"]
                    assert "allow-same-origin" not in h["Content-Security-Policy"], h["Content-Security-Policy"]
                    assert h["Referrer-Policy"] == "no-referrer", h
                    assert raw(srv, "/", {})[1]["Content-Security-Policy"] == strict, "the other pages keep the strict CSP"
                    assert raw(srv, "/graph", {})[0] == 403, "no token, no graph"
                    assert raw(srv, "/graph?token=wrong", {})[0] == 403, "wrong token, no graph"
                    assert raw(srv, "/graph?token=" + tok, {"Host": "evil.example:1"})[0] == 403, "bad host"
                finally:
                    shutil.which = real_which
                assert call(srv, tok, "/api/move", {"title": "Beta", "from": "backlog", "to": "blocked", "reason": "later"})[0] == 200
                assert [c.title for c in Board(web).cards("Blocked")] == ["Gamma", "Beta"]
                assert g("log", "-1", "--format=%s", at=web) == "backlog.md: Beta moved to Blocked (web)"
                assert call(srv, tok, "/api/move", {"title": "Beta", "from": "blocked", "to": "backlog-top"})[0] == 200
                assert [c.title for c in Board(web).cards("Backlog")] == ["Beta", "Held"], "top of Backlog"
                assert "Carried" in read(os.path.join(web, "backlog.md")) and g("status", "--short", "backlog.md", at=web) == ""
                head_before = g("rev-list", "--count", "HEAD", at=web)
                st, body = call(srv, tok, "/api/move", {"title": "Beta", "from": "backlog", "to": "backlog-top"})
                assert st == 200 and "already" in body.get("message", "").lower() and g("rev-list", "--count", "HEAD", at=web) == head_before, (st, body)
                for title in ("Alpha", "Carried", "Nobody"):
                    assert call(srv, tok, "/api/move", {"title": title, "from": "backlog", "to": "blocked"})[0] == 400, title
                assert call(srv, tok, "/api/move", {"title": "Held", "from": "backlog", "to": "shipped"})[0] == 400
                with open(os.path.join(web, "backlog.md"), "a") as f:
                    f.write("\n")
                assert call(srv, tok, "/api/move", {"title": "Beta", "from": "backlog", "to": "blocked", "reason": "later"})[0] == 409, "uncommitted backlog.md"
                g("checkout", "--", "backlog.md", at=web)
                assert call(srv, tok, "/api/pause", {"now": True})[0] == 200 and Board(web).state == "paused"
                assert call(srv, tok, "/api/resume", {})[1]["ok"] is False and Board(web).state == "paused", "resume keeps its gap check"

                # events: printed once, then read
                first = unread_events(web)
                assert first.startswith("Changed on the web board: ") and "Beta" in first, first
                assert unread_events(web) == "", "events are printed once"

                # edit and remove: Backlog and Blocked only; validated; one commit each; announced to Claude
                bl = os.path.join(web, "backlog.md")

                def slug_of(title):
                    b = call(srv, tok, "/api/board")[1]
                    return next(c["slug"] for c in b["backlog"] + b["blocked"] if c["title"] == title)

                head = int(g("rev-list", "--count", "HEAD", at=web))
                beta = slug_of("Beta")
                assert call(srv, tok, "/api/edit", {"slug": beta, "title": "Beta renamed"})[0] == 200
                text = read(bl)
                assert '- **Beta renamed** (asked 2026-01-01) — user: "do not HOLD". Size: small. Phase: intake.' in text, text
                assert "**Beta**" not in text
                assert int(g("rev-list", "--count", "HEAD", at=web)) == head + 1, "one commit per edit"
                assert "edited" in unread_events(web), "the event says edited"
                assert [c["title"] for c in call(srv, tok, "/api/board")[1]["backlog"]] == ["Beta renamed", "Held"]

                held = slug_of("Held")
                assert call(srv, tok, "/api/edit", {"slug": held, "prompt": "Old prompt."})[0] == 200
                assert "\n  Prompt: Old prompt.\n" in read(bl), "a missing Prompt line is added"
                assert call(srv, tok, "/api/edit", {"slug": held, "prompt": 'Say "hi"\nthen stop.'})[0] == 200
                prompt_lines = [x for x in read(bl).splitlines() if x.startswith("  Prompt:")]
                assert len(prompt_lines) == 1 and '"' not in prompt_lines[0] and "Say hi" in prompt_lines[0], prompt_lines
                assert call(srv, tok, "/api/edit", {"slug": held, "prompt": ""})[0] == 200
                assert not any(x.startswith("  Prompt:") for x in read(bl).splitlines()), "an empty prompt removes the Prompt line"
                assert call(srv, tok, "/api/edit", {"slug": held, "prompt": "P2.", "accept": ["first\nline", "second"]})[0] == 200
                assert "\n  Prompt: P2.\n  Accept: first line; second\n" in read(bl), read(bl)
                assert call(srv, tok, "/api/board")[1]["backlog"][1]["accept"] == ["first line", "second"], call(srv, tok, "/api/board")[1]["backlog"]
                assert call(srv, tok, "/api/card?slug=" + held)[1]["accept"] == ["first line", "second"]
                before_acc = read(bl)
                for bad, msg in ((["a", "b", "c", "d"], "has 4 items"), (["x" * 201], "item 1 is 201 characters"), (["ok", 'say "hi"'], "item 2 has a double quote"), (["a;b"], "item 1 has a semicolon")):
                    st, ans = call(srv, tok, "/api/edit", {"slug": held, "accept": bad})
                    assert st == 400 and msg in ans["error"], (bad, st, ans)
                # a hand-written invalid line is shown whole, flagged, and an edit is refused rather than truncated
                write(before_acc.replace("  Accept: first line; second", '  Accept: a; b; c; d; say "hi"'), bl)
                git(web, "commit", "-qam", "hand-written accept")
                held_card = [c for c in call(srv, tok, "/api/board")[1]["backlog"] if c["slug"] == held][0]
                assert held_card["accept"] == ["a", "b", "c", "d", 'say "hi"'] and held_card["accept_invalid"] is True, held_card
                story = call(srv, tok, "/api/card?slug=" + held)[1]
                assert story["accept"] == ["a", "b", "c", "d", 'say "hi"'] and story["accept_invalid"] is True, story
                assert call(srv, tok, "/api/edit", {"slug": held, "accept": story["accept"]})[0] == 400
                assert '  Accept: a; b; c; d; say "hi"\n' in read(bl), "nothing was dropped"
                write(before_acc, bl)
                git(web, "commit", "-qam", "restore accept")
                for bad in (["a", "b", "c", "d"], ["x" * 201], ['say "hi"'], "text", [1], ["a;b"]):
                    assert call(srv, tok, "/api/edit", {"slug": held, "accept": bad})[0] == 400, bad
                assert call(srv, tok, "/api/edit", {"slug": held, "accept": ["x" * 200]})[0] == 200
                assert call(srv, tok, "/api/edit", {"slug": held, "accept": []})[0] == 200
                assert [x for x in read(bl).splitlines() if x.startswith("  Accept:")] == ["  Accept: it works."] and "  Prompt: P2." in read(bl), "an empty list removes the Accept line"

                head2 = int(g("rev-list", "--count", "HEAD", at=web))
                cur = slug_of("Beta renamed")
                for bad in ("", "a **b**", "two\nlines", "x" * 121, "Gamma"):
                    assert call(srv, tok, "/api/edit", {"slug": cur, "was": "Beta renamed", "title": bad})[0] == 400, repr(bad)
                assert int(g("rev-list", "--count", "HEAD", at=web)) == head2, "refused titles commit nothing"
                assert call(srv, tok, "/api/edit", {"slug": "alpha", "title": "Alpha 2"})[0] in (400, 409), "Doing is read-only"
                assert call(srv, tok, "/api/remove", {"slug": "alpha", "from": "doing"})[0] in (400, 409), "Doing is not removed"
                assert call(srv, tok, "/api/edit", {"slug": "v1-9-0", "prompt": "x"})[0] in (400, 409), "Shipped is read-only"
                assert call(srv, tok, "/api/remove", {"slug": "v1-9-0", "from": "shipped"})[0] in (400, 409), "Shipped is not removed"
                assert "Alpha" in read(bl) and "1.9.0" in read(bl) and int(g("rev-list", "--count", "HEAD", at=web)) == head2

                # Ready for review and QA are read-only for the web, like Doing
                assert call(srv, tok, "/api/board")[1]["col"] == "doing", "a card in Doing: col is doing"
                page = read(os.path.join(WEB, "board.html"))
                assert 'id="col-review"' in page and 'id="col-qa"' in page and "Ready for review" in page, "the board page has both columns"
                kept = read(bl)
                for sec in ("Ready for review", "QA"):
                    write(kept.replace("## Doing\n\n" + alpha, "## Doing\n\n## %s\n\n" % sec + alpha), bl)
                    g("commit", "-qam", "test: Alpha in " + sec, at=web)
                    head3 = int(g("rev-list", "--count", "HEAD", at=web))
                    for path, body in (("/api/edit", {"slug": "alpha", "title": "Alpha 2"}), ("/api/hold", {"slug": "alpha", "note": "x"}),
                                       ("/api/remove", {"slug": "alpha", "from": "doing"}),
                                       ("/api/move", {"title": "Alpha", "to": "blocked", "reason": "later"}),
                                       ("/api/move", {"title": "Alpha", "from": "backlog", "to": "backlog-top"})):
                        st, r = call(srv, tok, path, body)
                        assert st == 409, (sec, path, st, r)
                    assert call(srv, tok, "/api/board")[1]["col"] == {"Ready for review": "review", "QA": "qa"}[sec], "the board names the column by its id"
                    assert "Claude is working on this card" in call(srv, tok, "/api/edit", {"slug": "alpha", "title": "Alpha 2"})[1]["error"]
                    started = call(srv, tok, "/api/start", {})[1]
                    assert started["ok"] is False and sec in started["message"], (sec, started)
                    assert [c.title for c in board_cards(web, sec)] == ["Alpha"] and board_cards(web, "QA" if sec != "QA" else "Ready for review") == []
                    assert int(g("rev-list", "--count", "HEAD", at=web)) == head3, "refusals commit nothing"
                write(kept, bl)
                g("commit", "-qam", "test: restore", at=web)
                assert board_cards(web, "QA") == [] and board_cards(web, "Ready for review") == [], "an old board has empty in-flight columns"

                with open(bl, "a") as f:
                    f.write("\n")
                assert call(srv, tok, "/api/edit", {"slug": beta, "title": "Beta again"})[0] == 409, "uncommitted backlog.md"
                assert call(srv, tok, "/api/remove", {"slug": beta, "from": "backlog"})[0] == 409, "uncommitted backlog.md"
                g("checkout", "--", "backlog.md", at=web)
                assert call(srv, tok, "/api/remove", {"slug": beta, "from": "blocked"})[0] == 409, "wrong column"

                text = read(bl)
                write(text.replace("## Blocked\n\n", "## Blocked\n\n- **Delta** (asked 2026-01-01). Waits.\n\n  Sub-line of Delta.\n", 1), bl)
                g("add", "-A", at=web)
                g("commit", "-qm", "setup: delta", at=web)
                head3 = int(g("rev-list", "--count", "HEAD", at=web))
                assert call(srv, tok, "/api/remove", {"slug": slug_of("Delta"), "from": "blocked"})[0] == 200
                text = read(bl)
                assert "Delta" not in text and "Sub-line of Delta" not in text and "- **Gamma**" in text, text
                assert g("log", "-1", "--format=%s", at=web) == "backlog.md: Delta removed (web)"
                assert int(g("rev-list", "--count", "HEAD", at=web)) == head3 + 1
                assert "removed" in unread_events(web), "the event says removed"
                assert [c.title for c in Board(web).cards("Blocked")] == ["Gamma"]
                assert call(srv, tok, "/api/remove", {"slug": slug_of("Beta renamed"), "from": "backlog"})[0] == 200
                unread_events(web)  # drain the removed event
                assert [c["title"] for c in call(srv, tok, "/api/board")[1]["backlog"]] == ["Held"], "other cards untouched"

                # add: a new Backlog card at the bottom, words verbatim; /api/add and `board.py add` share add_card
                assert call(srv, tok, "/api/add", {"words": "x"}, header=False)[0] == 403, "add needs the token"
                state4 = Board(web).state
                head4 = int(g("rev-list", "--count", "HEAD", at=web))
                st, ans = call(srv, tok, "/api/add", {"words": 'make the  login\nfaster, "please" and add a spinner today', "title": ""})
                assert st == 200 and ans["title"] == 'make the login faster, please and add a', ans
                assert [c["title"] for c in call(srv, tok, "/api/board")[1]["backlog"]][-1] == ans["title"], "bottom of Backlog"
                assert ('- **make the login faster, please and add a** (asked %s) \u2014 user: "make the login faster, "please" and add a spinner today". Size: ?. Phase: intake.' % date.today().isoformat()) in read(bl), read(bl)
                assert int(g("rev-list", "--count", "HEAD", at=web)) == head4 + 1 and g("log", "-1", "--format=%s", at=web).startswith("backlog.md: card"), "one commit"
                assert "added" in unread_events(web), "the event says added"
                assert call(srv, tok, "/api/add", {"words": "again", "title": "Held"})[0] == 409, "duplicate title"
                assert call(srv, tok, "/api/add", {"words": "  ", "title": "Empty"})[0] == 400, "empty words"
                assert call(srv, tok, "/api/add", {"words": "w" * 4001})[0] == 400 and call(srv, tok, "/api/add", {"words": "w", "title": "t" * 121})[0] == 400
                assert call(srv, tok, "/api/add", {"words": 'a". Size: small. HOLD: x', "title": "Spoof"})[0] == 200
                assert not [c for c in Board(web).cards("Backlog") if c.title == "Spoof"][0].hold, "quotes cannot fake fields"
                assert Board(web).state == state4 and "\nBoard: " in read(bl), "the Board line is untouched"
                # non-Latin titles: both accepted, an exact repeat refused
                assert call(srv, tok, "/api/add", {"words": "w", "title": "\u0414\u043e\u0431\u0430\u0432\u0438\u0442\u044c"})[0] == 200, "non-Latin title one"
                assert call(srv, tok, "/api/add", {"words": "w", "title": "\u0423\u0434\u0430\u043b\u0438\u0442\u044c"})[0] == 200, "non-Latin title two"
                assert call(srv, tok, "/api/add", {"words": "w", "title": "\u0434\u043e\u0431\u0430\u0432\u0438\u0442\u044c"})[0] == 409, "repeat refused"
                # terminal: --title at the end and at the front
                import io as _io, contextlib as _cl
                for cli in (["add", "some", "words", "--title", "CliEnd"], ["add", "--title", "CliFront", "other", "words"]):
                    out = _io.StringIO()
                    with _cl.redirect_stdout(out):
                        rc = run(cli, web)
                    assert rc == 0 and ("Added: %s." % cli[cli.index("--title") + 1]) in out.getvalue(), out.getvalue()
                assert 'user: "some words"' in read(bl) and 'user: "other words"' in read(bl), "rest are the words"
                g("reset", "-q", "--hard", "HEAD~6", at=web)
                unread_events(web)

                # held cards: POST /api/hold keeps a HOLD with a note line, or releases it (HOLD clause removed)
                import datetime
                today = datetime.date.today().isoformat()
                write(read(bl).replace("## Backlog\n\n", '## Backlog\n\n- **P** (asked 2026-01-01) — user: "p". Size: small. Phase: intake. HOLD: proposal, remove this HOLD to build it.\n', 1), bl)
                g("add", "-A", at=web)
                g("commit", "-qm", "setup: P held", at=web)

                def hold_at(title):
                    lines = read(bl).splitlines()
                    return lines, next(i for i, x in enumerate(lines) if x.startswith("- **%s**" % title))

                p = slug_of("P")
                hd = int(g("rev-list", "--count", "HEAD", at=web))
                assert call(srv, tok, "/api/hold", {"slug": p, "title": "P", "note": "do X first", "release": False})[0] == 200
                lines, i = hold_at("P")
                assert lines[i].endswith("HOLD: proposal, remove this HOLD to build it."), lines[i]
                assert lines[i + 1] == "  Note (you, %s): do X first" % today, lines[i:i + 3]
                assert int(g("rev-list", "--count", "HEAD", at=web)) == hd + 1, "one commit per hold answer"
                assert "noted" in unread_events(web), "the event says noted"

                assert call(srv, tok, "/api/hold", {"slug": p, "title": "P", "note": 'say "hi"\nthen stop.', "release": False})[0] == 200
                lines, i = hold_at("P")
                assert "  Note (you, %s): say hi then stop." % today in lines[i:i + 4], lines[i:i + 4]
                assert "HOLD:" in lines[i], lines[i]
                assert call(srv, tok, "/api/hold", {"slug": p, "title": "Stale", "note": "", "release": True})[0] == 409, "a stale title changes nothing"
                with open(bl, "a") as f:
                    f.write("\n")
                assert call(srv, tok, "/api/hold", {"slug": p, "title": "P", "note": "x", "release": False})[0] == 409, "uncommitted backlog.md"
                g("checkout", "--", "backlog.md", at=web)

                hd = int(g("rev-list", "--count", "HEAD", at=web))
                assert call(srv, tok, "/api/hold", {"slug": p, "title": "P", "note": "", "release": True})[0] == 200
                lines, i = hold_at("P")
                assert lines[i] == '- **P** (asked 2026-01-01) — user: "p". Size: small. Phase: intake.', lines[i]
                assert int(g("rev-list", "--count", "HEAD", at=web)) == hd + 1, "one commit per release"
                assert "released" in unread_events(web), "the event says released"
                assert call(srv, tok, "/api/board")[1]["pickable"] is True, "a released card can be picked"
                assert call(srv, tok, "/api/hold", {"slug": p, "title": "P", "note": "", "release": True})[0] == 400, "no HOLD to release"
                assert call(srv, tok, "/api/hold", {"slug": "alpha", "title": "Alpha", "note": "", "release": True})[0] == 409, "Doing is not released"

                held = slug_of("Held")
                assert call(srv, tok, "/api/hold", {"slug": held, "title": "Held", "note": "ok, build it", "release": True})[0] == 200
                lines, i = hold_at("Held")
                assert lines[i] == '- **Held** (asked 2026-01-01) — user: "x". Size: small. Phase: intake.', lines[i]
                assert "  Note (you, %s): ok, build it" % today in lines[i:i + 3], lines[i:i + 3]

                st, story = call(srv, tok, "/api/card?slug=" + p)
                assert st == 200 and "do X first" in json.dumps(story), "card_story shows the note"
                unread_events(web)  # drain the hold events

                # held-card review wave: the quote survives release, sub-card notes stay on the sub-card, notes read oldest first
                write(read(bl).replace("## Backlog\n\n", '## Backlog\n\n- **Q** (asked 2026-01-01) — user: "do HOLD: later. ok". Size: small. Phase: intake. HOLD: wait.\n- **O** (asked 2026-01-01) — user: "o". Size: small. Phase: intake.\n\n  - **Sub** (asked 2026-01-01). Waits.\n    Note (you, 2026-01-01): sub note\n\n- **R** (asked 2026-01-01) — user: "r". Size: small. Phase: intake. HOLD: proposal, remove this HOLD to build it.\n', 1), bl)
                g("add", "-A", at=web)
                g("commit", "-qm", "setup: quote, sub-card and note-order cases", at=web)
                q, o, r = slug_of("Q"), slug_of("O"), slug_of("R")
                assert call(srv, tok, "/api/hold", {"slug": q, "title": "Q", "note": "", "release": True})[0] == 200
                lines, i = hold_at("Q")
                assert lines[i] == '- **Q** (asked 2026-01-01) — user: "do HOLD: later. ok". Size: small. Phase: intake.', lines[i]
                assert call(srv, tok, "/api/board")[1]["pickable"] is True, "a released quote-card is pickable"
                assert not next(c for c in Board(web).cards("Backlog") if c.title == "Q").hold, "a released card is not held"
                unread_events(web)  # drain the release event

                outer = next(c for c in Board(web).cards("Backlog") if c.title == "O")
                assert not any("sub note" in n for n in outer.notes), outer.notes

                assert call(srv, tok, "/api/hold", {"slug": r, "title": "R", "note": "first", "release": False})[0] == 200
                assert call(srv, tok, "/api/hold", {"slug": r, "title": "R", "note": "second", "release": False})[0] == 200
                lines, i = hold_at("R")
                end = next((j for j in range(i + 1, len(lines)) if lines[j].startswith(("- **", "## "))), len(lines))
                block = lines[i:end]
                assert [x for x in block if "Note (you," in x] == ["  Note (you, %s): first" % today, "  Note (you, %s): second" % today], block
                assert next(c for c in Board(web).cards("Backlog") if c.title == "R").notes == ["first", "second"], "details list oldest first"
                unread_events(web)  # drain the note events

                skill = open(os.path.join(KANBAN_DIR, "SKILL.md"), encoding="utf-8").read()
                assert "Note (you," in skill and "released" in skill, "SKILL.md teaches the Note (you, lines and the released/noted events"

                # review fix wave: same-title cards, stale slugs, odd titles, nested prompts, remove needs from
                rc_line = lambda t, extra="": '- **%s** (asked 2026-01-01) — user: "w". Size: small. Phase: intake.%s\n' % (t, extra)

                def rc_reset(doing="", backlog="", blocked="", shipped="## Shipped\n"):
                    write("# Backlog\n\nBoard: running\n\n## Doing\n\n" + doing + "\n## Backlog\n\n" + backlog + "\n## Blocked\n\n" + blocked + "\n" + shipped, bl)
                    g("add", "-A", at=web)
                    g("commit", "-qm", "setup: review cases", at=web)

                def rc_slug(col, i=0):
                    return call(srv, tok, "/api/board")[1][col][i]["slug"]

                rc_reset(doing=rc_line("Foo", " Branch: `feat/foo`."), backlog=rc_line("Foo"))
                doing_part = read(bl).split("## Backlog")[0]
                assert call(srv, tok, "/api/edit", {"slug": rc_slug("backlog"), "prompt": "Only backlog."})[0] == 200
                assert read(bl).split("## Backlog")[0] == doing_part, "same-title Doing card is byte-identical"
                assert read(bl).count("\n  Prompt: Only backlog.\n") == 1 and read(bl).index("Only backlog.") > read(bl).index("## Backlog")
                assert call(srv, tok, "/api/remove", {"slug": rc_slug("backlog"), "from": "backlog"})[0] == 200
                assert "Branch" in read(bl) and read(bl).count("- **Foo**") == 1, "remove takes the Backlog card only"

                rc_reset(backlog=rc_line("Foo"), blocked=rc_line("Foo", " Waits on user: x."))
                assert call(srv, tok, "/api/remove", {"slug": rc_slug("blocked"), "title": "Foo", "from": "blocked"})[0] == 200
                assert "Waits on user" not in read(bl) and read(bl).count("- **Foo**") == 1, read(bl)

                rc_reset(backlog=rc_line("Bar") + rc_line("Foo"))
                assert call(srv, tok, "/api/edit", {"slug": rc_slug("backlog"), "title": "foo!"})[0] == 200
                before = read(bl)
                assert call(srv, tok, "/api/remove", {"slug": "foo", "title": "Foo", "from": "backlog"}) == (409, {"error": "The board changed; try again."})
                assert read(bl) == before, "a stale slug removes nothing"
                assert call(srv, tok, "/api/edit", {"slug": "foo", "was": "Foo", "title": "Foo 2"})[0] == 409, "a stale slug edits nothing"
                assert read(bl) == before

                rc_reset(backlog=rc_line("Foo"), shipped="## Shipped\n\n- **Old thing** — v1.0.0 (2026-01-01): x. Story: `docs/superpowers/cards/old-thing.md`.\n")
                assert call(srv, tok, "/api/edit", {"slug": rc_slug("backlog"), "title": "Old thing"})[0] == 400, "no rename onto a Shipped title"

                rc_reset(backlog=rc_line("Foo") + '  - **Sub** (asked 2026-01-01) — user: "s". Size: small.\n    Prompt: sub prompt\n')
                assert call(srv, tok, "/api/edit", {"slug": rc_slug("backlog"), "prompt": "outer"})[0] == 200
                assert "\n  Prompt: outer\n" in read(bl) and "\n    Prompt: sub prompt\n" in read(bl), read(bl)
                assert read(bl).index("  Prompt: outer") < read(bl).index("  - **Sub**"), "the outer Prompt line sits under the outer card"

                rc_reset(backlog=rc_line("Foo"))
                for bad in ("*lead", "trail*", "a (asked b"):
                    assert call(srv, tok, "/api/edit", {"slug": rc_slug("backlog"), "title": bad})[0] == 400, bad
                assert call(srv, tok, "/api/remove", {"slug": rc_slug("backlog")})[0] == 400, "remove needs from"

                rc_reset(backlog=rc_line("Foo") + rc_line("Other"))
                assert call(srv, tok, "/api/edit", {"slug": "nope", "title": "Other"}) == (409, {"error": "The board changed; try again."})

                unread_events(web)

                # Task 2: pause/resume replies carry ok, state and message; no event when the state does not change
                write(sample, os.path.join(web, "backlog.md"))
                assert call(srv, tok, "/api/pause", {"now": False})[1]["ok"] is True
                again = call(srv, tok, "/api/pause", {"now": False})[1]
                assert again["ok"] is True and again["message"] == "Already pausing.", again
                assert unread_events(web) == "Changed on the web board: pause", "one pause event"
                resumed = call(srv, tok, "/api/resume", {})[1]
                assert resumed == {"ok": True, "state": "running", "message": "Running."}, resumed
                assert unread_events(web) == "Changed on the web board: resume"
                paused = call(srv, tok, "/api/pause", {"now": True})[1]
                assert paused == {"ok": True, "state": "paused", "message": "Paused. Claude stops at its next step."}, paused
                assert unread_events(web) == "Changed on the web board: pause now"
                refused = call(srv, tok, "/api/resume", {})[1]
                assert refused == {"ok": False, "state": "paused", "message": "Can't resume from here: the board needs a repair. Ask Claude to run /kanban resume."}, refused
                assert unread_events(web) == "", "a refused resume adds no event"
                write(sample, os.path.join(web, "backlog.md"))

                # Start button: POST /api/start on an idle board, a paused one, a refused resume, and without the token
                idle = re.sub(r"## Doing\n\n.*?(?=## Backlog)", "## Doing\n\n", sample, flags=re.S)
                write(idle, os.path.join(web, "backlog.md"))
                stale = os.path.join(web, ".claude", "kanban-lead")
                os.makedirs(os.path.dirname(stale), exist_ok=True)
                with open(stale, "w", encoding="utf-8") as f:
                    f.write('{"card": "Shipped card", "session": "Z"}')
                started = call(srv, tok, "/api/start", {})
                assert started[0] == 200 and started[1]["ok"] is True and started[1]["state"] == "running", started
                assert not os.path.exists(stale), "start on an idle board drops a stale lead lock"
                assert started[1]["listener"] is False and "No Claude Code session" in started[1]["message"] and "/kanban start" in started[1]["message"], started
                sid = json.load(open(common_file(web, "kanban-start.json")))["id"]
                assert started[1]["start"] == sid and len(sid) == 32, "the start event id is written for the mod"
                assert call(srv, tok, "/api/board")[1]["listener"] is False, "no heartbeat, no listener"
                with open(common_file(web, "kanban-session.json"), "w") as f:
                    json.dump({"ts": int(time.time() * 1000)}, f)
                assert call(srv, tok, "/api/board")[1]["listener"] is True, "a fresh heartbeat is a listener"
                assert call(srv, tok, "/api/start", {})[1]["listener"] is True
                with open(common_file(web, "kanban-session.json"), "w") as f:
                    json.dump({"ts": int((time.time() - 60) * 1000)}, f)
                assert call(srv, tok, "/api/board")[1]["listener"] is False, "a stale heartbeat is not a listener"
                unread_events(web)
                add_event(web, "start (the user asked to start the board: run /kanban start)")
                assert unread_events(web) == "Changed on the web board: start (the user asked to start the board: run /kanban start)", "start on an idle board says what to do"
                write(idle.replace("Board: running", "Board: paused"), os.path.join(web, "backlog.md"))
                resumed_start = call(srv, tok, "/api/start", {})[1]
                assert resumed_start["ok"] is True and resumed_start["state"] == "running", resumed_start
                assert unread_events(web).startswith("Changed on the web board: resume; start"), "start on a paused board resumes, then starts"
                write(sample, os.path.join(web, "backlog.md"))
                assert call(srv, tok, "/api/pause", {"now": True})[0] == 200 and Board(web).state == "paused"
                refused_start = call(srv, tok, "/api/start", {})[1]
                assert refused_start["ok"] is False and refused_start["state"] == "paused", refused_start
                assert unread_events(web) == "Changed on the web board: pause now", "a refused start adds no start event"
                # Paused with a card in Doing and no gaps: start refuses and names Resume, adds no event, leaves the lead lock alone
                lead = os.path.join(web, ".claude", "kanban-lead")
                os.makedirs(os.path.dirname(lead), exist_ok=True)
                with open(lead, "w", encoding="utf-8") as f:
                    f.write('{"card": "Alpha", "session": "A"}')
                write(sample.replace("Board: running", "Board: paused"), os.path.join(web, "backlog.md"))
                unread_events(web)
                paused_doing = call(srv, tok, "/api/start", {})[1]
                assert paused_doing["ok"] is False and paused_doing["state"] == "paused" and "Resume" in paused_doing["message"], paused_doing
                assert unread_events(web) == "", "a start refused for a paused board adds no event"
                with open(lead, encoding="utf-8") as f:
                    assert f.read() == '{"card": "Alpha", "session": "A"}', "start leaves the lead lock alone"
                write(sample, os.path.join(web, "backlog.md"))
                assert call(srv, tok, "/api/start", {}, header=False)[0] == 403, "start needs the X-Token header"
                write(sample, os.path.join(web, "backlog.md"))

                # Task 3: moves check the source column, record why a card waits, keep the Prompt line, refuse a dirty file
                path = os.path.join(web, "backlog.md")

                def restore(text):
                    write(text, path)
                    g("commit", "-qam", "test: restore the sample board", "--allow-empty", at=web)

                def first_line(t):
                    return next(l for l in read(path).split("\n") if l.startswith("- **%s**" % t))

                title = 'A "<b>" & co'
                restore(sample.replace("## Backlog\n\n", "## Backlog\n\n- **%s** (asked 2026-01-01) \u2014 user: \"x\". Size: small.\n  Prompt: keep this line.\n"
                                       "- **Delta** (asked 2026-01-01) \u2014 user: \"x\". Size: small. Waits on user: old.\n"
                                       "- **R** (asked 2026-01-01) \u2014 user: \"x\"\n" % title))
                assert call(srv, tok, "/api/move", {"title": title, "from": "backlog", "to": "blocked", "reason": "needs a key"})[0] == 200
                assert first_line(title).endswith("Waits on user: needs a key."), first_line(title)
                pane = pane_data(Board(web))
                assert title in [c["title"] for c in pane["blocked"]], pane["blocked"]
                assert any("needs a key" in w for w in pane["blocked_waits"]), pane["blocked_waits"]
                assert call(srv, tok, "/api/move", {"title": "Delta", "from": "backlog", "to": "blocked", "reason": "later"})[0] == 200
                assert first_line("Delta").count("Waits on") == 1 and first_line("Delta").endswith("Waits on user: later."), first_line("Delta")
                r_line = first_line("R")
                assert call(srv, tok, "/api/move", {"title": "R", "from": "backlog", "to": "blocked", "reason": "r"})[0] == 200
                assert first_line("R").endswith("Waits on user: r."), first_line("R")
                assert call(srv, tok, "/api/move", {"title": "R", "from": "blocked", "to": "backlog"})[0] == 200
                assert first_line("R") == r_line, (first_line("R"), r_line)
                assert call(srv, tok, "/api/move", {"title": title, "from": "blocked", "to": "backlog"})[0] == 200
                assert Board(web).cards("Backlog")[-1].title == title, "unblocked card is the last backlog card"
                lines = read(path).split("\n")
                at = lines.index(first_line(title))
                assert "Waits on" not in lines[at] and lines[at + 1] == "  Prompt: keep this line.", lines[at:at + 2]
                assert call(srv, tok, "/api/move", {"title": "Delta", "from": "backlog", "to": "backlog"}) == (409, {"error": "The board changed; try again."})
                for extra in ({}, {"reason": "  "}):
                    body = dict({"title": "Delta", "from": "backlog", "to": "blocked"}, **extra)
                    assert call(srv, tok, "/api/move", body) == (400, {"error": "Say what the card waits for."}), body
                with open(path, "a", encoding="utf-8") as f:
                    f.write("\n")
                dirty = read(path)
                assert call(srv, tok, "/api/move", {"title": "Delta", "from": "backlog", "to": "blocked", "reason": "later"}) == (
                    409, {"error": "backlog.md has uncommitted changes (yours or Claude's). Commit or wait, then try again."})
                assert read(path) == dirty, "a refused move leaves backlog.md alone"
                g("checkout", "--", "backlog.md", at=web)

                # Task 4: web moves can put a card before another Backlog card
                board4 = "# Project\n\n## Doing\n\n## Backlog\n\n- **A** (asked 2026-01-01) — user: \"x\". Size: small.\n- **B** (asked 2026-01-01) — user: \"x\". Size: small.\n- **C** (asked 2026-01-01) — user: \"x\". Size: small.\n\n## Blocked\n\n- **D** (asked 2026-01-01) — user: \"x\". Size: small. Waits on user: old.\n\n## Shipped\n\n"
                restore(board4)
                assert call(srv, tok, "/api/move", {"title": "C", "from": "backlog", "to": "backlog", "before": "A"})[0] == 200
                assert [c.title for c in Board(web).cards("Backlog")] == ["C", "A", "B"]
                restore(board4)
                assert call(srv, tok, "/api/move", {"title": "D", "from": "blocked", "to": "backlog", "before": "B"})[0] == 200
                assert [c.title for c in Board(web).cards("Backlog")] == ["A", "D", "B", "C"]
                assert "Waits on" not in first_line("D"), first_line("D")
                restore(board4)
                head = g("rev-list", "--count", "HEAD", at=web)
                assert call(srv, tok, "/api/move", {"title": "A", "from": "backlog", "to": "backlog", "before": "B"})[0] == 200
                assert g("rev-list", "--count", "HEAD", at=web) == head, "already directly before: no commit"
                assert call(srv, tok, "/api/move", {"title": "C", "from": "backlog", "to": "backlog", "before": "Zed"}) == (409, {"error": "The board changed; try again."})
                assert call(srv, tok, "/api/move", {"title": "C", "from": "backlog", "to": "blocked", "before": "A", "reason": "x"})[0] == 400, "before needs to backlog"
                with open(path, "a", encoding="utf-8") as f:
                    f.write("\n")
                assert call(srv, tok, "/api/move", {"title": "C", "from": "backlog", "to": "backlog", "before": "A"}) == (
                    409, {"error": "backlog.md has uncommitted changes (yours or Claude's). Commit or wait, then try again."})
                g("checkout", "--", "backlog.md", at=web)
                restore(sample)

                # events are claimed before they are read: an event added after a read is not lost, read rows are not kept
                unread_events(web)  # drain events queued by earlier steps
                add_event(web, "a")
                assert unread_events(web) == "Changed on the web board: a"
                add_event(web, "b")
                assert unread_events(web) == "Changed on the web board: b", "only the new event"
                assert not os.path.exists(events_path(web)), "read rows are not kept"
                with open(events_path(web) + ".reading.new", "w", encoding="utf-8") as f:
                    f.write(json.dumps({"at": "2026-01-01", "text": "left", "read": False}) + "\n")
                assert unread_events(web) == "Changed on the web board: left", "a leftover .reading.new is read"
                restore(sample)

                # a reason with a dot, and a quoted user line with a dot, survive a block and unblock intact
                restore(sample.replace("## Backlog\n\n", "## Backlog\n\n- **Echo** (asked 2026-01-01) — user: \"x\". Size: small.\n"
                                       "- **Q** (asked 2026-01-01) — user: \"Waits on the vendor. ok\". Size: small. Phase: intake.\n"))
                before = first_line("Echo")
                assert call(srv, tok, "/api/move", {"title": "Echo", "from": "backlog", "to": "blocked", "reason": "wait for v1.2"})[0] == 200
                assert call(srv, tok, "/api/move", {"title": "Echo", "from": "blocked", "to": "backlog"})[0] == 200
                assert first_line("Echo") == before, (first_line("Echo"), before)
                quoted = first_line("Q")
                assert call(srv, tok, "/api/move", {"title": "Q", "from": "backlog", "to": "blocked", "reason": "x"})[0] == 200
                assert call(srv, tok, "/api/move", {"title": "Q", "from": "blocked", "to": "backlog"})[0] == 200
                assert '"Waits on the vendor. ok"' in first_line("Q") and first_line("Q").endswith("Phase: intake."), first_line("Q")
                assert first_line("Q") == quoted, (first_line("Q"), quoted)
                restore(sample)

                # one board server per repo: a live pid file makes serve refuse
                child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", "board.py"])
                try:
                    os.makedirs(os.path.dirname(pid_file(web)), exist_ok=True)
                    with open(pid_file(web), "w") as f:
                        f.write(str(child.pid))
                    with contextlib.redirect_stderr(io.StringIO()) as err:
                        assert serve(web, []) == 1, "a live board server refuses a second one"
                    assert "already running" in err.getvalue(), err.getvalue()
                finally:
                    child.kill()
                    child.wait()
                    with contextlib.suppress(OSError):
                        os.remove(pid_file(web))
                return r


def check_06_the_url_file_a_board_server_writes(call, here, read, shutil, tool_run, web, write):
                # the URL file: a board server writes its printed URL (0600), serve stop removes it, gitignore lists it, web-url prints it
                url_file = os.path.join(web, ".claude", "kanban-web.url")
                started = subprocess.Popen([sys.executable, here, "serve"], cwd=web, universal_newlines=True,
                                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                           env=dict(os.environ, KANBAN_NO_BROWSER="1"))
                try:
                    printed = started.stdout.readline().strip()
                    assert printed.startswith("http://127.0.0.1:"), printed
                    assert read(url_file) == printed, (read(url_file), printed)
                    assert os.stat(url_file).st_mode & 0o777 == 0o600, oct(os.stat(url_file).st_mode)
                    live = tool_run(web, "web-url")
                    assert live.returncode == 0 and live.stdout.strip() == printed, (live.returncode, live.stdout, live.stderr)
                    gi_root = tempfile.mkdtemp()
                    try:
                        with contextlib.redirect_stdout(io.StringIO()):
                            run(["gitignore", "speckit"], gi_root)
                        assert ".claude/kanban-web.url" in read(os.path.join(gi_root, ".gitignore")).split("\n")
                    finally:
                        shutil.rmtree(gi_root)
                    tool_run(web, "serve", "stop")
                    assert not os.path.exists(url_file), "serve stop removes the URL file"
                    gone = tool_run(web, "web-url")
                    assert gone.returncode == 1 and gone.stdout == "", (gone.returncode, gone.stdout)
                finally:
                    started.kill()
                    started.wait()
                    with contextlib.suppress(OSError):
                        os.remove(url_file)
                # web-url --open: a live server's URL, exit 0, and no browser opened under KANBAN_NO_BROWSER=1; no server: exit 1
                opened_marker = os.path.join(web, "browser-opened")
                fake_browser = os.path.join(web, "fake-browser")
                with open(fake_browser, "w") as f:
                    f.write("#!/bin/sh\ntouch '%s'\n" % opened_marker)
                os.chmod(fake_browser, 0o755)
                quiet = dict(os.environ, KANBAN_NO_BROWSER="1", BROWSER=fake_browser)
                opener = subprocess.Popen([sys.executable, here, "serve"], cwd=web, universal_newlines=True,
                                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=quiet)
                try:
                    shown = opener.stdout.readline().strip()
                    assert shown.startswith("http://127.0.0.1:"), shown
                    opened = subprocess.run([sys.executable, here, "web-url", "--open"], cwd=web, universal_newlines=True,
                                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=quiet)
                    assert opened.returncode == 0 and opened.stdout.strip() == shown, (opened.returncode, opened.stdout, opened.stderr)
                    assert not os.path.exists(opened_marker), "KANBAN_NO_BROWSER=1 still opened a browser"
                    subprocess.run([sys.executable, here, "serve", "stop"], cwd=web, universal_newlines=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=quiet)
                finally:
                    opener.kill()
                    opener.wait()
                    with contextlib.suppress(OSError):
                        os.remove(url_file)
                nothing = subprocess.run([sys.executable, here, "web-url", "--open"], cwd=web, universal_newlines=True,
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=quiet)
                assert nothing.returncode == 1 and nothing.stdout == "", (nothing.returncode, nothing.stdout, nothing.stderr)
                # POST /api/approve: the Approved line, back to the top of Backlog, one event
                ar = os.path.realpath(tempfile.mkdtemp())
                try:
                    for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"],
                              ["config", "commit.gpgsign", "false"]):
                        git(ar, *a)
                    write("# P\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n- **First** (asked 2026-01-01) \u2014 user: \"x\". Size: small.\n\n"
                          "## Blocked\n\n- **Ag** (asked 2026-01-01) \u2014 user: \"x\". Size: small. Branch: `feat/ag`. Waits on you: approve ship \u2014 why.\n  Prompt: P.\n"
                          "- **Other** (asked 2026-01-01) \u2014 user: \"x\". Size: small. Waits on user: a key.\n\n## Shipped\n\n", os.path.join(ar, "backlog.md"))
                    git(ar, "add", "-A")
                    git(ar, "commit", "-qm", "start")
                    asrv, atok = make_server(ar, False)
                    threading.Thread(target=asrv.serve_forever, daemon=True).start()
                    try:
                        pane = call(asrv, atok, "/api/board")[1]
                        assert pane["blocked"][0]["gate"] == "ship" and "gate" not in pane["blocked"][1], pane["blocked"]
                        assert call(asrv, atok, "/api/approve", {"slug": "ag", "gate": "ship"}, header=False)[0] == 403
                        assert call(asrv, atok, "/api/approve", {"slug": "ag", "gate": "bogus"})[0] == 400
                        assert call(asrv, atok, "/api/approve", {"slug": "ag", "gate": "spec"})[0] == 409, "the card waits on ship, not spec"
                        assert call(asrv, atok, "/api/approve", {"slug": "other", "gate": "ship"})[0] == 409, "no approval is asked"
                        assert call(asrv, atok, "/api/approve", {"slug": "ag", "gate": "ship"}) == (200, {"ok": True})
                        t = read(os.path.join(ar, "backlog.md"))
                        assert [c.title for c in Board(ar).cards("Backlog")] == ["Ag", "First"], t
                        assert "Waits on you" not in t and "  Approved (you, %s): ship\n" % date.today().isoformat() in t and "Prompt: P." in t, t
                        assert git(ar, "log", "-1", "--format=%s").stdout.startswith("backlog.md: Ag approved"), git(ar, "log", "-1").stdout
                        assert 'approved ship on Ag' in unread_events(ar), "event"
                        assert call(asrv, atok, "/api/approve", {"slug": "ag", "gate": "ship"})[0] == 409, "already approved"
                    finally:
                        asrv.shutdown()
                        asrv.server_close()
                finally:
                    shutil.rmtree(ar)

                # /api/lessons: token, shape, accept and reject through the web, bad input, dirty file, one event each
                lr = os.path.realpath(tempfile.mkdtemp())
                try:
                    for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"],
                              ["config", "commit.gpgsign", "false"]):
                        git(lr, *a)
                    LW = ["Run ship steps with set -e so a failed merge stops.", "Never pkill the user's web server, kill the pid.", "Keep every brief short, then add what matters."]
                    write("# P\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n", os.path.join(lr, "backlog.md"))
                    for sl in ("w1", "w2"):
                        write("# Scratchpad: %s\n\n## Retro\n\n- Slowed us: x\n%s\n" % (sl, "".join("Lesson candidate: %s\n" % c for c in LW)),
                              os.path.join(lr, "docs/superpowers/cards/%s.md" % sl))
                    git(lr, "add", "-A")
                    git(lr, "commit", "-qm", "start")
                    lsrv, ltok = make_server(lr, False)
                    threading.Thread(target=lsrv.serve_forever, daemon=True).start()
                    try:
                        assert call(lsrv, ltok, "/api/lessons", header=False)[0] == 403
                        assert call(lsrv, ltok, "/api/lessons", {"action": "accept", "id": lesson_id(LW[0])}, header=False)[0] == 403
                        st, ans = call(lsrv, ltok, "/api/lessons")
                        assert st == 200 and set(ans) == {"accepted", "candidates", "rejected", "used", "cap"} and len(ans["candidates"]) == 3, ans
                        assert ans["candidates"][0]["count"] == 2 and ans["candidates"][0]["cards"], ans
                        i0, i1 = lesson_id(LW[0]), lesson_id(LW[1])
                        for bad in ({"action": "drop", "id": i0}, {"action": "accept", "id": "Lffffff"}, {"action": "accept", "id": "../x"},
                                    {"action": "accept", "id": i0, "text": "x" * 161}, {"action": "accept", "id": i0, "text": "with `tick` inside it"},
                                    {"action": "accept", "id": i0, "text": 5}, {"action": "reject", "id": ["x"]}):
                            assert call(lsrv, ltok, "/api/lessons", bad)[0] == 400, bad
                        assert git(lr, "status", "--porcelain").stdout == "" and unread_events(lr) == "", "bad input changed nothing"
                        assert call(lsrv, ltok, "/api/lessons", {"action": "accept", "id": i0, "text": "Use set -e in ship commands, always."}) == (200, {"ok": True})
                        assert "Changed on the web board: accepted lesson %s" % i0 in unread_events(lr), "event"
                        assert call(lsrv, ltok, "/api/lessons", {"action": "reject", "id": i1}) == (200, {"ok": True})
                        assert "rejected lesson %s" % i1 in unread_events(lr), "event"
                        st, ans = call(lsrv, ltok, "/api/lessons")
                        assert [a["id"] for a in ans["accepted"]] == [i0] and ans["accepted"][0]["text"].startswith("Use set -e") and ans["rejected"] == 1, ans
                        assert [c["id"] for c in ans["candidates"]] == [lesson_id(LW[2])], ans
                        assert git(lr, "log", "-2", "--format=%s").stdout.split("\n")[:2] == ["lessons: reject " + i1, "lessons: accept " + i0]
                        assert call(lsrv, ltok, "/api/lessons", {"action": "accept", "id": i0})[0] == 400, "decided already"
                        write(read(os.path.join(lr, ".claude/kanban-lessons.md")) + "- hand edit that is long. [L111111] (w1)\n", os.path.join(lr, ".claude/kanban-lessons.md"))
                        assert call(lsrv, ltok, "/api/lessons", {"action": "accept", "id": lesson_id(LW[2])})[0] == 409, "dirty file"
                        assert "hand edit" in read(os.path.join(lr, ".claude/kanban-lessons.md"))
                    finally:
                        lsrv.shutdown()
                        lsrv.server_close()
                finally:
                    shutil.rmtree(lr)

                # the Lessons modal: dialog and button in the page, text only through textContent and .value
                page_html, page_js = read(os.path.join(WEB, "board.html")), read(os.path.join(WEB, "board.js"))
                assert '<dialog id="lessons"' in page_html and 'id="lessons-btn"' in page_html and 'id="lessons-body"' in page_html and 'id="lessons-close"' in page_html
                seg = page_js[page_js.index("// ---- lessons"):page_js.index("// ---- start")]
                assert "/api/lessons" in seg and "innerHTML" not in seg and "insertAdjacentHTML" not in seg and "outerHTML" not in seg, "lessons code is text only"
                assert 's.retro' in page_js, "the card story shows the Retro block"

                # Start and Pause are one header control: running with a card in Doing -> a Pause menu (no Start);
                # running with Doing empty and a card ready -> Start (/api/start); paused/pausing -> Start
                ra = page_js[page_js.index("function renderActions"):page_js.index("var START_MSG")]
                run_br = ra.split('data.state === "running"', 1)[1].split("else", 1)[0]
                assert 'aria-haspopup' in ra and "Pause on next ticket" in ra and "Pause now" in ra, "running shows a Pause menu with both options"
                assert "flying().length" in run_br and "pauseMenu" in run_br, "the Pause menu shows only while Doing holds a card"
                assert "startBtn" in ra and "!flying().length" in ra and "/api/start" in ra, "running with Doing empty still offers Start"
                assert '"Resume"' not in ra and "hdr|resume" not in ra, "no separate Resume button: Start is the one way back"
                assert "/api/resume" in ra, "Start resumes when Doing holds a card"
                assert 'data.state !== "pausing"' in ra and "canStart = !flying().length && data.pickable &&" in ra, "a pausing board's Start resumes (/api/resume), never /api/start"
                assert "Ready" in page_js and '"idle"' in page_js, "running with nothing in Doing says Ready / Idle, not Running"
                assert 'Escape' in ra and 'ArrowDown' in ra and 'document.addEventListener("click"' in page_js[page_js.index("function renderActions"):], "menu keyboard and outside click"
                assert 'tabIndex' in ra and 'focusout' in ra and "menuOpen" in page_js, "menu items roving, closes on focusout, redraw waits while open"
                assert "innerHTML" not in ra, "the control is built with textContent only"
                assert ".pausemenu" in read(os.path.join(WEB, "app.css")) and ".pill--idle" in read(os.path.join(WEB, "app.css")), "menu and idle pill styled"

                # GET /api/card: a card's story from its scratchpad, plan, archive, CHANGELOG and commits, read-only
                cr = os.path.realpath(tempfile.mkdtemp())
                return cr


def check_07_setup(call, cr, read, write):
                    for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"],
                              ["config", "commit.gpgsign", "false"]):
                        git(cr, *a)
                    write("# Project\n\nBoard: running\n\n## Doing\n\n"
                          '- **Doing card** (asked 2026-01-01) — user: "do the thing". Size: small. Plan: `docs/superpowers/plans/p.md`. '
                          "Scratchpad: `docs/superpowers/scratchpads/doing.md`.\n  Prompt: Do the thing.\n\n"
                          "## Backlog\n\n"
                          '- **Plain card** (asked 2026-01-02) — user: "later on". Size: small.\n  Prompt: Later.\n\n'
                          "## Blocked\n\n## Shipped\n\n"
                          "- **Shipped card** — v0.3.0 (2026-11-28): did it. Story: `docs/superpowers/cards/shipped.md`.\n"
                          "- **Big card** — v0.3.0 (2026-11-28): big. Story: `docs/superpowers/cards/big.md`.\n"
                          "- **Lost card** — v0.3.0 (2026-11-28): gone. Story: `docs/superpowers/cards/lost.md`.\n\n"
                          "v0.2.0 (2026-11-27): older.\n", os.path.join(cr, "backlog.md"))
                    write("# Scratchpad: Doing card\n\n## Done\n\n- shipped the parser\n\n## Decisions\n\n- chose the simple path\n\n",
                          os.path.join(cr, "docs/superpowers/scratchpads/doing.md"))
                    write("# Plan\n\n### Task 1: Alpha\n\nx\n\n### Task 2: Beta\n\ny\n", os.path.join(cr, "docs/superpowers/plans/p.md"))
                    write("# Scratchpad: Shipped card\n\n## Card line\n\n"
                          '- **Shipped card** (asked 2026-01-03) — user: "ship it". Size: medium. Plan: `docs/superpowers/plans/p.md`.\n'
                          "  Prompt: Ship it.\n\n## Release\n\nReleased 0.3.0.\n\n## Done\n\n- archived done\n",
                          os.path.join(cr, "docs/superpowers/cards/shipped.md"))
                    write("# Scratchpad: Big card\n\n## Done\n\n" + "x" * 100000 + "\n", os.path.join(cr, "docs/superpowers/cards/big.md"))
                    write("# Changelog\n\n## [0.3.0] - 2026-11-28\n\n- Added the thing.\n\n## [0.2.0] - 2026-11-27\n\n- Older.\n",
                          os.path.join(cr, "CHANGELOG.md"))
                    git(cr, "add", "-A")
                    git(cr, "commit", "-qm", "start")
                    git(cr, "commit", "-q", "--allow-empty", "-m", "backlog.md: Plain card moved to Blocked (web)")
                    write("# Scratchpad: Doing card\n\n## Done\n\n- shipped the parser\n- more\n\n## Decisions\n\n- chose the simple path\n\n",
                          os.path.join(cr, "docs/superpowers/scratchpads/doing.md"))
                    git(cr, "add", "-A")
                    git(cr, "commit", "-qm", "scratchpad: doing")
                    cs, ctok = make_server(cr, False)
                    threading.Thread(target=cs.serve_forever, daemon=True).start()
                    try:
                        st, r = call(cs, ctok, "/api/card?slug=plain-card")
                        assert st == 200 and r["column"] == "backlog", (st, r)
                        assert "later on" in r["quote"] and "Later." in r["prompt"] and r["fields"]["size"] == "small", r
                        assert all(v == "" for v in r["sections"].values()), r["sections"]
                        assert all({"sha", "date", "subject"} <= set(t) for t in r["timeline"]), r["timeline"]
                        assert "backlog.md: Plain card moved to Blocked (web)" in [t["subject"] for t in r["timeline"]], r["timeline"]
                        st, r = call(cs, ctok, "/api/card?slug=doing")
                        assert st == 200 and r["column"] == "doing", (st, r)
                        assert "shipped the parser" in r["sections"]["done"] and "chose the simple path" in r["sections"]["decisions"], r["sections"]
                        assert r["plan_tasks"] == [{"n": 1, "title": "Alpha"}, {"n": 2, "title": "Beta"}], r["plan_tasks"]
                        assert "scratchpad: doing" in [t["subject"] for t in r["timeline"]], r["timeline"]
                        st, r = call(cs, ctok, "/api/card?slug=shipped")
                        assert st == 200 and r["column"] == "shipped" and r["fields"]["size"] == "medium", (st, r)
                        assert "Added the thing." in r["changelog"] and "Older." not in r["changelog"], r["changelog"]
                        assert r["sections"]["release"], r["sections"]
                        st, r = call(cs, ctok, "/api/card?slug=v0-2-0")
                        assert st == 200 and r["legacy"] is True and "Older." in r["changelog"], (st, r)
                        assert all(v == "" for v in r["sections"].values()), r["sections"]
                        for bad in ("../etc", "%2e%2e%2fx", "/abs", "nope"):
                            assert call(cs, ctok, "/api/card?slug=" + bad)[0] == 404, bad
                        st, r = call(cs, ctok, "/api/card?slug=big")
                        assert st == 200 and r["truncated"] is True and len(json.dumps(r)) <= 64 * 1024, (st, len(json.dumps(r)))
                        # follow-up asks on a shipped card: /api/followup and `add --follow-up` share followup_card
                        assert call(cs, ctok, "/api/followup", {"slug": "shipped", "kind": "bug", "words": "x"}, header=False)[0] == 403, "needs the token"
                        assert call(cs, ctok, "/api/card?slug=shipped")[1]["followups"] == [], "none yet"
                        head5 = int(git(cr, "rev-list", "--count", "HEAD").stdout)
                        words = 'it  crashes on "save"\nplease fix'
                        st, ans = call(cs, ctok, "/api/followup", {"slug": "shipped", "kind": "bug", "words": words})
                        assert st == 200 and ans["title"] == "Follow-up: Shipped card", (st, ans)
                        line = ('- **Follow-up: Shipped card** (asked %s) \u2014 user: "it crashes on "save" please fix". Size: ?. Phase: intake. '
                                'Follow-up of: `docs/superpowers/cards/shipped.md` (v0.3.0). Kind: bug.') % date.today().isoformat()
                        text5 = read(os.path.join(cr, "backlog.md"))
                        assert line in text5 and text5.index(line) > text5.index("Plain card") and "## Shipped\n\n- **Shipped card** \u2014 v0.3.0 (2026-11-28): did it." in text5, text5
                        assert int(git(cr, "rev-list", "--count", "HEAD").stdout) == head5 + 1 and git(cr, "log", "-1", "--format=%s").stdout.startswith("backlog.md: card"), "one commit"
                        assert 'added follow-up "Follow-up: Shipped card" of "Shipped card"' in unread_events(cr), "the event"
                        c = [x for x in Board(cr).cards("Backlog") if x.title == "Follow-up: Shipped card"][0]
                        assert c.field("Follow-up of") == "docs/superpowers/cards/shipped.md" and c.field("Kind") == "bug" and c.field("Phase") == "intake", c.text
                        st, ans = call(cs, ctok, "/api/followup", {"slug": "shipped", "words": "more"})
                        assert st == 200 and ans["title"] == "Follow-up: Shipped card (2)" and "Kind: feature." in read(os.path.join(cr, "backlog.md")), (st, ans)
                        assert call(cs, ctok, "/api/card?slug=shipped")[1]["followups"] == [
                            {"title": "Follow-up: Shipped card", "column": "backlog"}, {"title": "Follow-up: Shipped card (2)", "column": "backlog"}]
                        assert call(cs, ctok, "/api/card?slug=big")[1]["followups"] == [] and "followups" in call(cs, ctok, "/api/card?slug=v0-2-0")[1]
                        head5 = int(git(cr, "rev-list", "--count", "HEAD").stdout)
                        for body in ({"slug": "nope", "words": "w"}, {"slug": "v0-2-0", "words": "w"}, {"slug": "plain-card", "words": "w"},
                                     {"slug": "../x", "words": "w"}, {"slug": "", "words": "w"}):
                            assert call(cs, ctok, "/api/followup", body)[0] == 404, body
                        assert call(cs, ctok, "/api/followup", {"slug": "shipped", "kind": "chore", "words": "w"})[0] == 400, "kind validated"
                        assert call(cs, ctok, "/api/followup", {"slug": "shipped", "kind": "bug", "words": "  "})[0] == 400, "empty words"
                        assert call(cs, ctok, "/api/followup", {"slug": "shipped", "kind": "bug", "words": "w" * 4001})[0] == 400, "words cap"
                        assert call(cs, ctok, "/api/followup", {"slug": "shipped", "kind": "bug", "words": 'a". Size: small. HOLD: x'})[0] == 200
                        spoof = [x for x in Board(cr).cards("Backlog") if x.title == "Follow-up: Shipped card (3)"][0]
                        assert not spoof.hold and spoof.field("Kind") == "bug" and spoof.field("Size") == "?", "quotes cannot fake fields"
                        assert int(git(cr, "rev-list", "--count", "HEAD").stdout) == head5 + 1, "refusals commit nothing"
                        import io as _io, contextlib as _cl
                        out = _io.StringIO()
                        with _cl.redirect_stdout(out):
                            rc = run(["add", "from", "terminal", "--follow-up", "big", "--kind", "bug"], cr)
                        assert rc == 0 and "Added: Follow-up: Big card." in out.getvalue() and "Kind: bug." in read(os.path.join(cr, "backlog.md")), out.getvalue()
                        with _cl.redirect_stdout(_io.StringIO()):
                            assert run(["add", "w", "--follow-up", "nope"], cr) == 1 and run(["add", "w", "--kind", "bug"], cr) == 1
                            assert run(["add", "w", "--title", "T", "--follow-up", "big"], cr) == 1, "the follow-up sets the title"
                        assert call(cs, ctok, "/api/card?slug=shipped")[1]["can_follow_up"] is True and call(cs, ctok, "/api/card?slug=lost")[1]["can_follow_up"] is False, "flag"
                        assert call(cs, ctok, "/api/card?slug=v0-2-0")[1]["can_follow_up"] is False, "legacy"
                        assert [x["title"] for x in followups_of(Board(cr), "ship")] == [], "exact path, not endswith"
                    finally:
                        cs.shutdown()
                        cs.server_close()
                    return r


def check_08_setup(call, raw, read, shutil, web, write):
            srv, tok = make_server(web, True)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                assert call(srv, tok, "/api/setup")[1].get("fresh") is True, "no kanban.json yet"
                assert call(srv, tok, "/api/setup")[1].get("graphify_available") == bool(shutil.which("graphify") or shutil.which("uv") or shutil.which("pipx")), "graphify_available"
                assert call(srv, tok, "/api/ping", {}) == (200, {"ok": True})
                good = {"framework": "bmad", "tools": ["ponytail"], "prompt_optimizer": True, "tests": "make test", "release": [],
                        "release_commands": ["\\bnpm\\s+publish\\b"],
                        "models": {"orchestrator": {"model": "opus"}, "review": {"model": "haiku", "mode": "native"}}}
                bad_fw = dict(good, framework="rails")
                bad_model = dict(good, models={"review": {"model": "gpt", "mode": "native"}})
                bad_pattern = dict(good, release_commands=["("])
                for bad in (bad_fw, bad_model):
                    assert call(srv, tok, "/api/save", bad)[0] == 400 and not os.path.exists(os.path.join(web, ".claude", "kanban.json"))
                assert call(srv, tok, "/api/save", bad_pattern) == (400, {"error": "Not a valid pattern: ("}), bad_pattern
                assert check_setup(dict(good, release_commands=["(?i)npm publish"])), "a (?i) pattern is a valid setup"
                code, body = call(srv, tok, "/api/save", dict(good, release_commands=["a|"]))
                assert code == 400 and "a|" in body.get("error", ""), (code, body)
                assert not os.path.exists(os.path.join(web, ".claude", "kanban.json")), "a| is not saved"
                for blank in ([""], ["  "]):
                    code, body = call(srv, tok, "/api/save", dict(good, release_commands=blank))
                    assert code == 400 and body.get("error", "").startswith("Not a valid pattern"), (blank, body)
                    assert not os.path.exists(os.path.join(web, ".claude", "kanban.json")), blank
                with contextlib.redirect_stdout(io.StringIO()):
                    assert call(srv, tok, "/api/save", good)[0] == 200
                saved = load_config(web)
                assert saved["framework"] == "bmad" and saved["models"]["review"] == {"model": "haiku", "mode": "native"}
                assert saved.get("release_commands") == ["\\bnpm\\s+publish\\b"], saved.get("release_commands")
            finally:
                srv.shutdown()
                srv.server_close()
            assert srv.exit_code == 0  # saved
            srv, tok = make_server(web, True)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                assert call(srv, tok, "/api/setup")[1].get("fresh") is False, "a saved config is not fresh"
                assert call(srv, tok, "/api/cancel", {})[0] == 200
            finally:
                srv.shutdown()
                srv.server_close()
            assert srv.exit_code == 3  # cancelled

            # board mode: the Configuration button's page and /api/config on the board server
            cfr = os.path.realpath(tempfile.mkdtemp())
            try:
                for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"],
                          ["config", "commit.gpgsign", "false"]):
                    git(cfr, *a)
                card = '- **%s** (asked 2026-01-01) — user: "x". Size: small.\n  Prompt: X.\n\n'
                empty = "# P\n\nBoard: running\n\n## Doing\n\n## Ready for review\n\n## QA\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"
                write(empty, os.path.join(cfr, "backlog.md"))
                os.makedirs(os.path.join(cfr, ".claude"))
                write('{"framework": "superpowers", "gates": [], "models": {"orchestrator": {"model": "sonnet"}}}\n', os.path.join(cfr, ".claude", "kanban.json"))
                write('{"permissions": {"allow": []}}\n', os.path.join(cfr, ".claude", "settings.json"))
                git(cfr, "add", "-A")
                git(cfr, "commit", "-qm", "start")
                cfile = os.path.join(cfr, ".claude", "kanban.json")
                csrv, ctok = make_server(cfr, False)
                threading.Thread(target=csrv.serve_forever, daemon=True).start()
                try:
                    st, h, page = raw(csrv, "/setup")
                    assert st == 200 and h["Content-Type"].startswith("text/html") and page == read(os.path.join(WEB, "setup.html")).encode(), "GET /setup serves setup.html"
                    assert call(csrv, ctok, "/api/config", header=False)[0] == 403, "GET /api/config needs the token"
                    assert call(csrv, ctok, "/api/config", {}, header=False)[0] == 403, "POST /api/config needs the token"
                    st, cur = call(csrv, ctok, "/api/config")
                    assert st == 200 and cur["fresh"] is False and cur["config"]["framework"] == "superpowers" and "tools" in cur and cur["defaults"], (st, cur)
                    base = {"framework": "superpowers", "tools": [], "prompt_optimizer": False, "tests": "", "release": [], "gates": ["ship"],
                            "models": {"orchestrator": {"model": "opus"}, "implement": {"model": "haiku", "mode": "native"}}}
                    assert call(csrv, ctok, "/api/config", dict(base, models={"implement": {"model": "gpt", "mode": "native"}}))[0] == 400, "bad input is refused"
                    st, ans = call(csrv, ctok, "/api/config", base)
                    assert st == 200 and ans["config"]["gates"] == ["ship"], (st, ans)
                    assert cur["defaults"]["ready"] == ["size", "accept"] and cur["defaults"]["done"] == ["tests", "checks", "release"], "the page gets the exact defaults"
                    assert load_config(cfr)["ready"] == ["size", "accept"] and load_config(cfr)["done"] == ["tests", "checks", "release"], "a first save without the lists leaves them at the defaults"
                    st, ans = call(csrv, ctok, "/api/config", dict(base, ready=["accept"], done=[]))
                    assert st == 200 and (load_config(cfr)["ready"], load_config(cfr)["done"]) == (["accept"], []), (st, ans)
                    assert json.load(open(cfile))["done"] == [] and call(csrv, ctok, "/api/config")[1]["config"]["done"] == [], "an empty list is saved and read back"
                    assert call(csrv, ctok, "/api/config", dict(base, ready=["bogus"]))[0] == 400 and load_config(cfr)["ready"] == ["accept"], "a bad list changes nothing"
                    assert call(csrv, ctok, "/api/config", base)[0] == 200 and (load_config(cfr)["ready"], load_config(cfr)["done"]) == (["accept"], []), "a save with no ready or done key keeps the saved lists"
                    assert call(csrv, ctok, "/api/config", dict(base, ready=["size", "accept"], done=["tests", "checks", "release"]))[0] == 200
                    cfg = load_config(cfr)
                    assert cfg["gates"] == ["ship"] and cfg["models"]["implement"] == {"model": "haiku", "mode": "native"}, cfg
                    out = subprocess.run([sys.executable, BOARD_PY, "config"], cwd=cfr, capture_output=True, text=True).stdout
                    assert '"haiku"' in out and '"ship"' in out, out
                    assert json.load(open(os.path.join(cfr, ".claude", "settings.json"))) == {"permissions": {"allow": []}, "model": "opus"}, "the orchestrator model is written to settings.json, other keys stay"
                    inherit = call(csrv, ctok, "/api/config", dict(base, models={"orchestrator": {"model": "inherit"}}))
                    assert inherit[0] == 200 and json.load(open(os.path.join(cfr, ".claude", "settings.json")))["model"] == "opus", "inherit leaves settings.json as it was"
                    sfile = os.path.join(cfr, ".claude", "settings.json")
                    assert call(csrv, ctok, "/api/config", base)[0] == 200  # saved orchestrator is opus again
                    write('{"model": "opus[1m]"}\n', sfile)
                    assert call(csrv, ctok, "/api/config", base)[0] == 200 and read(sfile) == '{"model": "opus[1m]"}\n', "an unchanged orchestrator leaves settings.json byte-identical"
                    assert call(csrv, ctok, "/api/config", dict(base, models={"orchestrator": {"model": "haiku"}}))[0] == 200 and json.load(open(sfile))["model"] == "haiku", "a changed orchestrator is written"
                    write("{not json", sfile)
                    before = read(cfile)
                    st, ans = call(csrv, ctok, "/api/config", dict(base, models={"orchestrator": {"model": "sonnet"}}))
                    assert st == 400 and read(cfile) == before and read(sfile) == "{not json", (st, ans, "a malformed settings.json fails the save with nothing written")
                    write('{"model": "sonnet"}\n', sfile)
                    msg = "Change the framework with /kanban setup (it installs the framework's tools)"
                    for col in (None, "Doing", "Ready for review", "QA"):
                        write(empty if not col else empty.replace("## %s\n\n" % col, "## %s\n\n" % col + card % "Busy"), os.path.join(cfr, "backlog.md"))
                        before = read(cfile)
                        st, ans = call(csrv, ctok, "/api/config", dict(base, framework="bmad"))
                        assert st == 409 and ans == {"error": msg} and read(cfile) == before, (col, st, ans)
                        assert call(csrv, ctok, "/api/config", dict(base, tests="make " + str(col), gates=[]))[0] == 200 and load_config(cfr)["tests"] == "make " + str(col), "same-framework saves pass: " + str(col)
                    assert call(csrv, ctok, "/api/save", base)[0] == 404 and call(csrv, ctok, "/api/ping", {})[0] == 404, "setup routes stay off the board server"
                finally:
                    csrv.shutdown()
                    csrv.server_close()
                ssrv, stok = make_server(cfr, True)
                threading.Thread(target=ssrv.serve_forever, daemon=True).start()
                try:
                    assert call(ssrv, stok, "/api/config")[0] == 404 and raw(ssrv, "/setup")[0] == 404, "setup mode has no /setup or /api/config"
                    assert call(ssrv, stok, "/api/setup")[1]["fresh"] is False and call(ssrv, stok, "/api/ping", {}) == (200, {"ok": True}), "setup mode routes unchanged"
                finally:
                    ssrv.shutdown()
                    ssrv.server_close()
                for js in ("setup.js", "board.js"):
                    if shutil.which("node"):
                        assert subprocess.run(["node", "--check", os.path.join(WEB, js)]).returncode == 0, js
                setup_js = read(os.path.join(WEB, "setup.js"))
                assert "Install or update tools with /kanban setup" in setup_js and "/api/config" in setup_js, "setup.js board mode"
                for line in ("Change the framework with /kanban setup (it installs the framework's tools)", "Open the board again with /kanban web",
                             "role models from the next step", "Saved to .claude/kanban.json (not committed)"):
                    assert line in setup_js, line
                assert "via setup or the Configuration page" in read(os.path.join(KANBAN_DIR, "SKILL.md")), "SKILL.md wording"
                assert 'id="config-btn"' in read(os.path.join(WEB, "board.html")) and "/setup?token=" in read(os.path.join(WEB, "board.js")), "the Configuration button"
            finally:
                shutil.rmtree(cfr)

            # the setup server exits 3 when no ping arrives within SETUP_IDLE seconds; pings keep it up
            saved_idle = SETUP_IDLE
            patch("SETUP_IDLE", 0.5)
            try:
                srv, tok = make_server(web, True)
                threading.Thread(target=srv.serve_forever, daemon=True).start()
                started = time.monotonic()
                assert wait_setup(srv) == 3 and time.monotonic() - started < 2, "no ping: exit 3 within about 2 s"
                srv, tok = make_server(web, True)
                worker = threading.Thread(target=srv.serve_forever, daemon=True)
                worker.start()
                try:
                    t0 = time.monotonic()
                    wait_until(lambda: (call(srv, tok, "/api/ping", {}) == (200, {"ok": True})) and time.monotonic() - t0 >= 1.0, 5)  # SETUP_IDLE = 0.5
                    assert worker.is_alive(), "pings keep the setup server up for twice the idle limit"
                finally:
                    srv.shutdown()
                    srv.server_close()
            finally:
                patch("SETUP_IDLE", saved_idle)
