"""Selftest: board.py move and the in-flight guard."""

import os
import tempfile

from kanban.base import BoardError, INFLIGHT, SKELETON, git
from kanban.cli import run
from kanban.model import Board
from kanban.moves import COLUMN_ARGS, TRANSITIONS


def selftest_inflight():
    """The board model: Ready for review and QA sections, the in-flight accessor, old files without them."""
    old_text = "# Backlog\n\nBoard: RUNNING\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n"
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        def load(text):
            with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
                f.write(text)
            return Board(d)

        def with_card(text, sec, title):
            return text.replace("## %s\n" % sec, "## %s\n\n- **%s** (asked 2026-01-01) \u2014 user: \"x\". Size: small.\n" % (sec, title), 1)

        old = load(old_text)
        assert old.cards("QA") == [] and old.cards("Ready for review") == [], "old file: missing optional sections read as empty"
        try:
            old.cards("Nope")
            assert False, "an unknown section must raise"
        except BoardError:
            pass
        assert old.inflight() == (None, "") and old.inflight_all() == [] and old.doing is None
        new = load(SKELETON)
        assert list(new.sections)[:3] == ["Doing", "Ready for review", "QA"], list(new.sections)
        assert INFLIGHT == ("Doing", "Ready for review", "QA")
        for sec in INFLIGHT:
            b = load(with_card(SKELETON, sec, "T"))
            assert b.inflight()[1] == sec and b.doing.title == "T", sec
        two = load(with_card(with_card(SKELETON, "QA", "B"), "Doing", "A"))
        assert two.inflight()[1] == "Doing" and len(two.inflight_all()) == 2
    finally:
        import shutil
        shutil.rmtree(d, ignore_errors=True)


