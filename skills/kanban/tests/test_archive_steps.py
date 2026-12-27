"""Selftest: archive, evidence, the framework steps and briefs."""

import contextlib
import io
import json
import os
import re
import shutil
import tempfile
import threading

from kanban.base import BoardError, git, read_text
from kanban.cli import run
from kanban.config import DEFAULTS, load_config
from kanban.flow import card_stage, compact_instructions, pane_data, shipped_entries
from kanban.hooks import hook
from kanban.model import Board
from kanban.moves import move_inflight
from kanban.scratchpad import scratchpad_sections
from kanban.ship import _split_check, archive, shipped_runs
from kanban.steps import _steps_branch, _steps_card, _steps_satisfied, done_missing, read_steps, step, steps_expected, steps_groups, steps_missing, steps_next, steps_reminder
from kanban.story import card_story
from .support import KANBAN_DIR


def selftest_pairs(st_repo, st_pad, cap, read, write):
    """The review/tests pair: the step engine and every reader of it accept the two members in either order."""
    ex, gr = ["x", "tests", "rev", "y"], [None, "g", "g", None]
    sat = lambda names: _steps_satisfied(ex, [{"name": n} for n in names], gr)
    assert sat(["x", "tests", "rev", "y"]) == [True] * 4
    assert sat(["x", "rev", "tests", "y"]) == [True] * 4  # both orders
    assert sat(["x", "tests"]) == [True, True, False, False]  # one member: pair and next step unmet
    assert sat(["x", "rev", "y"]) == [True, False, True, False]
    assert sat(["x", "tests", "rev"])[3] is False  # next step still needs its own line
    assert _steps_satisfied(ex, [{"name": n} for n in ["x", "tests", "rev", "y"]]) == [True] * 4  # groups=None as today
    assert steps_next(ex, gr, [{"name": "x"}, {"name": "rev"}]) == "tests"
    assert steps_next(ex, gr, [{"name": "x"}, {"name": "rev"}, {"name": "tests"}]) == "y"
    assert steps_next(ex, gr, [{"name": n} for n in ex]) == ""
    # superpowers, project: the old two-tests log with review in the middle, and the new order, stay valid
    sp = steps_expected("superpowers", "project")
    assert sp[5:9] == ["tests", "requesting-code-review", "receiving-code-review", "tests"], sp
    gsp = steps_groups("superpowers", "project")
    assert gsp[5] == gsp[6] == "review" and gsp[7] is None and gsp[8] is None, gsp
    old = ["brainstorming", "builder-check", "writing-plans", "using-git-worktrees", "subagent-driven-development",
           "tests", "requesting-code-review", "receiving-code-review", "tests", "verification-before-completion"]
    assert all(_steps_satisfied(sp, [{"name": n} for n in old], gsp)[:10])
    swapped = old[:5] + ["requesting-code-review", "tests"] + old[7:]
    assert all(_steps_satisfied(sp, [{"name": n} for n in swapped], gsp)[:10])
    assert _steps_satisfied(sp, [{"name": n} for n in old[:8]], gsp)[8] is False  # second tests needs a line after receiving
    gsk = steps_groups("speckit", "project")
    skx = steps_expected("speckit", "project")
    assert gsk[skx.index("analyze-final")] == "review" and gsk[skx.index("tests")] == "review" and gsk[skx.index("final-review")] is None, gsk
    assert steps_groups("speckit", "small") == [None, None, "review", None, None], steps_groups("speckit", "small")
    assert steps_groups("bmad", "small").count("review") == 2 and steps_groups("none", "small").count("review") == 2
    assert len(steps_groups("bmad", "project")) == len(steps_expected("bmad", "project"))

    # the QA run: a tests line logged after the pair and the step after it, then verification, ships in every framework and size
    for fw in ("superpowers", "bmad"):
        for size in ("project", "small"):
            full, grp = steps_expected(fw, size), steps_groups(fw, size)
            vi = max(i for i, n in enumerate(full) if n.startswith("verification"))
            a = grp.index("review")
            b = len(grp) - grp[::-1].index("review")  # the pair is full[a:b]; speckit small has one member
            for order in (full[a:b], full[a:b][::-1]):
                names = full[:a] + order + full[b:vi] + ["tests"] + full[vi:]
                ent = [{"name": n} for n in names]
                assert all(_steps_satisfied(full, ent, grp)), (fw, size, order, _steps_satisfied(full, ent, grp))
                assert steps_next(full, grp, ent) == "", (fw, size, order, steps_next(full, grp, ent))
            # a half-logged pair stays refused
            if b - a == 2:
                half = full[:a] + ["tests"] + full[b:vi] + ["tests"] + full[vi:]
                assert not all(_steps_satisfied(full, [{"name": n} for n in half], grp)), (fw, size, "half pair")

    def note(n, tip):
        return "make test -> 12 passed on " + tip if n in ("tests", "verification", "verification-before-completion") else "ok"

    for fw in ("superpowers", "speckit", "bmad", "none"):
        full, grp = steps_expected(fw, "project"), steps_groups(fw, "project")
        a = grp.index("review")
        b = len(grp) - 1 - grp[::-1].index("review")
        nx = full[b + 1]
        assert b == a + 1, (fw, grp)
        for order in ((full[a], full[b]), (full[b], full[a])):
            d, wt, first, tip = st_repo(fw)
            st_pad(d, full[:a] + list(order), tip)
            code, out = cap(["gate"], d)
            assert code == 0 and "next: %s" % nx in out, (fw, order, code, out)
            assert pane_data(Board(d))["doing"]["next_step"] == nx, (fw, order)
            story = card_story(d, "fx")
            assert story["fields"]["steps_expected"] == full and story["fields"]["steps_groups"] == grp, (fw, story["fields"])
            assert steps_missing(d, "fx") == nx, (fw, order, steps_missing(d, "fx"))
            # the whole log in this order ships
            d, wt, first, tip = st_repo(fw)
            st_pad(d, full[:a] + list(order) + full[b + 1:], tip)
            assert cap(["gate"], d)[0] == 0, (fw, order)
            assert cap(["evidence", "fx", "--tests", "make test", "--result", "12 passed"], d)[0] == 0, (fw, order)
            assert cap(["approval", "fx", "ship"], d)[0] == 0, (fw, order)
        # one member logged: the other is the missing step (stage 8 is past the pair), for gate, evidence and approval ship
        for have, lack in ((full[a], full[b]), (full[b], full[a])):
            d, wt, first, tip = st_repo(fw)
            st_pad(d, full[:a] + [have] + full[b + 1:], tip)
            for argv, want in ((["evidence", "fx", "--tests", "make test", "--result", "12 passed"], 1), (["approval", "fx", "ship"], 2)):
                code, out = cap(argv, d)
                assert code == want and 'cannot ship: missing step "%s"' % lack in out, (fw, have, argv, code, out)
            sp_ = os.path.join(d, "docs/superpowers/scratchpads/fx.md")
            write(read(sp_).replace("## Done", "## Step\n\n8 Verify\n\n## Done", 1), sp_)
            code, out = cap(["gate"], d)
            assert code == 1 and 'Missing step "%s"' % lack in out, (fw, have, code, out)
            assert pane_data(Board(d))["doing"]["next_step"] == lack, (fw, have)
        # the step command: either member first, and the step after the pair is refused until both are in
        for first_m, second_m in ((full[a], full[b]), (full[b], full[a])):
            d, wt, first, tip = st_repo(fw)
            st_pad(d, full[:a], tip)
            for m in (first_m, second_m):
                code, out = cap(["step", "fx", m, "--note", note(m, tip)], d)
                assert code == 0, (fw, m, code, out)
                if m == first_m:
                    code, out = cap(["step", "fx", nx, "--note", "ok"], d)
                    assert code == 1 and 'needs "%s" first' % second_m in out, (fw, first_m, code, out)
            code, out = cap(["step", "fx", nx, "--note", note(nx, tip)], d)
            assert code == 0, (fw, nx, code, out)
        d, wt, first, tip = st_repo(fw)
        st_pad(d, full[:a], tip)
        code, out = cap(["step", "fx", nx, "--note", "ok"], d)
        assert code == 1 and 'needs "%s" first' % full[a] in out, (fw, code, out)

    # the real starting state: scratchpads of cards shipped before this change, old wording and old order
    cards = os.path.join(KANBAN_DIR, "..", "..", "docs", "superpowers", "cards")
    for slug, size in (("qa-review-columns", "project"), ("start-pause-toggle", "small"), ("framework-adopt-defaults", "small"),
                       ("web-project-name", "small")):
        path = os.path.join(cards, slug + ".md")
        assert os.path.isfile(path), "the old-card fixture %s is missing" % path
        steps_block = re.search(r"^## Steps\n(.*?)(?=^## )", read(path), re.M | re.S).group(1)
        d, wt, first, tip = st_repo("superpowers", size=size)
        sp_ = os.path.join(d, "docs/superpowers/scratchpads/fx.md")
        fixed = re.sub(r"\bon [0-9a-f]{7,40}\b", "on " + tip, steps_block)
        write(read(sp_).replace("## Done", "## Steps\n" + fixed + "\n## Done", 1), sp_)
        assert steps_missing(d, "fx") is None, (slug, steps_missing(d, "fx"))
        for argv in (["gate"], ["evidence", "fx", "--tests", "make test", "--result", "12 passed"], ["approval", "fx", "ship"], ["verify"]):
            code, out = cap(argv, d)
            assert "issing step" not in out and code == 0, (slug, argv, code, out)


