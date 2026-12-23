"""Selftest: board.py move and the in-flight guard."""

import os
import tempfile

from kanban.base import git
from kanban.cli import run
from kanban.model import Board
from kanban.moves import COLUMN_ARGS, TRANSITIONS
from kanban.state import read_state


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
            C = A.replace("Size: small.", "Size: small. Phase: fix.") if dst == "QA" else A
            text = board_text("running", C if src == "Doing" else "", C if src == "Ready for review" else "", C if src == "QA" else "")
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
        F = A.replace("Size: small.", "Size: small. Phase: fix.")
        d = repo(old.replace(A, F))
        assert cap(["move", "alpha", "qa"], d)[0] == 0
        assert list(Board(d).sections)[:2] == ["Doing", "QA"] and where(d, "Alpha") == ["QA"], list(Board(d).sections)
        # a file with Ready for review but no QA: ## QA goes after Ready for review
        d = repo(board_text("running", "", F))
        assert cap(["move", "alpha", "qa"], d)[0] == 0
        assert list(Board(d).sections)[:3] == ["Doing", "Ready for review", "QA"], list(Board(d).sections)
        # Phase follows the column, and nothing reaches QA unreviewed
        d = repo(board_text("running", A.replace("Size: small.", "Size: small. Phase: build."), "", ""))
        phase = lambda: Board(d).inflight_all()[0][0].field("Phase")
        assert phase() == "build"
        code, out = cap(["move", "alpha", "qa"], d)
        assert code == 1 and "not been reviewed" in out and where(d, "Alpha") == ["Doing"], (code, out)
        assert cap(["move", "alpha", "review"], d)[0] == 0 and phase() == "review"
        assert cap(["move", "alpha", "qa"], d)[0] == 1 and cap(["move", "alpha", "doing"], d)[0] == 0 and phase() == "build"
        d = repo(board_text("running", "", A, ""))  # an older card, no Phase on its first line, already in Ready for review
        code, out = cap(["move", "alpha", "qa"], d)
        assert code == 1 and "move alpha doing, then board.py move alpha review" in out, out
        assert cap(["move", "alpha", "doing"], d)[0] == 0 and cap(["move", "alpha", "review"], d)[0] == 0 and phase() == "review", raw(d)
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
        # the state file carries the phase, in the move's own commit, and goes back with it when the commit fails
        os.makedirs(os.path.join(d, "docs/superpowers/scratchpads"))
        state = os.path.join(d, "docs/superpowers/scratchpads/alpha.json")
        with open(state[:-4] + "md", "w") as f:
            f.write("# Scratchpad: Alpha\n")
        assert cap(["move", "alpha", "review"], d)[0] == 1 and not os.path.exists(state), "no state file from a failed move"
        os.remove(hook)
        git(d, "add", "-A")
        git(d, "commit", "-qm", "pad")
        assert cap(["move", "alpha", "review"], d)[0] == 0 and read_state(d, "alpha") == {"phase": "review"}
        with open(state[:-4] + "md", "a") as f:
            f.write("\n## Step\n\nnotes since the last commit\n")
        assert cap(["move", "alpha", "doing"], d)[0] == 0 and not git(d, "status", "--porcelain").stdout.strip(), "the notes go in the move's commit"
        assert cap(["move", "alpha", "review"], d)[0] == 0
        assert not git(d, "status", "--porcelain").stdout.strip() and "alpha.json" in git(d, "show", "--name-only", "--format=", "HEAD").stdout
        with open(hook, "w") as f:
            f.write("#!/bin/sh\nexit 1\n")
        os.chmod(hook, 0o755)
        assert cap(["move", "alpha", "doing"], d)[0] == 1 and read_state(d, "alpha") == {"phase": "review"} and not git(d, "status", "--porcelain").stdout.strip()
        # a project may ignore *.json or its scratchpads: the card still moves
        os.remove(hook)
        with open(os.path.join(d, ".gitignore"), "w") as f:
            f.write("*.json\ndocs/\n")
        git(d, "rm", "-rq", "--cached", "docs")
        git(d, "add", ".gitignore")
        git(d, "commit", "-qm", "ignore")
        assert cap(["move", "alpha", "doing"], d)[0] == 0 and where(d, "Alpha") == ["Doing"] and read_state(d, "alpha")["phase"] == "build"
        # a card with no Branch: field gets the scratchpad's ## Branch, only when that branch exists in git
        for pad_branch, make, wrote in (("feat/a", True, True), ("none", False, False), ("feat/gone", False, False)):
            d = repo(board_text("running", A, "", ""))
            os.makedirs(os.path.join(d, "docs/superpowers/scratchpads"))
            with open(os.path.join(d, "docs/superpowers/scratchpads/alpha.md"), "w") as f:
                f.write("# Scratchpad: Alpha\n\n## Branch\n\n%s\n\n## Step\n\n5 Build\n" % pad_branch)
            if make:
                git(d, "branch", pad_branch)
            assert cap(["move", "alpha", "review"], d)[0] == 0
            first = Board(d).cards("Ready for review")[0].text.split("\n")[0]
            assert (first.endswith(" Branch: `%s`." % pad_branch)) == wrote, (pad_branch, first)
            assert Board(d).cards("Ready for review")[0].field("Branch") == (pad_branch if wrote else ""), first
            assert not git(d, "status", "--porcelain", "backlog.md").stdout.strip()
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
        # move <title> top: a Backlog card to the top in one commit (the CLI yes to "start it now?"); unknown titles refuse
        d = repo(board_text("paused (2026-01-01)", "", backlog=card("Alpha", "alpha") + card("Beta", "beta")))
        n = commits(d)
        assert cap(["move", "Beta", "top"], d)[0] == 0 and [c.title for c in Board(d).cards("Backlog")] == ["Beta", "Alpha"]
        assert commits(d) == n + 1, "one commit"
        before = raw(d)
        code, out = cap(["move", "Nope", "top"], d)
        assert code == 1 and "ERROR" in out and raw(d) == before, out
    finally:
        for d in dirs:
            shutil.rmtree(d, ignore_errors=True)