def selftest_move():
    """board.py move: the five transitions, refusals, old files, pause rules, the commit-failure restore, the archive guard."""
    import io, contextlib, shutil
    fields = ("  Phase: building. Branch: feat/a. Spec: `docs/s.md`. Plan: `docs/p.md`.\n"
              "  Notes: ~~struck~~ stays. Waits on nothing.\n")

    def card(title, slug):
        return ('- **%s** (asked 2026-01-01) — user: "x". Size: small. Scratchpad: `docs/superpowers/scratchpads/%s.md`.\n' % (title, slug)) + fields

    dirs = []

    def repo(text):
        d = os.path.realpath(tempfile.mkdtemp())
        dirs.append(d)
        git(d, "init", "-q", "-b", "main")
        git(d, "config", "user.email", "t@example.com")
        git(d, "config", "user.name", "t")
        git(d, "config", "commit.gpgsign", "false")
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(text)
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        return d

    def cap(args, r):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(list(args), r)
        return code, out.getvalue()

    def raw(d):
        with open(os.path.join(d, "backlog.md"), "rb") as f:
            return f.read()

    def where(d, title):
        b = Board(d)
        return [sec for sec in b.sections if sec in ("Doing", "Ready for review", "QA", "Backlog", "Blocked")
                and any(c.title == title for c in b.cards(sec))]

    def commits(d):
        return int(git(d, "rev-list", "--count", "HEAD").stdout.strip())

    def board_text(state, doing="", review=None, qa=None, backlog=""):
        parts = ["# P\n\nBoard: %s\n\n## Doing\n\n%s\n" % (state, doing)]
        if review is not None:
            parts.append("## Ready for review\n\n%s\n" % review)
        if qa is not None:
            parts.append("## QA\n\n%s\n" % qa)
        parts.append("## Backlog\n\n%s\n## Blocked\n\n## Shipped\n" % backlog)
        return "".join(parts)

    A, B = card("Alpha", "alpha"), card("Beta", "beta")
    try:
        assert COLUMN_ARGS == {"doing": "Doing", "review": "Ready for review", "qa": "QA"}
        assert TRANSITIONS == {("Doing", "Ready for review"), ("Ready for review", "QA"), ("Ready for review", "Doing"),
                               ("QA", "Doing"), ("Doing", "QA")}
        # the five legal transitions: one commit, backlog.md only, the card in the target alone, its lines intact
        for src, dst, arg in (("Doing", "Ready for review", "review"), ("Ready for review", "QA", "qa"),
                              ("Ready for review", "Doing", "doing"), ("QA", "Doing", "doing"), ("Doing", "QA", "qa")):
            text = board_text("running", A if src == "Doing" else "", A if src == "Ready for review" else "",
                              A if src == "QA" else "")
            d = repo(text)
            n = commits(d)
            code, out = cap(["move", "alpha", arg], d)
            assert code == 0, (src, dst, out)
            assert commits(d) == n + 1, "one commit"
            assert [l for l in git(d, "show", "--name-only", "--format=%s", "HEAD").stdout.split("\n") if l] == ['board: "Alpha" to ' + dst, "backlog.md"]
            assert where(d, "Alpha") == [dst], (src, dst, where(d, "Alpha"))
            assert fields in raw(d).decode(), "Phase/Branch/Spec/Plan and ~~strike~~ survive byte for byte"
            assert git(d, "status", "--porcelain").stdout.strip() == "", "tree clean after the commit"
        # the full column name is accepted too
        d = repo(board_text("running", A, "", ""))
        assert cap(["move", "alpha", "Ready for review"], d)[0] == 0 and where(d, "Alpha") == ["Ready for review"]
        # a moved card lands at the top of the target
        d = repo(board_text("running", A, B, ""))
        assert cap(["move", "alpha", "review"], d)[0] == 0
        assert [c.title for c in Board(d).cards("Ready for review")] == ["Alpha", "Beta"]
        # refused: same column, QA -> Ready for review, a Backlog slug, a Shipped slug, an unknown slug
        shipped = "- **Gamma** — v1.0.0 (2026-01-01): did it. Story: `docs/superpowers/cards/gamma.md`.\n"
        base = board_text("running", A, "", B, backlog=card("Delta", "delta")).replace("## Shipped\n", "## Shipped\n\n" + shipped)
        d = repo(base)
        before, n = raw(d), commits(d)
        for slug, arg in (("alpha", "doing"), ("beta", "review"), ("beta", "qa"), ("delta", "doing"), ("delta", "qa"),
                          ("gamma", "doing"), ("nope", "doing"), ("alpha", "bogus")):
            code, out = cap(["move", slug, arg], d)
            assert code == 1 and "ERROR" in out, (slug, arg, code, out)
            assert raw(d) == before, "file bytes unchanged: %s %s" % (slug, arg)
            assert commits(d) == n, "no commit: %s %s" % (slug, arg)
        # an old file: the first move adds ## Ready for review once, right after ## Doing; the second does not duplicate
        old = "# P\n\nBoard: running\n\n## Doing\n\n%s\n## Backlog\n\n## Blocked\n\n## Shipped\n" % A
        d = repo(old)
        assert cap(["move", "alpha", "review"], d)[0] == 0
        t = raw(d).decode()
        assert t.count("## Ready for review") == 1 and list(Board(d).sections)[:2] == ["Doing", "Ready for review"], t
        assert where(d, "Alpha") == ["Ready for review"]
        assert cap(["move", "alpha", "doing"], d)[0] == 0 and cap(["move", "alpha", "review"], d)[0] == 0
        assert raw(d).decode().count("## Ready for review") == 1, "no duplicate section"
        # an old file straight to QA: ## QA comes after the previous in-flight section (Doing here)
        d = repo(old)
        assert cap(["move", "alpha", "qa"], d)[0] == 0
        assert list(Board(d).sections)[:2] == ["Doing", "QA"] and where(d, "Alpha") == ["QA"], list(Board(d).sections)
        # a file with Ready for review but no QA: ## QA goes after Ready for review
        d = repo(board_text("running", "", A))
        assert cap(["move", "alpha", "qa"], d)[0] == 0
        assert list(Board(d).sections)[:3] == ["Doing", "Ready for review", "QA"], list(Board(d).sections)
        # pause rules: pausing lets the card go forward; paused refuses forward and allows back to Doing
        d = repo(board_text('pausing (2026-01-01) — after "Alpha"', A, "", ""))
        assert cap(["move", "alpha", "review"], d)[0] == 0 and where(d, "Alpha") == ["Ready for review"], "pausing: forward ok"
        d = repo(board_text("paused (2026-01-01)", A, "", ""))
        before, n = raw(d), commits(d)
        code, out = cap(["move", "alpha", "review"], d)
        assert code == 1 and "paused" in out, out
        assert raw(d) == before, "paused: file unchanged"
        assert commits(d) == n, "paused: no commit"
        d = repo(board_text("paused (2026-01-01)", "", A, ""))
        assert cap(["move", "alpha", "doing"], d)[0] == 0 and where(d, "Alpha") == ["Doing"], "paused: back to Doing ok"
        # a failing commit restores the original bytes
        d = repo(board_text("running", A, "", ""))
        hook = os.path.join(d, ".git", "hooks", "pre-commit")
        with open(hook, "w") as f:
            f.write("#!/bin/sh\nexit 1\n")
        os.chmod(hook, 0o755)
        before = raw(d)
        code, out = cap(["move", "alpha", "review"], d)
        assert code == 1 and "ERROR" in out, (code, out)
        assert raw(d) == before, "a failed commit leaves the original bytes"
        # archive: only from QA when no --from names a commit
        pad = "# Scratchpad: Alpha\n\n## Card\n\nx\n\n## Notes\n\nn\n"
        for sec, ok in (("Doing", False), ("Ready for review", False), ("QA", True)):
            d = repo(board_text("running", A if sec == "Doing" else "", A if sec == "Ready for review" else "", A if sec == "QA" else ""))
            os.makedirs(os.path.join(d, "docs/superpowers/scratchpads"))
            with open(os.path.join(d, "docs/superpowers/scratchpads/alpha.md"), "w", encoding="utf-8") as f:
                f.write(pad)
            code, out = cap(["archive", "alpha"], d)
            if ok:
                assert code == 0 and os.path.exists(os.path.join(d, "docs/superpowers/cards/alpha.md")), (sec, out)
            else:
                assert code == 1 and "move it first: board.py move alpha qa" in out, (sec, out)
                assert not os.path.exists(os.path.join(d, "docs/superpowers/cards/alpha.md")), sec
    finally:
        for d in dirs:
            shutil.rmtree(d, ignore_errors=True)