def check_09_board_data_slugs_quote_prompt_ship(shutil, write):
    # board data: slugs, quote, prompt, shipped tiles (own temp board, nothing shared with the sample)
    dt = os.path.realpath(tempfile.mkdtemp())
    try:
        shipped_body = ("- **Browser pages** — v0.3.0 (2026-11-28): redesigned pages. Story: `docs/superpowers/cards/browser-pages-ux.md`.\n\n"
                        "v0.2.0 (2026-11-27): x. v0.1.0 (2026-11-26): y.\n")
        with open(os.path.join(dt, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# Project\n\nBoard: running\n\n## Doing\n\n## Blocked\n\n## Backlog\n\n"
                    '- **Dup** (asked 2026-01-01) — user: "one". Size: small.\n'
                    '- **Dup** (asked 2026-01-01) — user: "two". Size: small.\n'
                    '- **Linked** (asked 2026-01-01) — user: "%s". Size: small. Scratchpad: `docs/superpowers/scratchpads/abc.md`.\n'
                    "  Prompt: Build it.\n\n## Shipped\n\n%s" % ("y" * 700, shipped_body))
        pane = pane_data(Board(dt))
        assert [c["slug"] for c in pane["backlog"] if c["title"] == "Dup"] == ["dup", "dup-2"], pane["backlog"]
        linked = [c for c in pane["backlog"] if c["title"] == "Linked"][0]
        assert linked["slug"] == "abc", linked
        assert len(linked["quote"]) == 600 and linked["quote"].startswith("y"), len(linked["quote"])
        assert linked["prompt"] == "Build it." and pane["backlog"][0]["prompt"] == "", pane["backlog"]
        assert all("quote" in c and "prompt" in c and c["accept"] == [] for c in pane["backlog"]), pane["backlog"]
        text_dt = open(os.path.join(dt, "backlog.md"), encoding="utf-8").read().replace("  Prompt: Build it.\n", "  Prompt: Build it.\n  Accept: it builds; it ships\n")
        with open(os.path.join(dt, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(text_dt)
        pane2 = pane_data(Board(dt))
        assert [c for c in pane2["backlog"] if c["title"] == "Linked"][0]["accept"] == ["it builds", "it ships"], pane2["backlog"]
        structured = {"title": "Browser pages", "version": "0.3.0", "date": "2026-11-28", "clause": "redesigned pages", "slug": "browser-pages-ux"}
        assert shipped_entries(shipped_body) == [structured], shipped_entries(shipped_body)
        shipped = pane["shipped"]
        assert len(shipped) == 3 and shipped[0] == structured, shipped
        assert [(s["slug"], s.get("legacy")) for s in shipped[1:]] == [("v0-2-0", True), ("v0-1-0", True)], shipped
    finally:
        shutil.rmtree(dt)
    # legacy prose: full clause kept past inner dots; date only when YYYY-MM-DD
    lt = os.path.realpath(tempfile.mkdtemp())
    try:
        write("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"
              "v0.2.0 (2026-11-27): the setup page (`board.py` serve) and more. v0.1.0 (2026-11-26): y.\n"
              "1.2.0 (name): x.\n", os.path.join(lt, "backlog.md"))
        legacy = {s["version"]: s for s in pane_data(Board(lt))["shipped"]}
        assert legacy["0.2.0"]["clause"] == "the setup page (`board.py` serve) and more", legacy["0.2.0"]
        assert legacy["1.2.0"]["date"] == "", legacy["1.2.0"]
    finally:
        shutil.rmtree(lt)
    # archive: a shipped card keeps its story; --from reads the commit before ship; gaps ignore shipped cards
    pad_names = ["Card", "Prompt", "Branch", "Worktree", "Head", "Step", "Done", "In flight", "Next action",
                 "Decisions", "Open findings", "Tests", "External state", "Notes", "Ledger"]

    def sections(text):
        out = {}
        for part in re.split(r"^## ", text, flags=re.M)[1:]:
            name, _, body = part.partition("\n")
            out[name.strip()] = body
        return out

    def cap(args, r):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(list(args), r)
        return code, out.getvalue()

    def to_qa(r, slug):
        """Put the Doing card in QA (the file only, no commit): archive takes a card only from there."""
        write(move_inflight(Board(r), slug, "qa"), os.path.join(r, "backlog.md"))

    repos = []

    def git_repo(files):
        r = os.path.realpath(tempfile.mkdtemp())
        repos.append(r)
        git(r, "init", "-q", "-b", "main")
        git(r, "config", "user.email", "t@example.com")
        git(r, "config", "user.name", "t")
        git(r, "config", "commit.gpgsign", "false")
        for rel, body in files.items():
            write(body, os.path.join(r, rel))
        git(r, "add", "-A")
        git(r, "commit", "-qm", "start")
        return r
    return cap, git_repo, pad_names, repos, sections, to_qa


def check_10_setup(cap, git_repo, pad_names, read, repos, sections, to_qa, write):
        card = '- **Abc card** (asked 2026-01-01) — user: "ship it". Size: small. Scratchpad: `docs/superpowers/scratchpads/abc.md`.'
        pad = "# Scratchpad: Abc card\n\n" + "".join("## %s\n\nbody %s\n\n" % (n, n) for n in pad_names)
        ar = git_repo({"backlog.md": "# Project\n\nBoard: running\n\n## Doing\n\n%s\n  Prompt: Ship it.\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n" % card,
                       "docs/superpowers/scratchpads/abc.md": pad})
        arc = os.path.join(ar, "docs/superpowers/cards/abc.md")
        to_qa(ar, "abc")
        code, out = cap(["archive", "abc"], ar)
        assert code == 0 and "Archived: docs/superpowers/cards/abc.md" in out, (code, out)
        secs = sections(read(arc))
        assert card in secs.get("Card line", ""), secs.get("Card line")
        for keep in ("Card", "Prompt", "Decisions", "Done", "Open findings", "Tests", "External state", "Notes"):
            assert keep in secs, (keep, list(secs))
        for drop in ("Branch", "Worktree", "Head", "Step", "In flight", "Next action", "Ledger"):
            assert drop not in secs, drop
        assert not os.path.exists(os.path.join(ar, "docs/superpowers/scratchpads/abc.md"))
        before = read(arc)
        code, _ = cap(["archive", "abc"], ar)
        assert code == 1 and read(arc) == before, code
        code, _ = cap(["archive", "nope"], ar)
        assert code == 1 and not os.path.exists(os.path.join(ar, "docs/superpowers/cards/nope.md"))

        xyz_card = '- **Xyz card** (asked 2026-01-01) — user: "ship xyz". Size: small. Scratchpad: `docs/superpowers/scratchpads/xyz.md`.'
        xr = git_repo({"backlog.md": "# Project\n\nBoard: running\n\n## Doing\n\n%s\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"
                                     "v0.3.0 (2026-11-28): did xyz. v0.2.0 (2026-11-27): older.\n" % xyz_card,
                       "docs/superpowers/scratchpads/xyz.md": "# Scratchpad: Xyz card\n\n## Card\n\nbody\n"})
        os.remove(os.path.join(xr, "docs/superpowers/scratchpads/xyz.md"))
        write("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"
              "v0.3.0 (2026-11-28): did xyz. v0.2.0 (2026-11-27): older.\n", os.path.join(xr, "backlog.md"))
        git(xr, "add", "-A")
        git(xr, "commit", "-qm", "ship xyz")
        ship = git(xr, "rev-parse", "HEAD").stdout.strip()
        code, out = cap(["archive", "xyz", "--from", ship], xr)
        assert code == 0, (code, out)
        xs = sections(read(os.path.join(xr, "docs/superpowers/cards/xyz.md")))
        assert xyz_card in xs.get("Card line", ""), xs.get("Card line")
        back = read(os.path.join(xr, "backlog.md"))
        assert "- **Xyz card** — v0.3.0 (2026-11-28): did xyz. Story: `docs/superpowers/cards/xyz.md`." in back, back
        shipped_prose = "\n".join(l for l in back.split("## Shipped", 1)[1].splitlines() if not l.startswith("- "))
        assert "v0.3.0 (" not in shipped_prose and "v0.2.0 (" in shipped_prose, shipped_prose
        try:
            shipped_runs("# P\n\n## Shipped \n\n- **A** — v1.0.0 (2026-01-01): x.\n")
            trailing_ok = True
        except BoardError:
            trailing_ok = False
        assert trailing_ok, 'a "## Shipped " heading with a trailing space is still the Shipped section'

        def ship_repo(prose):
            qc = '- **Q card** (asked 2026-01-01) — user: "ship q". Size: small. Scratchpad: `docs/superpowers/scratchpads/q.md`.'
            qr = git_repo({"backlog.md": "# Project\n\nBoard: running\n\n## Doing\n\n%s\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n%s\n" % (qc, prose),
                           "docs/superpowers/scratchpads/q.md": "# Scratchpad: Q card\n\n## Done\n\nbody\n"})
            os.remove(os.path.join(qr, "docs/superpowers/scratchpads/q.md"))
            write("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n%s\n" % prose, os.path.join(qr, "backlog.md"))
            git(qr, "add", "-A")
            git(qr, "commit", "-qm", "ship q")
            return qr, git(qr, "rev-parse", "HEAD").stdout.strip()

        # --from never reaches git as an option, writes nothing on error, and reads the prose as it was at that commit
        fr, fship = ship_repo("v0.3.0 (2026-11-28): x.")
        before_back = read(os.path.join(fr, "backlog.md"))
        code, _ = cap(["archive", "q", "--from", "-foo"], fr)
        assert code == 1 and not os.path.exists(os.path.join(fr, "docs/superpowers/cards/q.md")), code
        assert read(os.path.join(fr, "backlog.md")) == before_back, "a failed --from writes no backlog.md"
        fr2, fship2 = ship_repo("v0.3.0 (2026-11-28): x.")
        write("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"
              "v0.3.0 (2026-11-28): x. v0.4.0 (2026-11-29): y.\n", os.path.join(fr2, "backlog.md"))
        git(fr2, "commit", "-qam", "later: v0.4.0")
        code, out = cap(["archive", "q", "--from", fship2], fr2)
        assert code == 0, (code, out)
        qback = read(os.path.join(fr2, "backlog.md"))
        assert "- **Q card** — v0.3.0 (2026-11-28): x. Story: `docs/superpowers/cards/q.md`." in qback, qback
        qprose = "\n".join(l for l in qback.split("## Shipped", 1)[1].splitlines() if not l.startswith("- "))
        assert "v0.3.0 (" not in qprose and "v0.4.0 (" in qprose, qprose
        # a write that fails leaves no archive behind
        fr3, fship3 = ship_repo("v0.3.0 (2026-11-28): x.")
        os.chmod(os.path.join(fr3, "backlog.md"), 0o444)
        try:
            code, _ = cap(["archive", "q", "--from", fship3], fr3)
        finally:
            os.chmod(os.path.join(fr3, "backlog.md"), 0o644)
        assert code == 1 and not os.path.exists(os.path.join(fr3, "docs/superpowers/cards/q.md")), code

        # evidence: a block from git output, replaced on rerun, findings copied, archive keeps it
        ev = git_repo({"backlog.md": "# P\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n",
                       "docs/superpowers/scratchpads/ev.md": "# Scratchpad: Ev\n\n## Branch\n\nfeat/ev\n\n## Open findings\n\nnone\n\n## Release\n\nnone yet\n\n## Ledger\n\n## Evidence\n\nkeep me\n"})
        evp = os.path.join(ev, "docs/superpowers/scratchpads/ev.md")
        git(ev, "checkout", "-q", "-b", "feat/ev")
        for n in ("a", "b"):
            write(n + "\n", os.path.join(ev, n + ".txt"))
            git(ev, "add", "-A")
            git(ev, "commit", "-qm", "add " + n)
        git(ev, "checkout", "-q", "main")
        code, out = cap(["evidence", "ev", "--tests", "make test", "--result", "5 passed", "--check", "it works :: ran it"], ev)
        pad_ev = read(evp)
        assert code == 0 and out.startswith("## Evidence\n"), (code, out)
        assert "`make test` -> 5 passed" in out and "2 files changed" in out and " add b; " in out, out
        assert "Open findings: none" in out and "- [x] it works \u2014 ran it" in out, out
        assert pad_ev.index("## Evidence") < pad_ev.index("## Release") < pad_ev.index("## Ledger") and "keep me" in pad_ev, pad_ev
        write(pad_ev.replace("## Open findings\n\nnone", "## Open findings\n\nF1 broken"), evp)
        code, out = cap(["evidence", "ev", "--tests", "t", "--result", "ok"], ev)
        pad_ev = read(evp)
        assert code == 0 and "Open findings: F1 broken" in out and pad_ev.count("## Evidence") == 2 and "make test" not in pad_ev, pad_ev
        write(read(os.path.join(ev, "backlog.md")).replace("## Backlog\n\n", "## Backlog\n\n- **Ev** (asked 2026-01-01) \u2014 user: \"x\". Size: small. Scratchpad: `docs/superpowers/scratchpads/ev.md`.\n  Accept: one; two\n\n"), os.path.join(ev, "backlog.md"))
        for lazy in ("one", "one ::", "one :: tests pass", "one :: All tests passed.", "one :: OK", "one :: works", "one :: it works", "one :: it passes", "one :: 12 passed", "one :: all 12 tests pass", "one :: tests have passed"):
            code, out = cap(["evidence", "ev", "--tests", "t", "--result", "ok", "--check", lazy], ev)
            assert code == 1 and "what you saw" in out and "one" in out, (lazy, code, out)
        code, out = cap(["evidence", "ev", "--tests", "t", "--result", "ok", "--check", "one :: proof"], ev)
        assert code == 0 and "WARNING: no --check for: two (" in out, out
        code, out = cap(["evidence", "ev", "--tests", "t", "--result", "ok", "--check", "one :: proof", "--check", "two :: Not proven: the dark page, the UI minutes were used up"], ev)
        assert code == 0 and "- [x] one \u2014 proof" in out and "- [ ] two \u2014 Not proven: the dark page" in out and "WARNING: no --check" not in out, out
        saved = lambda: json.loads(read(os.path.join(ev, "docs/superpowers/scratchpads/ev.json")))
        # the state file: tasks through board.py task, the proofs by their words, and both writers keep the other's parts
        assert cap(["task", "ev", "Parse the file"], ev)[0] == 0 and cap(["task", "ev", "Show it"], ev)[0] == 0
        code, out = cap(["task", "ev", "1", "done", "abc1234"], ev)
        assert code == 0 and out == "[x] 1 Parse the file (abc1234)\n[ ] 2 Show it\n", out
        assert git(ev, "log", "-1", "--format=%s").stdout.strip() == "tasks: ev"
        for bad in (["3", "done"], ["0", "done"], ["1"], ["1", "undone"], [" "], ["a", "b"]):
            assert cap(["task", "ev"] + bad, ev)[0] == 1, bad
        assert cap(["task", "nope", "x"], ev)[0] == 1 and len(saved()["tasks"]) == 2
        code, out = cap(["evidence", "ev", "--tests", "t", "--result", "ok", "--check", "one :: p", "--check", "two :: q"], ev)
        assert code == 0 and "no --check for" not in out, out
        assert [a["item"] for a in saved()["accept"]] == ["one", "two"] and saved()["tests"]["result"] == "ok" and len(saved()["tasks"]) == 2, saved()
        card_ev = next(c for c in Board(ev).cards("Backlog") if c.title == "Ev")
        pad_ev = read(evp)
        assert not [m for m in done_missing(ev, card_ev, pad_ev, saved()) if m[0] == "checks"]
        reworded = dict(saved(), accept=[{"item": "one", "proof": "p"}, {"item": "something else", "proof": "q"}])
        assert [m for m in done_missing(ev, card_ev, pad_ev, reworded) if m[0] == "checks"] == [("checks", "no evidence --check for: two")]
        assert _split_check("pytest t.py::test_a  passes :: ran it", ["pytest t.py::test_a passes"]) == ("pytest t.py::test_a passes", "ran it")
        assert _split_check("other :: a :: b", ["x"]) == ("other", "a :: b")
        assert not [m for m in done_missing(ev, card_ev, pad_ev, {}) if m[0] == "checks"], "a card without the file counts the ticks as before"
        assert cap(["evidence", "../x", "--tests", "t", "--result", "r"], ev)[0] == 1
        assert cap(["evidence", "ev", "--tests", "t"], ev)[0] == 1
        code, _ = cap(["archive", "ev"], ev)
        assert code == 0 and "## Evidence\n\n- Tests: `t` -> ok" in read(os.path.join(ev, "docs/superpowers/cards/ev.md"))
        assert not os.path.exists(os.path.join(ev, "docs/superpowers/scratchpads/ev.json"))

        # step: the framework's required steps, logged in order with cheap proofs
        def st_repo(fw, size="project", card_extra="", pad=None, tests="make test", day="2026-01-01"):
            pad = pad or ("# Scratchpad: Fx\n\n## Branch\n\nfeat/fx\n\n## Plan\n\nDo the thing.\n\n## Decisions\n\nnone\n\n"
                          "## Done\n\nnone\n\n## Ledger\n\nL\n")
            sz = ("Size: %s. " % size) if size else ""
            card = ('- **Fx card** (asked %s) — user: "x". %sPhase: build. Branch: `feat/fx`. Spec: `docs/superpowers/specs/fx.md`. '
                    'Plan: `docs/superpowers/plans/fx.md`. %sScratchpad: `docs/superpowers/scratchpads/fx.md`.\n  Prompt: P.\n') % (day, sz, card_extra)
            d = git_repo({"backlog.md": "# P\n\nBoard: running\n\n## Doing\n\n" + card + "\n## Backlog\n\n## Blocked\n\n## Shipped\n\n",
                          ".claude/kanban.json": json.dumps({"framework": fw, "tests": tests, "steps": True, "ready": [], "done": []}),
                          "docs/superpowers/scratchpads/fx.md": pad, "a.txt": "0\n"})
            wt = d + "-wt"
            git(d, "worktree", "add", "-q", "-b", "feat/fx", wt)
            repos.append(wt)
            write("code\n", os.path.join(wt, "code.txt"))
            git(wt, "add", "-A")
            git(wt, "commit", "-qm", "code")
            first = git(wt, "rev-parse", "--short", "HEAD").stdout.strip()
            write("doc\n", os.path.join(wt, "docs", "note.md"))
            git(wt, "add", "-A")
            git(wt, "commit", "-qm", "docs")
            return d, wt, first, git(wt, "rev-parse", "--short", "HEAD").stdout.strip()

        d, wt, first, tip = st_repo("superpowers")
        sp = os.path.join(d, "docs/superpowers/scratchpads/fx.md")
        code, out = cap(["step", "fx", "bogus"], d)
        assert code == 1 and "not a step of superpowers; allowed:" in out, (code, out)
        code, out = cap(["step", "fx", "writing-plans", "--note", "x"], d)
        assert code == 1 and 'needs "brainstorming" first' in out, (code, out)
        assert cap(["step", "fx", "brainstorming"], d)[0] == 1, "no committed spec"
        write("spec\n", os.path.join(d, "docs/superpowers/specs/fx.md"))
        assert cap(["step", "fx", "brainstorming"], d)[0] == 1, "spec written but not committed"
        git(d, "add", "-A")
        git(d, "commit", "-qm", "spec")
        code, out = cap(["step", "fx", "brainstorming"], d)
        assert code == 0 and "- 1 brainstorming — " in read(sp), (code, out, read(sp))
        assert "## Steps" in read(sp) and read(sp).index("## Steps") < read(sp).index("## Done") < read(sp).index("## Ledger"), read(sp)
        assert cap(["step", "fx", "builder-check", "--skip", "short"], d)[0] == 1
        for nope in ("tests", "verification-before-completion", "finishing-a-development-branch"):
            code, out = cap(["step", "fx", nope, "--skip", "hot fix, outage, no time to plan"], d)
            assert code == 1 and "cannot be skipped" in out, (nope, code, out)
        code, out = cap(["step", "fx", "builder-check", "--skip", "hot fix, outage, no time to plan"], d)
        assert code == 0 and "builder-check — SKIPPED — hot fix, outage, no time to plan" in read(sp), (code, out)
        assert "my call: skipped builder-check — why: hot fix, outage, no time to plan" in scratchpad_sections(read(sp))["Decisions"], read(sp)
        code, out = cap(["step", "fx", "brainstorming", "--note", "x\n- y | <script>—z"], d)
        assert code == 0 and "x - y | <script>—z" in read(sp), read(sp)
        code, out = cap(["step", "fx", "brainstorming", "--note", "- leading"], d)
        assert code == 0 and re.search(r"^- 4 brainstorming — [^\n]* — leading$", read(sp), re.M), read(sp)
        assert cap(["step", "fx", "writing-plans"], d)[0] == 1, "no committed plan"
        write("plan\n", os.path.join(d, "docs/superpowers/plans/fx.md"))
        git(d, "add", "-A")
        git(d, "commit", "-qm", "plan")
        assert cap(["step", "fx", "writing-plans"], d)[0] == 0
        assert cap(["step", "fx", "using-git-worktrees"], d)[0] == 0
        assert cap(["step", "fx", "test-driven-development"], d)[0] == 1, "small-only step"
        assert cap(["step", "fx", "subagent-driven-development"], d)[0] == 0
        cmd = "make test"
        code, out = cap(["step", "fx", "tests", "--note", "12 passed on " + tip], d)
        assert code == 1 and "make test" in out, (code, out)
        code, out = cap(["step", "fx", "tests", "--note", "%s -> 12 passed on %s" % (cmd, git(d, "rev-parse", "--short", "main").stdout.strip())], d)
        assert code == 1, "stale sha (code commits came after it)"
        code, out = cap(["step", "fx", "tests", "--red", "--note", "%s -> 1 failed on %s" % (cmd, first)], d)
        assert code == 0 and re.search(r"tests — [^\n]* — RED", read(sp)), (code, out, read(sp))
        code, out = cap(["step", "fx", "tests", "--note", "%s -> 12 passed on %s" % (cmd, tip)], d)
        assert code == 0, (code, out)
        errs = []

        def log(*a):
            try:
                step(d, "fx", *a)
            except Exception as e:
                errs.append(e)
        ts = [threading.Thread(target=log, args=("requesting-code-review",)),
              threading.Thread(target=log, args=("systematic-debugging", "root cause: x"))]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        steps = read_steps(read(sp))
        assert not errs, errs
        assert {"requesting-code-review", "systematic-debugging"} <= {s["name"] for s in steps}, (errs, read(sp))
        assert [s["n"] for s in steps] == list(range(1, len(steps) + 1)) and read(sp).endswith("\nL\n"), read(sp)
        assert read_steps(read(sp))[1]["state"] == "skipped" and steps_expected("superpowers", "project").count("tests") == 2
        assert steps_expected("superpowers", "small")[:3] == ["using-git-worktrees", "test-driven-development", "tests"]
        assert steps_missing(d, "fx") == "receiving-code-review", steps_missing(d, "fx")
        assert steps_missing(d, "fx", upto="receiving-code-review") is None

        # review fixes: bad slug, repeated slot order, bmad start from the asked date (not file ctime)
        d, wt, first, tip = st_repo("superpowers")
        code, out = cap(["step", "a/b", "brainstorming"], d)
        assert code == 1 and "not a card slug" in out and "Traceback" not in out, (code, out)
        code, out = cap(["step", "../x", "brainstorming"], d)
        assert code == 1 and "not a card slug" in out, (code, out)
        # enforcement: gate, evidence, approval ship, archive, retro, status
        def st_pad(d, items, tip, drop=()):
            """Write ## Steps straight into the scratchpad: items are names or (name, when, note); a tests-like name gets a green note."""
            sp = os.path.join(d, "docs/superpowers/scratchpads/fx.md")
            lines = []
            for it in items:
                if it in drop:
                    continue
                name, when, note = (it, "2026-11-28T00:00:00", "ok") if isinstance(it, str) else it
                if isinstance(it, str) and name in ("tests", "verification", "verification-before-completion"):
                    note = "make test -> 12 passed on " + tip
                lines.append("- %d %s — %s — %s" % (len(lines) + 1, name, when, note))
            body = re.sub(r"^## Steps\n.*?(?=^## )", "", read(sp), flags=re.M | re.S)
            write(body.replace("## Done", "## Steps\n\n" + "\n".join(lines) + "\n\n## Done", 1), sp)

        for fw in ("superpowers", "bmad"):
            full = steps_expected(fw, "project")
            mid = full[2]
            d, wt, first, tip = st_repo(fw)
            st_pad(d, full, tip)
            code, out = cap(["gate"], d)
            assert code == 0 and "Go on." in out, (fw, code, out)
            assert cap(["evidence", "fx", "--tests", "make test", "--result", "12 passed"], d)[0] == 0, fw
            assert cap(["approval", "fx", "ship"], d)[0] == 0, fw
            d, wt, first, tip = st_repo(fw)
            st_pad(d, full, tip, drop=(mid,))
            for argv, want in ((["evidence", "fx", "--tests", "make test", "--result", "12 passed"], 1), (["approval", "fx", "ship"], 2)):
                code, out = cap(argv, d)
                assert code == want and 'cannot ship: missing step "%s"' % mid in out, (fw, argv, code, out)
            # the step command names the missing earlier step too
            code, out = cap(["step", "fx", full[3], "--note", "x"], d)
            assert code == 1 and 'needs "%s" first' % mid in out, (fw, code, out)
            code, out = cap(["gate"], d)
            assert code == 1 and 'Missing step "%s"' % mid in out, (fw, code, out)
            d, wt, first, tip = st_repo(fw)
            st_pad(d, full[:2], tip)
            code, out = cap(["gate"], d)
            assert code == 0 and "next: %s" % full[2] in out and "Go on." in out, (fw, code, out)
            sp = os.path.join(d, "docs/superpowers/scratchpads/fx.md")
            write(read(sp).replace("## Done", "## Step\n\n7 Tests\n\n## Done", 1), sp)
            code, out = cap(["gate"], d)
            assert code == 1 and 'Missing step "%s"' % full[2] in out, "a stage past a missing step: %s %s %s" % (fw, code, out)

        selftest_pairs(st_repo, st_pad, cap, read, write)

        # a rebase after the log: a stand-in commit that changes code (an empty commit would still pass branch_tip_ok)
        d, wt, first, tip = st_repo("superpowers")
        st_pad(d, steps_expected("superpowers", "project"), tip)
        assert cap(["evidence", "fx", "--tests", "make test", "--result", "ok"], d)[0] == 0, "logged on the tip"
        write("rebased\n", os.path.join(wt, "code.txt"))
        git(wt, "add", "-A")
        git(wt, "commit", "-qm", "rebased")
        sha_new = git(wt, "rev-parse", "--short", "HEAD").stdout.strip()
        assert sha_new != tip
        code, out = cap(["evidence", "fx", "--tests", "make test", "--result", "ok"], d)
        assert code == 1 and "does not name the branch tip" in out, (code, out)  # approval ship has no sha check of its own
        for n in ("tests", "verification-before-completion"):
            code, out = cap(["step", "fx", n, "--note", "make test -> ok on " + sha_new], d)
            assert code == 0, (n, code, out)
        code, out = cap(["evidence", "fx", "--tests", "make test", "--result", "ok"], d)
        assert code == 0, out
        logged = [e["name"] for e in read_steps(read(os.path.join(d, "docs/superpowers/scratchpads/fx.md")))]
        assert logged.count("tests") == 3, logged  # parallel run, the second slot, and the post-rebase run

        full = steps_expected("superpowers", "project")

        # back-compat: a scratchpad with no ## Steps (old template) passes with one warning; config steps:false is silent
        d, wt, first, tip = st_repo("superpowers")
        warn = "WARNING: fx has no Steps record"
        for argv in (["gate"], ["evidence", "fx", "--tests", "make test", "--result", "12 passed"], ["approval", "fx", "ship"]):
            code, out = cap(argv, d)
            assert code == 0 and out.count(warn) == 1, (argv, code, out)
        to_qa(d, "fx")
        code, out = cap(["archive", "fx"], d)
        assert code == 0 and out.count(warn) == 1, (code, out)
        d, wt, first, tip = st_repo("superpowers")
        write(json.dumps({"framework": "superpowers", "tests": "make test", "steps": False, "ready": [], "done": []}), os.path.join(d, ".claude/kanban.json"))
        st_pad(d, full[:1], tip)
        for argv in (["gate"], ["evidence", "fx", "--tests", "make test", "--result", "12 passed"], ["approval", "fx", "ship"]):
            code, out = cap(argv, d)
            assert code == 0 and "WARNING: fx" not in out and "Missing" not in out, (argv, code, out)

        # the evidence tests entries must name the (rebased) branch tip
        d, wt, first, tip = st_repo("superpowers")
        st_pad(d, full, tip)
        git(wt, "commit", "-q", "--amend", "-m", "docs rebased", "--allow-empty")
        code, out = cap(["evidence", "fx", "--tests", "make test", "--result", "12 passed"], d)
        assert code == 1 and "rebased" in out and "tests" in out, (code, out)
        code, out = cap(["approval", "fx", "ship"], d)
        new_tip = git(wt, "rev-parse", "--short", "HEAD").stdout.strip()
        st_pad(d, full, new_tip)
        assert cap(["evidence", "fx", "--tests", "make test", "--result", "12 passed"], d)[0] == 0
        st_pad(d, [("tests", "2026-11-28T00:00:00", "make test -> 12 passed")] + full[1:], new_tip, drop=("tests",))
        # branch: the card's Branch: field wins over the scratchpad's
        card = _steps_card(d, "fx")
        assert _steps_branch({"Branch": "feat/old"}, card) == "feat/fx"
        assert _steps_branch({"Branch": "feat/fx"}, None) == "feat/fx"
        # lean default: no steps key means steps off; a card ships with no step log, and the hook neither denies nor reminds
        assert DEFAULTS["steps"] is False
        d, wt, first, tip = st_repo("superpowers", day="2026-11-29")
        write(json.dumps({"framework": "superpowers", "tests": "make test", "ready": [], "done": []}), os.path.join(d, ".claude/kanban.json"))
        assert load_config(d)["steps"] is False and "Steps" not in scratchpad_sections(read(os.path.join(d, "docs/superpowers/scratchpads/fx.md")))
        for argv in (["gate"], ["evidence", "fx", "--tests", "make test", "--result", "12 passed"], ["approval", "fx", "ship"]):
            code, out = cap(argv, d)
            assert code == 0 and "WARNING: fx" not in out and "Missing" not in out and "step" not in out.lower(), (argv, code, out)
        to_qa(d, "fx")
        code, out = cap(["archive", "fx"], d)
        assert code == 0 and "step" not in out.lower() and "WARNING" not in out, (code, out)
        d, wt, first, tip = st_repo("superpowers", day="2026-11-29")
        write(json.dumps({"framework": "superpowers", "tests": "make test", "ready": [], "done": []}), os.path.join(d, ".claude/kanban.json"))
        for call_ in ({"tool_input": {"description": "implement: build", "prompt": "just do it"}},
                      {"tool_input": {"description": "tests: run", "prompt": "run them"}},
                      {"tool_input": {"command": "make test", "description": "run tests"}}):
            assert hook(d, call_) is None, call_
        assert steps_reminder(d, {"tool_input": {"description": "implement: build", "prompt": "no header"}}) is None
        return d, full, st_pad, st_repo


def check_11_archive_takes_the_steps_lock_the_h(cap, full, st_pad, st_repo, write):
        # archive takes the steps lock; the hook checks the tests command before it parses the board
        import inspect
        assert "_steps_lock" in inspect.getsource(archive)
        d, wt, first, tip = st_repo("superpowers", tests="make test")
        os.remove(os.path.join(d, "backlog.md"))  # no board to parse: a plain command is still answered before the board is read
        assert steps_reminder(d, {"tool_input": {"command": "ls", "description": "x"}}) is None

        # brief: the filled header for a subagent; hook reminders (advice, never a deny)
        d, wt, first, tip = st_repo("superpowers")
        code, out = cap(["brief", "fx", "test-driven-development", "--role", "implement"], d)
        assert code == 0 and "Framework: superpowers" in out and "Read first: superpowers:test-driven-development" in out, (code, out)
        assert "Card: x   Task:" in out and "Autonomous:" in out and "Role: implement" in out, out
        assert "board.py step fx" not in out.split("Autonomous:")[0] and "When done run" not in out, "only the tests role logs a step: " + out
        code, out = cap(["brief", "fx"], d)
        assert code == 0 and "slug `fx`" in out and "`openkanban:card-lead` loop" in out and "board.py" in out and "<=10 lines" in out, (code, out)
        assert "Phase done:" in out and "steps 3 to 8" not in out, "the brief stops the card agent at its stage's end: " + out
        for phase, stage in (("intake", "size and build"), ("size", "size and build"), ("spec", "size and build"), ("build", "size and build"),
                             ("review", "review"), ("fix", "fixes, QA and ship"), ("qa", "fixes, QA and ship"), ("ship", "fixes, QA and ship"), ("anything new", "size and build")):
            assert card_stage(phase)[0] == stage, (phase, card_stage(phase))
        # review: a read-only agent gets the diff as a file, and one command records its report and hands the card on
        was = read_text(os.path.join(d, "backlog.md"))
        write(re.sub(r"(\*\*Fx card\*\*.*?Phase: )\w+", r"\1Review", was).replace('user: "x"', 'user: "x Phase: review y"', 1), os.path.join(d, "backlog.md"))
        git(d, "commit", "-qam", "phase")
        code, out = cap(["brief", "fx"], d)
        diff = re.search(r"diff is in `([^`]+)`", out)
        assert code == 0 and out.startswith("Agent: openkanban:reviewer") and diff and "card-lead" not in out, out
        assert read_text(diff.group(1)) == git(d, "diff", "main...feat/fx").stdout and read_text(diff.group(1)).strip(), "the whole branch, nothing else"
        assert not git(d, "status", "--porcelain").stdout.strip(), "the diff file is outside the working tree"
        # the hook saved the report word for word; without one, or when the commit fails, nothing changes
        path, folder = os.path.join(d, "docs/superpowers/scratchpads/fx.md"), os.path.join(d, ".git", "kanban-review", "fx")
        before = read_text(path), read_text(os.path.join(d, "backlog.md"))
        code, out = cap(["reviewed", "fx"], d)
        assert code == 1 and "no report is saved" in out and cap(["reviewed", "nope"], d)[0] == 1, (code, out)
        os.makedirs(folder)
        write("a.py:3 doesn't handle `empty` input\n## Not a heading\nVerdict: fix 1", os.path.join(folder, "a1.md"))
        stop = os.path.join(d, ".git", "hooks", "pre-commit")
        write("#!/bin/sh\nexit 1\n", stop)
        os.chmod(stop, 0o755)
        assert cap(["reviewed", "fx"], d)[0] == 1 and before == (read_text(path), read_text(os.path.join(d, "backlog.md"))), "a failed commit leaves both files"
        assert not git(d, "status", "--porcelain").stdout.strip(), "nothing staged either"
        os.remove(stop)
        # a risky card: two reviewers, two reports
        text = read_text(os.path.join(d, "backlog.md"))
        assert "two of them" not in cap(["brief", "fx"], d)[1]
        write(text.replace("Phase: Review", "Risk: none. Phase: Review"), os.path.join(d, "backlog.md"))
        assert "two of them" not in cap(["brief", "fx"], d)[1], "no risk is no risk"
        for risky in (text.replace("Phase: Review", "Risk: moves user data. Phase: Review"), re.sub(r"(\*\*Fx card\*\*[^\n]*\n)", r"\1  Risk: moves user data\n", text)):
            write(risky, os.path.join(d, "backlog.md"))
            git(d, "commit", "-qam", "risk")
            first = cap(["brief", "fx"], d)[1].split("\n")[0]
            code, out = cap(["reviewed", "fx"], d)
            assert "two of them" in first and "moves user data" in first and code == 1 and "second reviewer" in out, (first, code, out)
        write("b.py:1 second opinion\nVerdict: ship", os.path.join(folder, "a2.md"))
        code, out = cap(["reviewed", "fx"], d)
        parts = scratchpad_sections(read_text(path))
        assert code == 0 and "a.py:3 doesn't handle `empty`" in parts["Open findings"] and "second opinion" in parts["Open findings"] and "Not a heading" in parts["Open findings"], (code, out, parts)
        now = read_text(os.path.join(d, "backlog.md"))
        assert "Phase: fix" in now and "Phase: Review" not in now and now.count("x Phase: review y") == before[1].count("x Phase: review y"), "the card's own Phase, never the user's words: " + now
        assert not git(d, "status", "--porcelain").stdout.strip() and not os.path.isdir(folder), "one commit, the report used up"
        assert json.loads(read_text(path[:-2] + "json"))["phase"] == "fix"
        assert cap(["brief", "fx"], d)[1].startswith("Agent: openkanban:card") and cap(["reviewed", "fx"], d)[0] == 1, "one report per review"
        write(was, os.path.join(d, "backlog.md"))
        git(d, "commit", "-qam", "back")
        code, out = cap(["brief", "fx"], d)
        code, again = cap(["brief", "fx", "--restart"], d)  # after an `Autocompact is thrashing` failure: the same brief plus a stricter context line
        assert code == 0 and again.startswith(out.rstrip("\n")) and "Autocompact is thrashing" in again and "offset/limit" in again and "tail" in again, (code, again)
        assert cap(["brief", "no-such-card"], d)[0] == 1
        assert cap(["brief"], d)[0] == 64, "no slug: the usage, not a crash"
        with contextlib.redirect_stdout(io.StringIO()) as said:
            compact_instructions(Board(d))
        assert "slug fx" in said.getvalue() and "Phase:" in said.getvalue() and "scratchpad" in said.getvalue(), said.getvalue()
        code, out = cap(["brief", "fx", "tests"], d)
        assert code == 0 and "Role: tests" in out and 'board.py step fx tests --note "' in out, (code, out)
        for skill, role in (("implementer", "implement"), ("reviewer", "review"), ("researcher", "research")):
            code, out = cap(["brief", "fx", "test-driven-development", "--role", skill], d)  # the role skills' own names work too
            assert code == 0 and "Role: %s\n" % role in out, (skill, code, out)
        assert cap(["brief", "fx", "test-driven-development", "--role", "bogus"], d)[0] == 1
        code, out = cap(["brief", "fx", "receiving-code-review"], d)
        assert code == 0 and "lead only" in out, (code, out)
        code, out = cap(["brief", "fx", "bogus"], d)
        assert code == 1 and "not a step of superpowers" in out, (code, out)
        # the skill files: named by path from this project's install, by framework, stage and size; the card agent has no Skill tool
        home, was_home = tempfile.mkdtemp(), os.environ.get("CLAUDE_CONFIG_DIR")
        os.environ["CLAUDE_CONFIG_DIR"] = home
        try:
            assert "Not installed" in cap(["brief", "fx"], d)[1], "no plugin list: said, not a crash"
            for ver, names in (("1", ("test-driven-development",)), ("2", ("test-driven-development", "brainstorming", "writing-plans", "executing-plans", "systematic-debugging", "verification-before-completion")), ("9", ("test-driven-development",))):
                for n in names:
                    os.makedirs(os.path.join(home, ver, "skills", n))
                    write("x", os.path.join(home, ver, "skills", n, "SKILL.md"))
            os.makedirs(os.path.join(home, "plugins"))
            write(json.dumps({"plugins": {"superpowers@m": [{"scope": "user", "installPath": os.path.join(home, "1")},
                {"scope": "project", "projectPath": "/elsewhere", "installPath": os.path.join(home, "9")},
                {"scope": "project", "projectPath": d, "installPath": os.path.join(home, "2")}]}}), os.path.join(home, "plugins", "installed_plugins.json"))
            code, out = cap(["brief", "fx"], d)
            paths = re.findall(r"^- \S+: `(.+)`$", out, re.M)
            assert code == 0 and paths and all(os.path.isfile(p) for p in paths) and "Not installed" not in out, out
            assert os.path.join(home, "2", "skills", "test-driven-development", "SKILL.md") in paths and "On a project card also:\n- superpowers:brainstorming" in out, out
            assert "openkanban:implementer: `" in out and out.index("Only if needed") < out.index("superpowers:systematic-debugging: `"), out
            assert "Read first: superpowers:test-driven-development (`%s" % home in cap(["brief", "fx", "test-driven-development"], d)[1]
            board_md = os.path.join(d, "backlog.md")
            kept = read_text(board_md)
            write(kept.replace("Size: project.", "Size: small. UI: yes.").replace("Phase: build", "Phase: qa"), board_md)
            code, out = cap(["brief", "fx"], d)
            assert out.startswith("Agent: openkanban:card-ui\n") and "verification-before-completion: `" in out and "brainstorming" not in out, out
            for line, agent in (("  UI: yes.", "card-ui"), ("  UI: no.", "card"), ('  Note: "UI: yes."', "card")):  # a line of its own, as Accept: is
                write(re.sub(r"(?m)^(- \*\*.*Phase: build.*)$", lambda m: m.group(1) + "\n" + line, kept), board_md)
                assert cap(["brief", "fx"], d)[1].startswith("Agent: openkanban:%s\n" % agent), line
            write(kept, board_md)
            os.makedirs(os.path.join(d, ".claude", "skills", "house"))
            write("x", os.path.join(d, ".claude", "skills", "house", "SKILL.md"))
            assert "- house: `" in cap(["brief", "fx", "--restart", "--skill", "house"], d)[1]
            code, out = cap(["brief", "fx", "--skill", "ghost"], d)
            assert code == 1 and "no skill ghost" in out and cap(["brief", "fx", "--skill"], d)[0] == 1, out
        finally:
            os.environ.pop("CLAUDE_CONFIG_DIR") if was_home is None else os.environ.update(CLAUDE_CONFIG_DIR=was_home)
            shutil.rmtree(home)
        for fw, files, wanted in (("speckit", ("commands/speckit.specify.md", "commands/speckit.implement.md"), ("speckit.specify", "speckit.implement")),
                                  ("speckit", ("skills/speckit-plan/SKILL.md",), ("speckit-plan",)),
                                  ("bmad", ("skills/bmad-create-prd/SKILL.md", "skills/bmad-edit-prd/SKILL.md", "skills/bmad-agent-dev/SKILL.md", "skills/bmad-dev-story/SKILL.md"), ("bmad-create-prd", "bmad-dev-story")),
                                  ("bmad", ("commands/bmad/bmm/agents/pm.md", "commands/dev.md"), ("pm",)), ("none", (), ())):
            d2, _, _, _ = st_repo(fw)
            for f in files:
                os.makedirs(os.path.dirname(os.path.join(d2, ".claude", f)), exist_ok=True)
                write("x", os.path.join(d2, ".claude", f))
            out = cap(["brief", "fx"], d2)[1]
            assert set(re.findall(r"^- (?!openkanban:)(\S+): `", out, re.M)) == set(wanted), (fw, out)
        code, out = cap(["brief", "nope", "tests"], d)
        assert code == 1, (code, out)
        for fw in ("speckit", "bmad", "none"):
            d2, _, _, _ = st_repo(fw)
            code, out = cap(["brief", "fx", steps_expected(fw, "project")[-1]], d2)
            assert code == 0 and "Read first: " in out and ("Framework: %s" % ("plain" if fw == "none" else fw)) in out, (fw, code, out)

        def ctx(r):
            return (r or {}).get("hookSpecificOutput", {})
        r = hook(d, {"tool_input": {"description": "implement: build the thing", "prompt": "Do it."}})
        assert "board.py brief" in ctx(r).get("additionalContext", "") and "permissionDecision" not in ctx(r), r
        assert hook(d, {"tool_input": {"description": "implement: build", "prompt": "Framework: superpowers\nRead first: x"}}) is None
        assert hook(d, {"tool_input": {"description": "other: docs", "prompt": "Do it."}}) is None
        r = hook(d, {"tool_input": {"command": "make test", "description": "run them"}})
        assert "tests role" in ctx(r).get("additionalContext", "") and "permissionDecision" not in ctx(r), r
        assert hook(d, {"tool_input": {"command": "make test", "description": "tests-native: the lead acts as tests"}}) is None
        assert hook(d, {"tool_input": {"command": "ls"}}) is None
        d3, _, _, _ = st_repo("superpowers", tests="")
        assert hook(d3, {"tool_input": {"command": ""}}) is None and hook(d3, {"tool_input": {"command": "make test"}}) is None, "no config tests, no reminder"

        # a legitimate redo with every step logged is not refused
        st_pad(d, full, tip)
        for redo in ("tests", "requesting-code-review"):
            code, out = cap(["step", "fx", redo, "--note", "make test -> 12 passed on " + tip], d)
            assert code == 0, (redo, code, out)

        # card modal data: Steps text and the expected list; old scratchpads (no Steps) load with empty steps
        d, wt, first, tip = st_repo("superpowers")
        st_pad(d, full[:2] + [("writing-plans", "SKIPPED", "<script>alert(1)</script> | hot fix")], tip)
        story = card_story(d, "fx")
        assert "<script>alert(1)</script>" in story["sections"]["steps"] and "- 1 " + full[0] in story["sections"]["steps"], story["sections"]
        assert story["fields"]["framework"] == "superpowers" and story["fields"]["steps_expected"] == steps_expected("superpowers", "project"), story["fields"]
        d, wt, first, tip = st_repo("superpowers")
        story = card_story(d, "fx")
        assert story["sections"]["steps"] == "" and story["fields"]["steps_expected"] == steps_expected("superpowers", "project"), story
        # a speckit / bmad project: the card, gate, step and board JSON all use that framework's own steps
        for fw, own in (("bmad", "analyst"),):
            d, wt, first, tip = st_repo(fw)
            fwfull = steps_expected(fw, "project")
            assert own in fwfull and "brainstorming" not in fwfull, (fw, fwfull)
            st_pad(d, fwfull[:1], tip)
            story = card_story(d, "fx")
            assert story["fields"]["framework"] == fw and story["fields"]["steps_expected"] == fwfull, (fw, story["fields"])
            code, out = cap(["gate"], d)
            assert code == 0 and "next: %s" % fwfull[1] in out and "writing-plans" not in out, (fw, code, out)
            code, out = cap(["step", "fx", "brainstorming", "--note", "x"], d)
            assert code == 1 and "not a step of %s" % fw in out, (fw, code, out)
            pane = json.loads(cap(["json"], d)[1])["doing"]
            assert pane["next_step"] == fwfull[1], (fw, pane)
            st_pad(d, fwfull, tip)
            assert json.loads(cap(["json"], d)[1])["doing"]["next_step"] == "", fw
        d, wt, first, tip = st_repo("none", size="")
        assert card_story(d, "fx-card")["fields"]["framework"] == "none" and card_story(d, "fx-card")["fields"]["steps_expected"] == steps_expected("none", ""), card_story(d, "fx-card")["fields"]
        return d, r
