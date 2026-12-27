"""Selftest: web moves, safe git writes, cleanup, retro and lessons."""

import contextlib
import io
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
import threading

from kanban.base import HEADINGS, BoardError, git, git_retry
from kanban.cards import move_card
from kanban.cli import run
from kanban.config import MIGRATE
from kanban.lessons import check_lesson_text, lesson_id, lessons_accept, lessons_data, lessons_reject
from kanban.model import Board
from kanban.steps import _reminded
from .support import patch


def check_14_web_moves_carry_a_whole_card_sub_c(read, shutil, write):
    # web moves carry a whole card: sub-cards after a blank line go with it (one fresh board per case)
    head = "# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n"
    tail = "\n## Blocked\n\n## Shipped\n\n"
    a_block = ("- **A** (asked 2026-01-01) — user: \"a\". Size: small. Phase: intake.\n"
               "  - note\n\n"
               "  - **Sub** (asked 2026-01-01) — user: \"s\". Size: small.\n")
    b_line = "- **B** (asked 2026-01-01) — user: \"b\". Size: small. Phase: intake.\n"
    lroot = os.path.realpath(tempfile.mkdtemp())
    try:
        lpath = os.path.join(lroot, "backlog.md")
        for args in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"],
                     ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
            subprocess.run(["git", "-C", lroot] + args, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        def fresh(backlog):
            with open(lpath, "w", encoding="utf-8") as f:
                f.write(head + backlog + tail)
            git(lroot, "add", "-A")
            assert git(lroot, "commit", "-q", "--allow-empty", "-m", "start").returncode == 0
            return Board(lroot)

        # 1. to Blocked: the whole block (note, blank, Sub) leaves Backlog together
        fresh(a_block + b_line)
        move_card(lroot, "A", "blocked", reason="x")
        b = Board(lroot)
        assert [c.title for c in b.cards("Backlog")] == ["B"], b.sections["Backlog"]
        assert "**Sub**" not in b.sections["Backlog"], b.sections["Backlog"]
        blocked = b.cards("Blocked")
        assert [c.title for c in blocked] == ["A"] and blocked[0].carried == 1, blocked
        assert "**Sub**" in b.sections["Blocked"], b.sections["Blocked"]

        # 2. reorder A within Backlog: to top, to bottom, before B
        fresh(b_line + a_block)
        move_card(lroot, "A", "backlog-top", frm="backlog")
        cards = Board(lroot).cards("Backlog")
        assert [c.title for c in cards] == ["A", "B"] and cards[0].carried == 1, cards
        assert cards[1].text == b_line.rstrip("\n") and cards[1].carried == 0, cards[1].text

        fresh(a_block + b_line)
        move_card(lroot, "A", "backlog", frm="backlog")
        cards = Board(lroot).cards("Backlog")
        assert [c.title for c in cards] == ["B", "A"] and cards[1].carried == 1, cards
        assert cards[0].text == b_line.rstrip("\n"), cards[0].text
        fresh(a_block + b_line)
        write(open(lpath, encoding="utf-8").read().replace("## Backlog\n", "## Backlog \n", 1), lpath)
        git(lroot, "commit", "-qam", "trailing space in the heading")
        try:
            move_card(lroot, "B", "backlog-top", frm="backlog")
            err = ""
        except Exception as e:
            err = repr(e)
        assert not err, "a '## Backlog ' heading with a trailing space: " + err

        fresh(b_line + a_block)
        move_card(lroot, "A", "backlog", frm="backlog", before="B")
        cards = Board(lroot).cards("Backlog")
        assert [c.title for c in cards] == ["A", "B"] and cards[0].carried == 1, cards
        assert cards[1].text == b_line.rstrip("\n"), cards[1].text

        # 4. a blank line before a NON-indented card does not pull that card into A
        fresh("- **A** (asked 2026-01-01) — user: \"a\". Size: small. Phase: intake.\n  - note\n\n" + b_line)
        move_card(lroot, "A", "blocked", reason="x")
        b = Board(lroot)
        assert [c.title for c in b.cards("Backlog")] == ["B"] and b.cards("Backlog")[0].text == b_line.rstrip("\n")
        assert "**B**" not in b.sections["Blocked"], b.sections["Blocked"]
        assert b.cards("Blocked")[0].carried == 0 and "  - note" in b.sections["Blocked"]
    finally:
        shutil.rmtree(lroot)

    # safe writes: pause and resume commit the Board line alone; Claude's uncommitted card stays uncommitted
    mini = ("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n"
            "- **Held** (asked 2026-01-01) — user: \"x\". Size: small. Phase: intake.\n\n"
            "## Blocked\n\n- **Gamma** (asked 2026-01-01). Waits.\n\n## Shipped\n\nShipped: 1.9.0 (old thing).\n")
    draft = "- **Draft** (asked 2026-01-01) — user: \"d\". Size: small. Phase: intake.\n"

    def safe_repo():
        repo = os.path.realpath(tempfile.mkdtemp())
        for args in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"],
                     ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
            subprocess.run(["git", "-C", repo] + args, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        write(mini, os.path.join(repo, "backlog.md"))
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "start")
        repos.append(repo)
        return repo

    def run_in(repo, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(list(args), repo)
        return code, out.getvalue()

    def add_draft(repo):
        path = os.path.join(repo, "backlog.md")
        write(read(path).replace("## Backlog\n\n", "## Backlog\n\n" + draft + "\n", 1), path)

    def head_backlog(repo):
        return git(repo, "show", "HEAD:backlog.md").stdout

    repos = []
    return add_draft, draft, head_backlog, mini, repos, run_in, safe_repo


def check_15_1_pause_now_with_claude_s_uncommit(add_draft, draft, head_backlog, mini, read, run_in, safe_repo, urllib, write):
        # 1. pause now with Claude's uncommitted Draft: HEAD gets the Board line only, Draft stays uncommitted
        repo = safe_repo()
        add_draft(repo)
        code, out = run_in(repo, "pause", "now")
        assert code == 0 and Board(repo).state == "paused", out
        assert "Board: paused" in head_backlog(repo) and "Draft" not in head_backlog(repo), head_backlog(repo)
        working = read(os.path.join(repo, "backlog.md"))
        assert "Draft" in working and "Board: paused" in working, working
        assert git(repo, "status", "--porcelain").stdout.strip() == "M backlog.md"
        diff = git(repo, "diff").stdout
        assert "+- **Draft**" in diff and not any(l.startswith(("+Board:", "-Board:")) for l in diff.splitlines()), diff

        # 4. move_card with a dirty backlog.md keeps its 409
        try:
            move_card(repo, "Held", "blocked", reason="later")
        except BoardError as e:
            assert e.code == 409, e.code
        else:
            raise AssertionError("move_card must refuse a dirty backlog.md")

        # 3. a git lock that goes away: the commit is retried and lands
        repo = safe_repo()
        lock = os.path.join(repo, ".git", "index.lock")
        write("", lock)
        unlock = threading.Timer(0.5, os.remove, (lock,))
        unlock.start()
        code, out = run_in(repo, "pause", "now")
        unlock.join()
        assert code == 0 and "WARNING" not in out and "Board: paused" in head_backlog(repo), out
        assert git(repo, "log", "-1", "--format=%s").stdout.strip() == "backlog.md: board paused"

        # 3b. a git lock that never goes away: the failure names the lock and the Board line stays in the working file
        repo = safe_repo()
        write("", os.path.join(repo, ".git", "index.lock"))
        code, out = run_in(repo, "pause", "now")
        assert "WARNING" in out and "index.lock" in out, out
        assert "Board: paused" in read(os.path.join(repo, "backlog.md")) and "Board: running" in head_backlog(repo)

        # race: a real commit lands between the HEAD read and update-ref: it must stay in HEAD's history
        repo = safe_repo()
        add_draft(repo)
        real_retry = git_retry
        raced = []

        def racing(root, *args, **kw):
            if args[:1] == ("update-ref",) and not raced:
                raced.append(True)
                write("claude\n", os.path.join(repo, "other.txt"))
                git(repo, "add", "other.txt")
                git(repo, "commit", "-qm", "CLAUDE COMMIT", "--", "other.txt")
            return real_retry(root, *args, **kw)

        patch("git_retry", racing)
        try:
            code, out = run_in(repo, "pause", "now")
        finally:
            patch("git_retry", real_retry)
        assert raced and "CLAUDE COMMIT" in git(repo, "log", "--format=%s").stdout, out

        # fresh board: HEAD's backlog.md has no Board line yet; pause adds it and really commits (tree changes)
        repo = safe_repo()
        write(mini.replace("Board: running\n\n", ""), os.path.join(repo, "backlog.md"))
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "no board line")
        add_draft(repo)
        tree_before = git(repo, "rev-parse", "HEAD^{tree}").stdout
        code, out = run_in(repo, "pause", "now")
        assert "Board: paused" in head_backlog(repo), head_backlog(repo)
        assert git(repo, "rev-parse", "HEAD^{tree}").stdout != tree_before, "an empty commit"

        # partial staging: a staged backlog.md (Draft in the index) keeps its index entry; a warning says so
        repo = safe_repo()
        add_draft(repo)
        git(repo, "add", "backlog.md")
        staged = git(repo, "ls-files", "-s", "backlog.md").stdout
        write(read(os.path.join(repo, "backlog.md")) + "tail\n", os.path.join(repo, "backlog.md"))
        code, out = run_in(repo, "pause", "now")
        assert git(repo, "ls-files", "-s", "backlog.md").stdout == staged, "the staged backlog.md was replaced"
        assert "WARNING" in out, out
        assert "Draft" in read(os.path.join(repo, "backlog.md")) and "Board: paused" in read(os.path.join(repo, "backlog.md"))

        # gpg: commit.gpgsign with a failing gpg.program: the dirty path makes no unsigned commit and warns
        repo = safe_repo()
        git(repo, "config", "commit.gpgsign", "true")
        git(repo, "config", "gpg.program", "/usr/bin/false")
        add_draft(repo)
        head_before = git(repo, "rev-parse", "HEAD").stdout
        code, out = run_in(repo, "pause", "now")
        assert git(repo, "rev-parse", "HEAD").stdout == head_before, "an unsigned commit was made"
        assert "WARNING" in out, out

        # rebase or merge in progress: no commit; the Board line stays in the working file with a warning
        for marker in ("rebase-merge", "MERGE_HEAD"):
            repo = safe_repo()
            add_draft(repo)
            if marker == "rebase-merge":
                os.mkdir(os.path.join(repo, ".git", "rebase-merge"))
            else:
                write("0" * 40 + "\n", os.path.join(repo, ".git", "MERGE_HEAD"))
            head_before = git(repo, "rev-parse", "HEAD").stdout
            code, out = run_in(repo, "pause", "now")
            assert git(repo, "rev-parse", "HEAD").stdout == head_before, "a commit during " + marker
            assert "Board: paused" in read(os.path.join(repo, "backlog.md")), out
            assert "WARNING" in out and ("rebase" in out or "merge" in out), out
        return repo


def check_16_cleanup_branch_a_merged_feature_br(here, write):
    # cleanup <branch>: a merged feature branch leaves no worktree, local branch or origin branch behind
    cl_dirs = []

    def cl_git(d, *args, check=True):
        return subprocess.run(["git", "-C", d] + list(args), check=check, universal_newlines=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def cl_repo(remote, default="main"):
        d = os.path.realpath(tempfile.mkdtemp())
        cl_dirs.append(d)
        cl_git(d, "init", "-q", "-b", default)
        for k, v in (("user.email", "t@example.com"), ("user.name", "t"), ("commit.gpgsign", "false")):
            cl_git(d, "config", k, v)
        write("# Todo\n", os.path.join(d, "backlog.md"))
        cl_git(d, "add", "-A")
        cl_git(d, "commit", "-qm", "start")
        if remote:
            origin = os.path.realpath(tempfile.mkdtemp())
            cl_dirs.append(origin)
            cl_git(origin, "init", "-q", "--bare")
            cl_git(d, "remote", "add", "origin", origin)
            cl_git(d, "push", "-q", "origin", default)
        return d

    def cl_branch(d, branch, slug, push=False):
        wt = os.path.join(d, ".claude", "worktrees", slug)
        cl_git(d, "worktree", "add", "-q", "-b", branch, wt, "main")
        write("feature\n", os.path.join(wt, slug + ".txt"))
        cl_git(wt, "add", "-A")
        cl_git(wt, "commit", "-qm", "feat")
        if push:
            cl_git(wt, "push", "-q", "-u", "origin", branch)
        return wt

    def cl_merge(d, branch):
        cl_git(d, "merge", "-q", "--ff-only", branch)

    def cl_run(d, *args):
        return subprocess.run([sys.executable, here, "cleanup"] + list(args), cwd=d, universal_newlines=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def cl_worktree_count(d):
        return cl_git(d, "worktree", "list", "--porcelain").stdout.count("worktree ")

    def cl_local(d, branch):
        return cl_git(d, "branch", "--list", branch).stdout.strip()
    return cl_branch, cl_dirs, cl_git, cl_local, cl_merge, cl_repo, cl_run, cl_worktree_count


def check_17_1_merged_local_branch_worktree_bra(cap, cl_branch, cl_git, cl_local, cl_merge, cl_repo, cl_run, cl_worktree_count, git_repo, here, read, shutil, write):
        # 1. merged local branch: worktree, branch and record are removed
        d = cl_repo(False)
        wt = cl_branch(d, "feat/x", "x")
        cl_merge(d, "feat/x")
        r = cl_run(d, "feat/x")
        assert r.returncode == 0 and r.stdout.startswith("Clean:"), (r.returncode, r.stdout, r.stderr)
        assert not os.path.exists(wt), "worktree dir left after cleanup"
        assert cl_worktree_count(d) == 1, cl_git(d, "worktree", "list").stdout
        assert cl_local(d, "feat/x") == "", "local branch left after cleanup"

        # 2. merged and pushed: the origin branch is deleted too
        d = cl_repo(True)
        cl_branch(d, "feat/x", "x", push=True)
        cl_merge(d, "feat/x")
        r = cl_run(d, "feat/x")
        assert r.returncode == 0 and r.stdout.startswith("Clean:"), (r.returncode, r.stdout, r.stderr)
        assert cl_git(d, "ls-remote", "origin", "feat/x").stdout.strip() == "", "origin branch left after cleanup"

        # 3. unmerged branch: refused, worktree and branch kept
        d = cl_repo(False)
        wt = cl_branch(d, "feat/x", "x")
        r = cl_run(d, "feat/x")
        assert r.returncode == 1, (r.returncode, r.stdout, r.stderr)
        assert os.path.isdir(wt), "unmerged worktree removed"
        assert cl_local(d, "feat/x") != "", "unmerged branch deleted"

        # 4. --check names a leftover, and passes after a real cleanup
        d = cl_repo(False)
        wt = cl_branch(d, "feat/x", "x")
        cl_merge(d, "feat/x")
        r = cl_run(d, "feat/x", "--check")
        assert r.returncode == 1 and "feat/x" in r.stdout + r.stderr, (r.returncode, r.stdout, r.stderr)
        assert cl_run(d, "feat/x").returncode == 0
        r = cl_run(d, "feat/x", "--check")
        assert r.returncode == 0, (r.returncode, r.stdout, r.stderr)

        # 5. stale worktree record (directory deleted by hand): pruned, cleanup still succeeds
        d = cl_repo(False)
        wt = cl_branch(d, "feat/x", "x")
        cl_merge(d, "feat/x")
        shutil.rmtree(wt)
        r = cl_run(d, "feat/x")
        assert r.returncode == 0 and r.stdout.startswith("Clean:"), (r.returncode, r.stdout, r.stderr)
        assert cl_worktree_count(d) == 1, cl_git(d, "worktree", "list").stdout

        # A. origin branch has a commit main lacks, local is merged: refused, origin branch kept
        d = cl_repo(True)
        wt = cl_branch(d, "feat/x", "x", push=True)
        write("extra\n", os.path.join(wt, "extra.txt"))
        cl_git(wt, "add", "-A")
        cl_git(wt, "commit", "-qm", "extra")
        cl_git(wt, "push", "-q", "origin", "feat/x")
        cl_git(wt, "reset", "-q", "--hard", "HEAD~1")
        cl_merge(d, "feat/x")
        r = cl_run(d, "feat/x")
        assert r.returncode == 1 and "not in main" in r.stdout + r.stderr, (r.returncode, r.stdout, r.stderr)
        assert cl_git(d, "ls-remote", "origin", "feat/x").stdout.strip() != "", "origin branch deleted"

        # B. local branch already gone, origin branch left: refused, origin branch untouched
        d = cl_repo(True)
        wt = cl_branch(d, "feat/x", "x", push=True)
        cl_git(d, "worktree", "remove", wt)
        cl_git(d, "branch", "-D", "feat/x")
        r = cl_run(d, "feat/x")
        assert r.returncode == 1, (r.returncode, r.stdout, r.stderr)
        assert cl_git(d, "ls-remote", "origin", "feat/x").stdout.strip() != "", "origin branch deleted"

        # C. tag named like the branch points at main: unmerged branch, worktree and commit kept
        d = cl_repo(False)
        wt = cl_branch(d, "feat/x", "x")
        cl_git(d, "tag", "feat/x", "main")
        r = cl_run(d, "feat/x")
        assert r.returncode == 1, (r.returncode, r.stdout, r.stderr)
        assert cl_local(d, "feat/x") != "", "unmerged branch deleted"
        assert os.path.isdir(wt), "unmerged worktree removed"

        # D. main, and the branch checked out in the main checkout: refused, nothing deleted
        d = cl_repo(True)
        r = cl_run(d, "main")
        assert r.returncode == 1, (r.returncode, r.stdout, r.stderr)
        assert cl_local(d, "main") != "" and cl_git(d, "ls-remote", "origin", "main").stdout.strip() != "", \
            "main deleted"
        cl_git(d, "checkout", "-q", "-b", "feat/x")
        r = cl_run(d, "feat/x")
        assert r.returncode == 1, (r.returncode, r.stdout, r.stderr)
        assert cl_local(d, "feat/x") != "", "checked-out branch deleted"

        # E. default branch is master, no main: a merged feature branch is still cleaned
        d = cl_repo(False, "master")
        wt = os.path.join(d, ".claude", "worktrees", "x")
        cl_git(d, "worktree", "add", "-q", "-b", "feat/x", wt, "master")
        write("feature\n", os.path.join(wt, "x.txt"))
        cl_git(wt, "add", "-A")
        cl_git(wt, "commit", "-qm", "feat")
        cl_merge(d, "feat/x")
        r = cl_run(d, "feat/x")
        assert r.returncode == 0 and r.stdout.startswith("Clean:"), (r.returncode, r.stdout, r.stderr)
        assert cl_local(d, "feat/x") == "", "local branch left after cleanup"

        # F/G. pushed, then rebased and fast-forwarded into main (main pushed): local and origin removed,
        # and the success message says so
        d = cl_repo(True)
        wt = cl_branch(d, "feat/x", "x", push=True)
        write("m\n", os.path.join(d, "m.txt"))
        cl_git(d, "add", "m.txt")
        cl_git(d, "commit", "-qm", "m")
        cl_git(wt, "rebase", "-q", "main")
        cl_merge(d, "feat/x")
        cl_git(d, "push", "-q", "origin", "main")
        r = cl_run(d, "feat/x")
        assert r.returncode == 0 and r.stdout.startswith("Clean:"), (r.returncode, r.stdout, r.stderr)
        assert cl_git(d, "ls-remote", "origin", "refs/heads/feat/x").stdout.strip() == "", "origin branch left"
        assert "no worktree or branch left for feat/x" in r.stdout, r.stdout

        # retro: block before Release, replaced on rerun, candidates checked, facts from the scratchpad
        rr = git_repo({"backlog.md": "# P\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n",
                       "docs/superpowers/scratchpads/rt.md": "# Scratchpad: Rt\n\n## Done\n\n- built it\n- review fix: handle empty list\n\n## Open findings\n\nF9 still open\n\n## Evidence\n\n- Tests: ok\n\n## Release\n\nnone yet\n\n## Ledger\n\nL\n"})
        rrp = os.path.join(rr, "docs/superpowers/scratchpads/rt.md")
        code, out = cap(["retro", "rt", "--line", "Review found two bugs.", "--candidate", "Run ship steps with set -e so a failed merge stops."], rr)
        t = read(rrp)
        assert code == 0 and out.startswith("## Retro\n"), (code, out)
        assert t.index("## Evidence") < t.index("## Retro") < t.index("## Release") < t.index("## Ledger"), t
        assert "- Slowed us: Review found two bugs." in t and "Lesson candidate: Run ship steps with set -e so a failed merge stops." in t, t
        assert "Fix waves: 1" in t and "F9 still open" in t, "facts from the scratchpad: " + t
        code, out = cap(["retro", "rt", "--line", "Nothing slowed us."], rr)
        t = read(rrp)
        assert code == 0 and t.count("## Retro") == 1 and "Review found" not in t and "Lesson candidate" not in t, t
        before = read(rrp)
        three = ["retro", "rt", "--line", "x"] + sum((["--candidate", "Lesson number %d is long enough." % i] for i in range(3)), [])
        assert cap(three, rr)[0] == 1 and read(rrp) == before, "3 candidates refused, file unchanged"
        for bad in ("too short", "x" * 161, "has a `tick` inside it", "two\nlines of text here",
                    "zero\u200bwidth in text", "tag\U000e0049 char in text", "sep\u2028arated line text", "vt\x0bchar in the text", "private\ue000use text"):
            try:
                check_lesson_text(bad)
                raise AssertionError("accepted: %r" % bad)
            except BoardError:
                pass
            assert cap(["retro", "rt", "--line", "x", "--candidate", bad], rr)[0] == 1 and read(rrp) == before, repr(bad)
        assert check_lesson_text("  Ten chars ok.  ") == "Ten chars ok."
        assert cap(["retro", "rt"], rr)[0] == 1 and cap(["retro", "../x", "--line", "x"], rr)[0] == 1
        assert lesson_id("Use set -e.") == lesson_id("use  SET -e") and lesson_id("Use set -e.") != lesson_id("Use set -u.")
        assert re.fullmatch(r"L[0-9a-f]{6}", lesson_id("Use set -e."))
        assert cap(["retro", "nope", "--line", "x"], rr)[0] == 1, "no scratchpad"
        # Blocked waits: entries into the Blocked column, not commit subjects that say "blocked"
        bt = "Fix Blocked moves"
        bw = git_repo({"docs/superpowers/scratchpads/bw.md": "# Scratchpad: %s\n\n## Done\n\n- x\n\n## Release\n\nnone\n" % bt})
        for n, col in enumerate(("Doing", "Doing", "Blocked", "Doing", "Blocked", "Blocked", "Doing")):
            write("# P\n\nBoard: running\n\n## Doing\n\n%s\n## Blocked\n\n%s\n## Shipped\n\n" % tuple(
                "- **%s** (asked 2026-12-05) — user: \"x\". Size: small. Step %d.\n" % (bt, n) if c == col else "" for c in ("Doing", "Blocked")),
                os.path.join(bw, "backlog.md"))
            git(bw, "add", "-A")
            git(bw, "commit", "-qm", "backlog.md: %s step %d" % (bt, n))
            if n == 1:
                code, out = cap(["retro", "bw", "--line", "x"], bw)
                assert code == 0 and "Blocked waits" not in out, "a Blocked title alone is no wait: " + out
        code, out = cap(["retro", "bw", "--line", "x"], bw)
        assert code == 0 and "- Blocked waits: 2\n" in out, out
        code, _ = cap(["archive", "rt"], rr)
        assert code == 0 and "## Retro\n\n- Slowed us: Nothing slowed us." in read(os.path.join(rr, "docs/superpowers/cards/rt.md"))
        # lessons: candidates counted across archived stories, accept and reject commit, caps and refusals
        def story(slug, *cands):
            return {"docs/superpowers/cards/%s.md" % slug: "# Scratchpad: %s\n\n## Retro\n\n- Slowed us: x\n%s\n## Release\n\nv1\n" % (
                slug, "".join("Lesson candidate: %s\n" % c for c in cands))}
        LA, LB = "Run ship steps with set -e so a failed merge stops.", "Never pkill the user's web server, kill the pid."
        ls_base = {"backlog.md": "# P\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"}
        ls_files = dict(ls_base)
        for sl, cs in (("s1", (LB, LA)), ("s2", (LA,)), ("s3", ())):
            ls_files.update(story(sl, *cs))
        ls_files["docs/superpowers/cards/old.md"] = "# Scratchpad: old\n\n## Done\n\n- x\n"
        lr = git_repo(ls_files)
        lf, lrej = os.path.join(lr, ".claude/kanban-lessons.md"), os.path.join(lr, ".claude/kanban-lessons-rejected.txt")
        data = lessons_data(lr)
        assert [c["id"] for c in data["candidates"]] == [lesson_id(LA), lesson_id(LB)], data
        assert data["candidates"][0]["count"] == 2 and data["candidates"][0]["cards"] == ["s1", "s2"] or data["candidates"][0]["cards"] == ["s2", "s1"], data
        assert data["candidates"][1]["count"] == 1 and data["accepted"] == [] and data["rejected"] == 0 and data["cap"] == 28 and data["used"] == 0, data
        code, out = cap(["lessons", "--json"], lr)
        assert code == 0 and set(json.loads(out)) == {"accepted", "candidates", "rejected", "used", "cap"}, out
        code, out = cap(["lessons"], lr)
        assert code == 0 and lesson_id(LA) in out and "2 cards" in out and "s1" in out, out
        # accept
        aid = lesson_id(LA)
        code, out = cap(["lessons", "accept", aid], lr)
        assert code == 0, out
        assert read(lf).startswith("# Kanban lessons\n<!-- Accepted by the user.") and re.search(r"^- %s \[%s\] \(s[12], s[12]\)$" % (re.escape(LA), aid), read(lf), re.M), read(lf)
        assert git(lr, "log", "-1", "--format=%s").stdout.strip() == "lessons: accept " + aid and git(lr, "status", "--porcelain").stdout == "", git(lr, "status", "--porcelain").stdout
        data = lessons_data(lr)
        assert [c["id"] for c in data["candidates"]] == [lesson_id(LB)] and data["accepted"][0]["id"] == aid and data["accepted"][0]["text"] == LA and data["used"] == 1, data
        # twice and unknown id: exit 1, nothing changed
        head = git(lr, "rev-parse", "HEAD").stdout
        before = read(lf)
        for argv in (["lessons", "accept", aid], ["lessons", "accept", "Lffffff"], ["lessons", "accept", "../x"], ["lessons", "reject", aid], ["lessons", "bogus"]):
            assert cap(argv, lr)[0] == 1, argv
        assert read(lf) == before and git(lr, "rev-parse", "HEAD").stdout == head and not os.path.exists(lrej)
        # reject
        bid = lesson_id(LB)
        assert cap(["lessons", "reject", bid], lr)[0] == 0
        assert read(lrej) == "%s %s\n" % (bid, LB) and git(lr, "log", "-1", "--format=%s").stdout.strip() == "lessons: reject " + bid and git(lr, "status", "--porcelain").stdout == ""
        data = lessons_data(lr)
        assert data["candidates"] == [] and data["rejected"] == 1, data
        assert cap(["lessons", "reject", bid], lr)[0] == 1 and cap(["lessons", "accept", bid], lr)[0] == 1, "decided once"
        assert "No candidates" in cap(["lessons"], lr)[1]
        # an ignored lessons file is refused with the rule named
        ir = git_repo(dict(ls_base, **story("s1", LA), **{".gitignore": ".claude/\n"}))
        code, out = cap(["lessons", "accept", lesson_id(LA)], ir)
        assert code == 1 and ".gitignore" in out and ".claude/" in out and not os.path.exists(os.path.join(ir, ".claude/kanban-lessons.md")), out
        # a dirty lessons file is refused (409) and its edit kept; so is a rebase in progress
        dr = git_repo(dict(ls_files, **{".claude/kanban-lessons.md": "# Kanban lessons\n<!-- c -->\n"}))
        write("# Kanban lessons\n<!-- c -->\n- hand edit that is long. [L111111] (s1)\n", os.path.join(dr, ".claude/kanban-lessons.md"))
        try:
            lessons_accept(dr, aid)
            raise AssertionError("dirty accepted")
        except BoardError as e:
            assert e.code == 409, e.code
        assert "hand edit" in read(os.path.join(dr, ".claude/kanban-lessons.md")) and "lessons" not in git(dr, "log", "-1", "--format=%s").stdout
        git(dr, "checkout", "-q", "--", ".claude/kanban-lessons.md")
        os.makedirs(os.path.join(dr, ".git", "rebase-merge"))
        try:
            lessons_reject(dr, aid)
            raise AssertionError("mid-rebase rejected")
        except BoardError as e:
            assert e.code == 409 and not os.path.exists(os.path.join(dr, ".claude/kanban-lessons-rejected.txt")), e.code

        # docs: card.md and the four flows exist and name the key commands (one check, not phrase by phrase)
        kdir = os.path.dirname(here)
        for doc in ("card.md", "flows/superpowers.md", "flows/speckit.md", "flows/bmad.md", "flows/plain.md"):
            doc_text = read(os.path.join(kdir, doc))
            assert "board.py move" in doc_text and "board.py retro" in doc_text and "board.py archive" in doc_text, doc
        # role rules: the Lead in SKILL.md and six role skills, each one one-sentence Character line, 1 to 20 one-sentence numbered rules
        def n_sent(t):
            return len(re.findall(r"[.!?](?:\s|$)", re.sub(r"`[^`]*`", "", t)))
        root_dir = os.path.dirname(os.path.dirname(kdir))
        rr = re.search(r"^## Role rules\n(.*?)(?=^## |\Z)", read(os.path.join(kdir, "SKILL.md")), re.M | re.S)
        assert rr, "SKILL.md has no ## Role rules"
        roles = [(r.split("\n")[0].strip(), r.split("\n", 1)[1]) for r in re.split(r"^### ", rr.group(1), flags=re.M)[1:]]
        assert [n for n, _ in roles] == ["Lead"], [n for n, _ in roles]
        role_skills = ("card-lead", "implementer", "reviewer", "researcher", "optimizer")
        for name in role_skills:
            text = read(os.path.join(root_dir, "skills", name, "SKILL.md"))
            front = text.split("---\n")[1]
            assert re.search(r"^name: %s$" % name, front, re.M) and "user-invocable: false" in front, (name, front)
            assert "## Rules\n" in text, name
            roles.append((name, text.split("---\n", 2)[2].split("## Loop\n")[0].split("## Rules\n")[0] + text.split("## Rules\n")[1]))
        for name, body in roles:
            chars = re.findall(r"^Character: (.+)$", body, re.M)
            rules = re.findall(r"^(\d+)\. (.+)$", body, re.M)
            assert len(chars) == 1 and n_sent(chars[0]) == 1, (name, chars)
            assert re.search(r"lazy principal engineer who understands .*\bbefore\b", chars[0]), (name, chars)  # understand first, then decide
            told = [ln for ln in body[:body.index("\n1. ")].split("\n") if ln.strip() and not re.match(r"#|Character: |Security: |Example: ", ln)]
            assert told == [], (name, "a role is its Character line and its rules; a paragraph beside them says it all again", told)
            after = body[body.index(rules[0][0] + ". " + rules[0][1]):] if rules else ""
            stray = [ln for ln in after.split("\n") if ln.strip() and not re.match(r"^\d+\. ", ln)]
            assert not stray, (name, stray)  # a wrapped line would hide extra sentences from the count
            assert 1 <= len(rules) <= 20 and [int(a) for a, _ in rules] == list(range(1, len(rules) + 1)), (name, len(rules))
            assert all(n_sent(t) == 1 for _, t in rules), (name, [t for _, t in rules if n_sent(t) != 1])
        # the card agent: no nested subagents (engine-enforced), compacts by size, preloads the card-lead loop
        card_md = read(os.path.join(root_dir, "agents", "card.md")).split("---\n")[1]
        base = "tools: Bash, Read, Edit, Write, Grep, Glob, WebFetch, WebSearch"  # no Skill: with it, every installed skill is listed in the agent's context
        ui_md = read(os.path.join(root_dir, "agents", "card-ui.md")).split("---\n")[1]
        assert "\n" + base + "\n" in card_md and "\n" + base + ", ToolSearch, mcp__" in ui_md and "Skill" not in ui_md, (card_md, ui_md)
        same = [[ln for ln in m.split("\n") if not re.match("name|description|tools", ln)] for m in (card_md, ui_md)]
        assert same[0] == same[1] and ui_md.startswith("name: card-ui\n"), "the browser is the only difference"
        starts, stops = (json.loads(read(os.path.join(root_dir, "hooks", "hooks.json")))["hooks"][k][0]["matcher"] for k in ("SubagentStart", "SubagentStop"))
        assert all(re.search(m, "openkanban:" + a) for m in (starts, stops) for a in ("card", "card-ui")), (starts, stops)
        rev_md = read(os.path.join(root_dir, "agents", "reviewer.md")).split("---\n")[1]
        assert re.search(r"^tools: Read, Grep, Glob$", rev_md, re.M) and "openkanban:reviewer" in rev_md, "the reviewer cannot edit or run anything: " + rev_md
        assert "Good, each item" in read(os.path.join(kdir, "card.md")) and "\nExample: " in read(os.path.join(root_dir, "skills", "reviewer", "SKILL.md")), "an example of an Accept line and of a finding"
        assert "\neffort: medium\n" in card_md and "\neffort: high\n" in rev_md, "effort goes by role, not by the session's setting"
        gone = [f for f in glob.glob(os.path.join(root_dir, "**", "*.md"), recursive=True) + glob.glob(os.path.join(kdir, "kanban", "*.py"))
                if "docs/superpowers" not in f and "worktrees" not in f and os.path.basename(f) not in ("CHANGELOG.md", "backlog.md") and "openkanban:final-reviewer" in read(f)]
        assert gone == [] and not os.path.exists(os.path.join(root_dir, "skills", "final-reviewer")), ("one review, by one role", gone)
        window = re.search(r"^autoCompactWindow: (\d+)$", card_md, re.M)  # at 100000 card agents, which start near 39k, compacted at 66k and thrashed
        assert window and int(window.group(1)) >= 200000, card_md
        assert re.search(r"^skills:\n  - openkanban:card-lead$", card_md, re.M) and re.search(r"^model: \w+$", card_md, re.M), card_md
        assert "PreCompact" in read(os.path.join(root_dir, "hooks", "hooks.json")) and "recall --compact-instructions" in read(os.path.join(root_dir, "hooks", "hooks.json"))
        # outline: SKILL.md stays short; reference.md holds the Lead's detail with the card-agent dispatch, card.md the card agent's steps with the scratchpad template
        n_words = len(read(os.path.join(kdir, "SKILL.md")).split())
        assert n_words <= 2000, f"SKILL.md has {n_words} words, want at most 2000"
        ref_path = os.path.join(kdir, "reference.md")
        assert os.path.exists(ref_path), "skills/kanban/reference.md missing"
        ref_text = read(ref_path)
        card_text = read(os.path.join(kdir, "card.md"))
        lead_md = read(os.path.join(root_dir, "skills", "card-lead", "SKILL.md"))
        assert "skills/kanban/card.md" in lead_md and "reference.md" not in lead_md + card_text and "kanban/SKILL.md" not in lead_md + card_text, "a card agent is sent only to card.md and its flow"
        assert all(f"## {h}" in card_text for h in HEADINGS) and "card:<slug>: lead" in ref_text and "subagent_type: openkanban:card" in ref_text, [h for h in HEADINGS if f"## {h}" not in card_text]
        # every `ref § X` pointer must start with a reference.md heading
        def dangling_refs(text, heads):
            return [m for m in re.findall(r"(?:ref|reference\.md) § (.+)", text) if not any(m.startswith(h) for h in heads)]
        ref_heads = re.findall(r"^#+ (.+)$", ref_text, re.M)
        ptr_text = "\n".join(read(f) for f in [os.path.join(kdir, "SKILL.md"), os.path.join(kdir, "setup.md"), os.path.join(kdir, "update.md")] + sorted(glob.glob(os.path.join(kdir, "flows", "*.md"))))
        assert dangling_refs(ptr_text, ref_heads) == [], dangling_refs(ptr_text, ref_heads)
        assert dangling_refs("ref § No such heading", ref_heads), "dangling pointer not flagged"
        # one security rule: the purpose opens SKILL.md, one **Security rule.**, and no other "never" prohibition in SKILL.md or reference.md
        skill_text = "\n".join(ln for ln in read(os.path.join(kdir, "SKILL.md")).split("\n") if not ln.startswith("The Lead is "))  # the user's verbatim description
        assert "factory" in skill_text.split("# /kanban\n", 1)[1].strip().split("\n\n")[0], "SKILL.md does not open with the factory purpose"
        assert skill_text.count("**Security rule.**") == 1, skill_text.count("**Security rule.**")
        assert not re.search(r"\bnever\b", skill_text + ref_text + card_text, re.I), re.findall(r".{0,40}\bnever\b.{0,40}", skill_text + ref_text + card_text, re.I)
        for js_ in sorted(glob.glob(os.path.join(kdir, "web", "*.js"))):  # card titles reach the page as text only
            assert "innerHTML" not in read(js_), js_
        top_m = re.search(r"^## \[(\d+\.\d+\.\d+)\] - \d{4}-\d{2}-\d{2}$", read(os.path.join(root_dir, "CHANGELOG.md")), re.M)
        plugin_v = json.loads(read(os.path.join(root_dir, ".claude-plugin", "plugin.json")))["version"]
        assert top_m and tuple(map(int, top_m.group(1).split("."))) >= tuple(map(int, plugin_v.split("."))), (top_m and top_m.group(1), plugin_v)
        # the plugin is openkanban: manifests, agent and skill names; one migration command set in README, update.md and the code
        mkt = json.loads(read(os.path.join(root_dir, ".claude-plugin", "marketplace.json")))
        plugin_name = json.loads(read(os.path.join(root_dir, ".claude-plugin", "plugin.json")))["name"]
        assert (mkt["name"], [p["name"] for p in mkt["plugins"]], plugin_name) == ("openkanban", ["openkanban"], "openkanban"), (mkt, plugin_name)
        tracked = git(root_dir, "ls-files").stdout.split()
        shipped = [f for f in tracked if f not in ("CHANGELOG.md", "backlog.md") and not f.startswith("docs/superpowers/") and not f.endswith((".png", ".ico"))]
        role_re = r"(?<![\w-])kanban:(?:card|card-lead|implementer|reviewer|final-reviewer|researcher|optimizer)\b|(?<![\w-])kanban:[<]"  # the last one: the same old name with a placeholder for the role
        assert [f for f in shipped if re.search(role_re, read(os.path.join(root_dir, f)))] == [], "old kanban role names"
        stale = [f for f in shipped if "kanban-plugins" in read(os.path.join(root_dir, f)) and not f.startswith("skills/kanban/tests/")
                 and f not in ("README.md", "skills/kanban/update.md", "skills/kanban/kanban/config.py")]
        assert stale == [], stale  # the old name only where the migration commands are
        readme = read(os.path.join(root_dir, "README.md"))
        for doc in (readme, read(os.path.join(kdir, "update.md"))):
            assert all(c in doc for c in MIGRATE), [c for c in MIGRATE if c not in doc]
        assert "/plugin install openkanban@openkanban" in readme and "## Upgrading from kanban@kanban-plugins" in readme and len(readme.split()) < 2173, len(readme.split())
        # a Doing card without a Scratchpad link is not reminded on every brief
        assert _reminded(os.path.dirname(here), type("C", (), {"scratchpad": ""})()) is None

        # H. uncommitted changes in the worktree: refused, nothing removed
        d = cl_repo(False)
        wt = cl_branch(d, "feat/x", "x")
        cl_merge(d, "feat/x")
        write("dirty\n", os.path.join(wt, "u.txt"))
        r = cl_run(d, "feat/x")
        assert r.returncode == 1, (r.returncode, r.stdout, r.stderr)
        assert os.path.isdir(wt) and cl_local(d, "feat/x") != "", "dirty worktree or branch removed"
        return d
