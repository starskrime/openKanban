"""Selftest: web moves, safe git writes, cleanup, retro and lessons."""

import contextlib
import glob
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading

from kanban.base import BoardError, git, git_retry
from kanban.cards import move_card
from kanban.cli import run
from kanban.lessons import check_lesson_text, lesson_id, lessons_accept, lessons_data, lessons_reject
from kanban.model import Board
from kanban.steps import _reminded
from kanban.story import card_story
from kanban.web import make_server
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

        # 3. B before A: B lands above A's first line, and A keeps Sub after its blank line
        fresh(a_block + b_line)
        move_card(lroot, "B", "backlog", frm="backlog", before="A")
        cards = Board(lroot).cards("Backlog")
        assert [c.title for c in cards] == ["B", "A"] and cards[1].carried == 1, cards
        assert cards[1].text.endswith("  - **Sub** (asked 2026-01-01) — user: \"s\". Size: small."), cards[1].text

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

        # 2. resume from paused with Claude's uncommitted Draft: same rule
        repo = safe_repo()
        assert run_in(repo, "pause", "now")[0] == 0
        add_draft(repo)
        code, out = run_in(repo, "resume")
        assert code == 0 and Board(repo).state == "running", out
        assert "Board: running" in head_backlog(repo) and "Draft" not in head_backlog(repo), head_backlog(repo)
        working = read(os.path.join(repo, "backlog.md"))
        assert "Draft" in working and "Board: running" in working, working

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

        # web: POST /api/pause with an uncommitted Draft commits the Board line alone
        repo = safe_repo()
        add_draft(repo)
        srv, tok = make_server(repo, False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            req = urllib.request.Request("http://127.0.0.1:%d/api/pause" % srv.server_address[1],
                                         data=json.dumps({"now": True}).encode(), headers={"X-Token": tok})
            with urllib.request.urlopen(req) as r:
                reply = json.loads(r.read())
        finally:
            srv.shutdown()
            srv.server_close()
        assert reply["ok"] is True and reply["state"] == "paused", reply
        assert "Board: paused" in head_backlog(repo) and "Draft" not in head_backlog(repo), head_backlog(repo)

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

        # CRLF: the commit changes exactly one line of backlog.md
        repo = safe_repo()
        crlf_path = os.path.join(repo, "backlog.md")
        open(crlf_path, "w", newline="").write(mini.replace("\n", "\r\n"))
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "crlf")
        text = open(crlf_path, newline="").read()
        open(crlf_path, "w", newline="").write(text.replace("## Backlog\r\n\r\n", "## Backlog\r\n\r\n" + draft.replace("\n", "\r\n") + "\r\n", 1))
        code, out = run_in(repo, "pause", "now")
        assert git(repo, "diff", "--numstat", "HEAD~1", "HEAD", "--", "backlog.md").stdout.strip() == "1\t1\tbacklog.md", \
            git(repo, "show", "--stat", "HEAD").stdout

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
        code, _ = cap(["archive", "rt"], rr)
        assert code == 0 and "## Retro\n\n- Slowed us: Nothing slowed us." in read(os.path.join(rr, "docs/superpowers/cards/rt.md"))
        # card_story: the Retro block, and "" for a story archived before retros
        old_back = "# P\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n- **Rt** \u2014 v0.1.0 (2026-01-01): did it. Story: `docs/superpowers/cards/rt.md`.\n- **Old** \u2014 v0.1.0 (2026-01-01): did it. Story: `docs/superpowers/cards/old.md`.\n"
        write(old_back, os.path.join(rr, "backlog.md"))
        write("# Scratchpad: Old\n\n## Done\n\n- x\n", os.path.join(rr, "docs/superpowers/cards/old.md"))
        assert "Nothing slowed us." in card_story(rr, "rt")["sections"]["retro"]
        assert card_story(rr, "old")["sections"]["retro"] == ""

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
        # edited text: id of the candidate kept; too long refused
        er = git_repo(dict(ls_files))
        edited = "Use set -e in every multi-step ship command."
        assert cap(["lessons", "accept", aid, "--text", "x" * 161], er)[0] == 1 and not os.path.exists(os.path.join(er, ".claude/kanban-lessons.md"))
        assert cap(["lessons", "accept", aid, "--text", edited], er)[0] == 0
        assert "- %s [%s] (" % (edited, aid) in read(os.path.join(er, ".claude/kanban-lessons.md"))
        # at the cap: 28 lessons present, refused, file unchanged
        full = "# Kanban lessons\n<!-- Accepted by the user. board.py lessons writes this file; the agent never does. Max 30 lines. -->\n" + "".join(
            "- Lesson number %02d is here. [L0000%02x] (s1)\n" % (i, i) for i in range(28))
        cr = git_repo(dict(ls_files, **{".claude/kanban-lessons.md": full}))
        code, out = cap(["lessons", "accept", aid], cr)
        assert code == 1 and "full (28 of 28)" in out and read(os.path.join(cr, ".claude/kanban-lessons.md")) == full, out
        assert lessons_data(cr)["used"] == 28 and lessons_data(cr)["cap"] == 28
        # hidden characters in archived candidates are dropped; non-slug story names skipped; a header line is not a lesson
        hr = git_repo(dict(ls_base, **story("hid", "Zero\u200bwidth is hidden in here.", "A visible lesson stays here."),
                           **{"docs/superpowers/cards/bad name.md": story("x", "Skipped by file name okay.")["docs/superpowers/cards/x.md"]}))
        assert [c["text"] for c in lessons_data(hr)["candidates"]] == ["A visible lesson stays here."], lessons_data(hr)["candidates"]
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

        # briefs, Never rule, changelog (the plugin's own files)
        kdir = os.path.dirname(here)
        skill_md = read(os.path.join(kdir, "SKILL.md"))
        flow_files = sorted(glob.glob(os.path.join(kdir, "flows", "*.md")))
        assert len(flow_files) == 4 and "kanban-lessons.md" in skill_md, flow_files
        for ff in flow_files:
            ft = read(ff)
            assert "kanban-lessons.md" in ft and ft.index("board.py retro") < ft.index("board.py archive"), ff
        assert "Live checklist" in skill_md and "- [x] <item>" in skill_md and "right after every subagent report" in skill_md and "plan's tasks" in skill_md, "SKILL.md teaches the live Done checklist"
        for ff in flow_files:
            assert "Live checklist" in read(ff), ff
        board_js = read(os.path.join(kdir, "web", "board.js"))
        assert '" of " + d.done_total + " done"' in board_js and "d.done_checked" in board_js and "doneSection(facts, s.done)" in board_js and "cb.disabled = true" in board_js
        assert "innerHTML" not in board_js and "inflightCol(h.col)" in board_js and "str === lastCard || paneBusy()" in board_js and "if (paneBusy()) return;" in board_js and "paneBody.contains(a)" in board_js and "sel.isCollapsed" in board_js, "the open card window refreshes on the poll"
        css_ = read(os.path.join(kdir, "web", "app.css"))
        for tok_ in ['"tablist"', '"tab"', '"tabpanel"', '"aria-selected"', '"aria-controls"', "b.tabIndex = on ? 0 : -1", '"ArrowRight"', '"ArrowLeft"', '"Home"', '"End"', "curTab = \"\"", '["overview", "Overview", story]', '["tasks", "Tasks", facts]', '["decisions", "Decisions", dec]', '["evidence", "Evidence and Release", evi]', '["timeline", "Timeline", tim]', "tabsEl.hidden = live.length < 2", "followUp(d)", "oldFu || followUp(d)", "p.tabIndex = 0", "scrollIntoView", "!a.closest(\".followup\")"]:
            assert tok_ in board_js, "card window tabs: " + tok_
        assert ".dm__tabs { display: flex" in css_ and "overflow-x: auto" in css_ and ".dm__tab:focus-visible" in css_ and "[hidden] { display: none; }" in css_, "tabs scroll sideways and show focus"
        assert board_js.count("curTab = \"\"") == 2 and "innerHTML" not in board_js and "style=" not in board_js, "tab choice resets only when another card opens"
        for nm_, tx_ in [("SKILL.md", skill_md)] + [(os.path.basename(f_), read(f_)) for f_ in flow_files]:
            assert "board.py move" in tx_ and "one card in Doing, ever" not in tx_ and "still in Doing" not in tx_ and "still in QA" in tx_, nm_
        for nm_, tx_ in [("SKILL.md", skill_md)] + [(os.path.basename(f_), read(f_)) for f_ in flow_files]:
            low_ = tx_.lower()
            assert "in one message" not in tx_ and "batches of 2-3" not in tx_ and "never runs the test command" not in tx_ and "tests` role only" not in tx_, (nm_, "lean flow: no parallel dispatch, batches or tests-role rule")
            assert "Each task gets **one** review" not in tx_ and "one scoped check" not in tx_ and "in one fix wave" not in tx_ and "review per task" not in tx_, (nm_, "old 5-agent wording")
            assert "rebase" in low_ and "board.py move <slug> qa" in tx_ and "strictly from `board.py config`" in tx_, (nm_, "rebase, QA move, models from config")
            assert "Optional: with `steps: true` in kanban.json, log each framework step with `board.py step` (see `board.py brief`)." in tx_ and "Invoke first:" not in tx_, (nm_, "steps are one optional line")
        step7 = skill_md[skill_md.index("7. **Review**"):skill_md.index("8. **Ship**")]
        assert step7.count("board.py move <slug> qa") == 1, "step 7 names move qa once"
        assert "fewest agents the risk allows" in skill_md and "`## Plan`" in skill_md and "only when a risk trigger applies" in skill_md and "or the lead itself" in skill_md and "adds no review agent" in skill_md and all("risk trigger" in read(f_) and "SKILL.md step 6" in read(f_) for f_ in flow_files) and all("2 or 3 agents" not in t_ and "1 review on the `review` model" not in t_ for t_ in [skill_md] + [read(f_) for f_ in flow_files]) and "not used by the lean flow" in skill_md and "targeted tests" in step7 and "scripts/release.sh" in step7, "the lead plans each card; QA uses targeted tests, the full suite runs at release"
        step8 = skill_md[skill_md.index("8. **Ship**"):skill_md.index("## 9. Loop")]
        assert "board.py retro" in step8 and step8.index("board.py retro") < step8.index("board.py archive"), "step 8 runs retro before archive"
        never = skill_md[skill_md.index("## Never"):]
        assert "lessons accept" in never and "kanban-lessons.md" in never, "the Never rule names the lessons files and subcommands"
        assert "[0.20.0] - 2026-11-28" in read(os.path.join(os.path.dirname(os.path.dirname(kdir)), "CHANGELOG.md"))

        # lean flow: docs keep the step log optional; the version matches the changelog
        root_dir = os.path.dirname(os.path.dirname(kdir))
        assert "board.py brief" in skill_md and "## Steps" in skill_md and "Invoke first:" not in skill_md
        top_m = re.search(r"^## \[(\d+\.\d+\.\d+)\] - \d{4}-\d{2}-\d{2}$", read(os.path.join(root_dir, "CHANGELOG.md")), re.M)
        plugin_v = json.loads(read(os.path.join(root_dir, ".claude-plugin", "plugin.json")))["version"]
        assert top_m and tuple(map(int, top_m.group(1).split("."))) >= tuple(map(int, plugin_v.split("."))), (top_m and top_m.group(1), plugin_v)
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
