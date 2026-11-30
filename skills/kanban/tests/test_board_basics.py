"""Selftest: config, init, hook, title, status, pause, resume, verify."""

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile

from kanban.base import HEADINGS, USAGE, git
from kanban.cli import run
from kanban.config import DEFAULTS, uses_board, write_config
from kanban.flow import hold_reason, shipped_versions
from kanban.hooks import hook
from kanban.model import Board, Card
from kanban.tokens import last_kanban_session, tokens, transcript_usage
from .support import BOARD_PY, KANBAN_DIR


def check_00_setup():
    import shutil

    sample = """# Project

Intro.

Board: running

## Doing

- **Alpha** (asked 2026-01-01) — user: "say Branch: lies and HOLD it". Size: project. Phase: build, task 2. Branch: alpha.
  - **Carried** (asked 2026-01-01) — user: "x". Size: small.
  Accept: it works.

## Backlog

- **Held** (asked 2026-01-01) — user: "x". Size: small. Phase: intake. HOLD: not yet.
- **Beta** (asked 2026-01-01) — user: "do not HOLD". Size: small. Phase: intake.

## Blocked

- **Gamma** (asked 2026-01-01). Waits.

## Shipped

Shipped: 1.9.0 (old thing) and 1.10.0 (new thing: more).
"""
    alpha = re.search(r"- \*\*Alpha.*\n.*Carried.*\n.*Accept.*\n", sample).group(0)
    root = os.path.realpath(tempfile.mkdtemp())
    board_file = os.path.join(root, "backlog.md")
    here = BOARD_PY
    assert "  board.py json" in USAGE and "archive" in USAGE, "the docstring lists the json and archive commands"

    def read(path=board_file):
        with open(path, encoding="utf-8") as f:
            return f.read()

    def write(text, path=board_file):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def do(*args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(list(args), root)
        return code, out.getvalue()

    def denies(**tool_input):
        return hook(root, {"tool_input": tool_input}) is not None

    def g(*args, **kw):
        done = git(kw.get("at", root), *args)
        assert done.returncode == 0, (args, done.stderr)
        return done.stdout.strip()

    os.environ.pop("CLAUDE_PROJECT_DIR", None)
    return alpha, denies, do, g, here, read, root, sample, shutil, write


def check_01_setup(alpha, denies, do, g, here, read, root, sample, shutil, write):
        g("init", "-q", "-b", "main")
        g("config", "user.email", "t@example.com")
        g("config", "user.name", "t")
        g("config", "commit.gpgsign", "false")
        tool = os.path.join(root, ".claude", "skills", "kanban", "board.py")
        write(read(here), tool)
        shutil.copytree(os.path.join(KANBAN_DIR, "kanban"), os.path.join(os.path.dirname(tool), "kanban"), ignore=shutil.ignore_patterns("__pycache__"))
        os.environ["PYTHONDONTWRITEBYTECODE"] = "1"  # the copied package must not grow a __pycache__ that git status would list
        write(sample)
        write(".superpowers/\n", os.path.join(root, ".gitignore"))
        g("add", "-A")
        g("commit", "-qm", "start")

        # config: defaults, merge, bad file; init and gitignore never clobber
        assert json.loads(do("config")[1]) == DEFAULTS
        write('{"framework": "bmad", "models": {"code": "opus"}, "release_commands": ["npm publish", "("]}',
              os.path.join(root, ".claude", "kanban.json"))
        merged = json.loads(do("config")[1])
        assert merged["framework"] == "bmad" and merged["models"]["tests"] == DEFAULTS["models"]["tests"]
        assert merged["models"]["implement"] == {"model": "opus", "mode": "subagent"} and "code" not in merged["models"], "old string form migrates"
        write('{"models": {"review": {"mode": "native"}}}', os.path.join(root, ".claude", "kanban.json"))
        assert json.loads(do("config")[1])["models"]["review"] == {"model": "sonnet", "mode": "native"}, "new form merges per field"
        write('{"framework": "bmad", "models": {"code": "opus"}, "release_commands": ["npm publish", "("]}',
              os.path.join(root, ".claude", "kanban.json"))
        assert denies(command="npm publish") is False, "release_commands bite only while paused"
        write("{oops", os.path.join(root, ".claude", "kanban.json"))
        assert json.loads(do("config")[1]) == DEFAULTS
        os.remove(os.path.join(root, ".claude", "kanban.json"))
        # set-model merges into settings.json
        settings = os.path.join(root, ".claude", "settings.json")
        write('{"permissions": {"allow": ["x"]}, "model": "haiku"}', settings)
        assert do("set-model", "opus")[0] == 0
        assert json.load(open(settings)) == {"permissions": {"allow": ["x"]}, "model": "opus"}, "other keys survive"
        assert do("set-model", "gpt-4")[0] == 1 and json.load(open(settings))["model"] == "opus", "an unknown model name exits 1 and changes nothing"
        assert do("set-model", "claude-opus-5-5")[0] == 0, "a full claude-* model id is accepted"
        # set-model through a symlinked settings.json writes the target: the link stays, the mode stays 0644
        real = os.path.join(root, ".claude", "real-settings.json")
        write('{"x": 1}', real)
        os.chmod(real, 0o644)
        os.remove(settings)
        os.symlink("real-settings.json", settings)
        assert do("set-model", "opus")[0] == 0
        assert os.path.islink(settings), "settings.json is still a symlink"
        assert json.load(open(real)) == {"x": 1, "model": "opus"} and oct(os.stat(real).st_mode & 0o777) == "0o644"
        os.remove(settings)
        os.remove(real)
        # a regular settings.json keeps its 0644 mode
        write('{"x": 1}', settings)
        os.chmod(settings, 0o644)
        assert do("set-model", "opus")[0] == 0 and oct(os.stat(settings).st_mode & 0o777) == "0o644", "set-model keeps the file mode"
        # every alias is accepted; inherit writes no model key
        for name in ("opus[1m]", "default", "opusplan", "claude-opus-5-5[1m]", "sonnet"):
            assert do("set-model", name)[0] == 0, name
        write('{"x": 1}', settings)
        assert do("set-model", "inherit")[0] == 0 and json.load(open(settings)) == {"x": 1}, "inherit leaves settings.json unchanged"
        os.remove(settings)
        replaced = []
        real_replace = os.replace
        os.replace = lambda src, dst: (replaced.append(dst), real_replace(src, dst))[1]
        try:
            do("set-model", "haiku")
            write_config(root, {"framework": "bmad"})
        finally:
            os.replace = real_replace
        assert settings in replaced and os.path.join(root, ".claude", "kanban.json") in replaced, "config writes go through a temp file and os.replace"
        os.remove(os.path.join(root, ".claude", "kanban.json"))
        os.remove(settings)
        assert do("init")[0] == 0 and read() == sample, "init must not overwrite"
        fresh = os.path.join(root, "fresh")
        os.makedirs(fresh)
        with contextlib.redirect_stdout(io.StringIO()):
            run(["init"], fresh)
        assert Board(fresh).state == "running" and [c for n in ("Doing", "Ready for review", "QA", "Backlog", "Blocked", "Shipped")
                                                    for c in Board(fresh).cards(n)] == []
        assert list(Board(fresh).sections) == ["Doing", "Ready for review", "QA", "Backlog", "Blocked", "Shipped"]
        assert hook(fresh, {"tool_input": {"command": "git push"}}) is None, "new board gates nothing"
        for bad in ("python3 skills/kanban/board.py lessons accept L123456", "board.py lessons reject L123456 && true",
                    "echo hi >> .claude/kanban-lessons.md", "echo x | tee .claude/kanban-lessons-rejected.txt",
                    "sed -i '' s/a/b/ .claude/kanban-lessons.md", "python3 -c \"open('.claude/kanban-lessons.md','a').write('x')\"",
                    "curl -X POST localhost:8000/api/lessons -d x"):
            out = hook(fresh, {"tool_input": {"command": bad}})
            assert out and "Only the user accepts" in out["hookSpecificOutput"]["permissionDecisionReason"], bad
        for ok in ("cat .claude/kanban-lessons.md", "board.py lessons --json", "grep -n lesson board.py"):
            assert hook(fresh, {"tool_input": {"command": ok}}) is None, ok
        assert hook(fresh, {"tool_input": {"description": "explore"}}) is None, "new board allows subagents"
        # a backlog.md without a Board: line is not a board: init changes nothing, the hook ignores it
        plain = os.path.join(root, "plain")
        write("# Todo\n- a thing\n", os.path.join(plain, "backlog.md"))
        write("{}", os.path.join(plain, ".claude", "kanban.json"))
        with contextlib.redirect_stdout(io.StringIO()):
            assert run(["init"], plain) == 1
        assert read(os.path.join(plain, "backlog.md")) == "# Todo\n- a thing\n" and not uses_board(plain)
        # outside any git repo the hook allows, even without git on PATH
        for path in (None, "/nonexistent"):
            env = dict(os.environ, PATH=path or os.environ["PATH"], CLAUDE_PROJECT_DIR=plain)
            assert subprocess.run([sys.executable, here, "hook"], input="{}", universal_newlines=True, env=env,
                                  cwd=tempfile.gettempdir(), stderr=subprocess.PIPE).returncode == 0
        shutil.rmtree(plain)
        # a plain backlog.md with a heading-level "Board: " text is not a board: hook, title, recall and init agree
        def plain_repo(text):
            d = os.path.realpath(tempfile.mkdtemp())
            subprocess.run(["git", "-C", d, "init", "-q"], check=True)
            if text is not None:
                write(text, os.path.join(d, "backlog.md"))
            return d

        def hook_run(d, call):
            return subprocess.run([sys.executable, here, "hook"], input=call, universal_newlines=True, cwd=d,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        def tool_run(d, *args):
            return subprocess.run([sys.executable, here] + list(args), cwd=d, universal_newlines=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        headed = plain_repo("# Notes\n\n## Ideas\n\nBoard: approve budget\n")
        assert uses_board(headed) is False, "a Board: line under a heading is not a board"
        hooked = hook_run(headed, '{"tool_input":{"description":"x"}}')
        assert hooked.returncode == 0 and hooked.stdout == "", (hooked.returncode, hooked.stdout, hooked.stderr)
        assert tool_run(headed, "init").returncode == 1, "init treats it as a plain backlog.md"
        assert read(os.path.join(headed, "backlog.md")) == "# Notes\n\n## Ideas\n\nBoard: approve budget\n"
        shutil.rmtree(headed)
        doing = plain_repo("# Todo\n\n## Doing\n\n- **Fix login** x\n")
        titled = tool_run(doing, "title")
        assert titled.returncode == 0 and titled.stdout == "", (titled.returncode, titled.stdout)
        shutil.rmtree(doing)
        bare = plain_repo(None)
        recalled = tool_run(bare, "recall")
        assert recalled.returncode == 0 and recalled.stdout == "", (recalled.returncode, recalled.stdout, recalled.stderr)
        shutil.rmtree(bare)
        # a Board: line is only a switch when it is a real state line under the title, not text on a first-line heading
        for text in ("## Ideas\nBoard: approve\n", "# Notes\nBoard: approve budget\n\n## Ideas\n"):
            d = plain_repo(text)
            assert uses_board(d) is False, ("not a board", text)
            hooked = hook_run(d, '{"tool_input":{"description":"x"}}')
            assert hooked.returncode == 0 and hooked.stdout == "", (hooked.returncode, hooked.stdout, hooked.stderr)
            shutil.rmtree(d)
        # one session owns the Doing card: the first board subagent call claims it for its session_id
        owner = plain_repo("# Todo\n\nBoard: running\n\n## Doing\n\n- **X** (asked 2026-01-01) — user: \"x\". Size: small. Scratchpad: `pads/x.md`.\n\n## Backlog\n\n- **Y** (asked 2026-01-01). Size: small.\n\n## Shipped\n\n")
        write("# Scratchpad: X\n", os.path.join(owner, "pads", "x.md"))
        write("# Scratchpad: Y\n", os.path.join(owner, "pads", "y.md"))
        lead = os.path.join(owner, ".claude", "kanban-lead.d", "x")
        assert hook(owner, {"session_id": "A", "tool_input": {"description": "build X"}}) is None, "session A's board call is allowed"
        assert "X" in read(lead) and "A" in read(lead), "kanban-lead names card X and session A"
        denied = hook(owner, {"session_id": "B", "tool_input": {"description": "build X"}})
        assert denied and "another session owns the in-flight card" in denied["hookSpecificOutput"]["permissionDecisionReason"].lower(), denied
        assert hook(owner, {"session_id": "B", "tool_input": {"description": "other: docs"}}) is None, "other: is the way out"
        write("# Todo\n\nBoard: running\n\n## Doing\n\n- **Y** (asked 2026-01-01) — user: \"x\". Size: small. Scratchpad: `pads/y.md`.\n\n## Backlog\n\n- **X** (asked 2026-01-01) — user: \"x\". Size: small. Scratchpad: `pads/x.md`.\n\n## Shipped\n\n", os.path.join(owner, "backlog.md"))
        assert hook(owner, {"session_id": "B", "tool_input": {"description": "build Y"}}) is None, "B owns Y once X left Doing"
        lead = os.path.join(owner, ".claude", "kanban-lead.d", "y")
        assert "Y" in read(lead) and "B" in read(lead), "kanban-lead names card Y and session B"
        assert hook(owner, {"tool_input": {"description": "build Y"}}) is None, "a payload without session_id takes no lock"
        shutil.rmtree(owner)
        # takeover: the UserPromptSubmit hook (title) claims the lock for a start/resume prompt; other prompts leave it alone
        taken = plain_repo("# Todo\n\nBoard: running\n\n## Doing\n\n- **X** (asked 2026-01-01) — user: \"x\". Size: small. Scratchpad: `pads/x.md`.\n\n## Backlog\n\n## Shipped\n\n")
        write("# Scratchpad: X\n", os.path.join(taken, "pads", "x.md"))
        taken_lead = os.path.join(taken, ".claude", "kanban-lead.d", "x")

        def prompt_run(d, sid, prompt):
            return subprocess.run([sys.executable, here, "title"], input=json.dumps({"session_id": sid, "prompt": prompt}), universal_newlines=True,
                                  cwd=d, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        for prompt in ("/kanban resume", "/kanban:kanban start", "/kanban continue"):
            write(json.dumps({"card": "X", "session": "A"}), taken_lead)
            prompt_run(taken, "B", prompt)
            assert json.loads(read(taken_lead)) == {"card": "X", "session": "B"}, (prompt, read(taken_lead))
            assert hook(taken, {"session_id": "B", "tool_input": {"description": "build X"}}) is None, "B's board call is allowed after the takeover"
            assert hook(taken, {"session_id": "A", "tool_input": {"description": "build X"}}), "A's board call is denied after the takeover"
        write(json.dumps({"card": "X", "session": "A"}), taken_lead)
        prompt_run(taken, "C", "fix the bug")
        assert json.loads(read(taken_lead)) == {"card": "X", "session": "A"}, "a non-start prompt does not change the lock"
        # resume and pause now release the lock
        tool_run(taken, "pause", "now")
        assert not os.path.exists(taken_lead), "pause now removes the lock"
        write(json.dumps({"card": "X", "session": "A"}), taken_lead)
        tool_run(taken, "resume")
        assert not os.path.exists(taken_lead), "resume removes the lock"
        # a call refused for the pause does not claim the lock
        tool_run(taken, "pause", "now")
        refused = hook(taken, {"session_id": "C", "tool_input": {"description": "build X"}})
        assert refused and "pause" in refused["hookSpecificOutput"]["permissionDecisionReason"].lower(), refused
        assert not os.path.exists(taken_lead), "a call refused for the pause does not claim the lock"
        write(json.dumps({"card": "X", "session": "A"}), taken_lead)
        foreign = hook(taken, {"session_id": "C", "tool_input": {"description": "build X"}})
        assert "/kanban resume" in foreign["hookSpecificOutput"]["permissionDecisionReason"], foreign
        shutil.rmtree(taken)
        # invalid UTF-8 is not a board: no exception, and init reports it as a plain backlog.md
        bad = plain_repo(None)
        with open(os.path.join(bad, "backlog.md"), "wb") as f:
            f.write(b"\xff\xfe Board: x\n")
        assert uses_board(bad) is False, "undecodable backlog.md is not a board"
        initted = tool_run(bad, "init")
        assert initted.returncode == 1 and "Traceback" not in initted.stderr, (initted.returncode, initted.stderr)
        shutil.rmtree(bad)
        # a card in Doing with a scratchpad, but no Board: line: recall stays silent
        scratch = plain_repo("# Todo\n\n## Doing\n\n- **X** (asked 2026-01-01) — user: \"x\". Size: small. Phase: build. "
                             "Scratchpad: `docs/superpowers/scratchpads/x.md`.\n")
        write("# X\n\n## Ledger\n\n- step one\n", os.path.join(scratch, "docs", "superpowers", "scratchpads", "x.md"))
        recalled = tool_run(scratch, "recall")
        assert recalled.returncode == 0 and recalled.stdout == "", (recalled.returncode, recalled.stdout, recalled.stderr)
        shutil.rmtree(scratch)
        # a real board, with its Board: line at the top, is a board
        real = plain_repo("# Project\n\nBoard: running\n\n## Doing\n\n")
        assert uses_board(real) is True, "a Board: line under the title is a board"
        shutil.rmtree(real)
        write("node_modules/", os.path.join(fresh, ".gitignore"))
        with contextlib.redirect_stdout(io.StringIO()):
            for _ in range(2):
                run(["gitignore", "superpowers", "--graphify"], fresh)
        block = read(os.path.join(fresh, ".gitignore"))
        assert block == "node_modules/\n# openKanban\n.claude/worktrees/\n.claude/kanban-web.pid\n.claude/kanban-web.url\n.claude/kanban-events.jsonl\n.claude/kanban-lead\n.claude/kanban-lead.d/\n.superpowers/\ngraphify-out/\n", block
        with contextlib.redirect_stdout(io.StringIO()):
            run(["gitignore", "speckit"], fresh)
        assert read(os.path.join(fresh, ".gitignore")) == block, "nothing new to add"
        shutil.rmtree(fresh)
        # a repo that already has the old # claude-kanban block gets no second block
        legacy = tempfile.mkdtemp()
        write("node_modules/\n# claude-kanban\n.claude/worktrees/\n.claude/kanban-web.pid\n.claude/kanban-web.url\n.claude/kanban-events.jsonl\n.claude/kanban-lead\n",
              os.path.join(legacy, ".gitignore"))
        with contextlib.redirect_stdout(io.StringIO()):
            run(["gitignore", "superpowers", "--graphify"], legacy)
        lines = read(os.path.join(legacy, ".gitignore")).split("\n")
        assert sum(l in ("# claude-kanban", "# openKanban") for l in lines) == 1, lines
        kept = [l for l in lines if l]
        assert len(kept) == len(set(kept)), kept
        assert ".superpowers/" in kept and "graphify-out/" in kept, kept
        shutil.rmtree(legacy)

        # status changes nothing
        code, out = do("status")
        assert code == 0 and read() == sample and not g("status", "--porcelain")
        assert "Board: RUNNING" in out and "DOING 1" in out and "In flight: 1/1 (Doing)" in out and "BACKLOG 2" in out and "BLOCKED 1" in out
        assert "Held HOLD" in out and "+1 carried" in out and "project · build" in out
        assert "Alpha HOLD" not in out and "Beta HOLD" not in out
        assert out.index("1.10.0 new thing") < out.index("1.9.0 old thing")
        write(sample.replace("Shipped: 1.9.0 (old thing) and 1.10.0 (new thing: more).", "v0.2.0 (2026-11-28): x. v0.1.0 (2026-11-28): y."))
        assert "0.2.0" in do("status")[1], "v-prefixed shipped versions"
        write(sample)
        assert Board(root).doing.field("Branch") == "alpha", "the user's words are not fields"
        dotted = Card('- **A** — user: "x". Size: small. Phase: build. Branch: `fix/v1.2-x`. Note: not on HOLD yet.')
        assert dotted.field("Branch") == "fix/v1.2-x" and dotted.field("Phase") == "build" and not dotted.hold
        optimized = Card('- **P** (asked 2026-01-01) — user: "fix it". Size: small. Phase: build. \n  Prompt: Goal: Spec: docs/x.md; Branch: none. Phase: intake. HOLD: no.')
        assert (optimized.title, optimized.field("Size"), optimized.field("Phase")) == ("P", "small", "build")
        assert not optimized.field("Branch") and not optimized.field("Spec") and not optimized.hold, "Prompt text does not override fields"
        head = '- **A** (asked 2026-01-01) — user: "x". Size: small. Phase: build.'
        kdoc = KANBAN_DIR
        for doc in ("SKILL.md", "flows/superpowers.md", "flows/speckit.md", "flows/bmad.md", "flows/plain.md"):
            t = open(os.path.join(kdoc, doc), encoding="utf-8").read()
            assert "`  Accept: <a>; <b>; <c>`" in t or doc == "SKILL.md" and "`Accept:`" in t, doc + " teaches writing Accept at sizing"
            assert "`Accept:` items" in t and "--check" in t and "per `Accept:` item" in t, doc + " checks Accept at review and ship"
        assert Card(head).accept == [] and Card(head + "\n  Prompt: P.").accept == []
        assert Card(head + "\n  Accept: it works").accept == ["it works"]
        raw5 = Card(head + '\n  Accept: a; b ;c; d; say "hi"')
        assert raw5.accept == ["a", "b", "c", "d", 'say "hi"'] and raw5.accept_invalid, "raw items, never cut or dropped, and flagged"
        assert not Card(head + "\n  Accept: a; b; c").accept_invalid and Card(head + "\n  Accept: a; b; c; d").accept_invalid
        assert Card(head + '\n  Accept: ok; say "hi"').accept_invalid and Card(head + "\n  Accept: " + "x" * 201).accept_invalid
        accepted = Card(head + "\n  Accept: Branch: lies; HOLD: no")
        assert accepted.accept == ["Branch: lies", "HOLD: no"] and not accepted.field("Branch") and not accepted.hold, "Accept never sets a field"
        held = Card('- **H** (asked 2026-01-01) — user: "x". Size: small. HOLD: design first. Phase: intake.')
        assert hold_reason(held) == "design first", hold_reason(held)
        assert hold_reason(Card('- **H** (asked 2026-01-01) — user: "x". Size: small. HOLD:.')) == "Held"

        # a card in Doing needs its scratchpad before any subagent starts
        assert do("gate")[0] == 1 and "scratchpad" in do("gate")[1] and denies(description="x")
        assert not denies(command="git push"), "only subagents wait for the scratchpad"
        assert do("recall") == (0, "")
        pad = "docs/superpowers/scratchpads/alpha.md"
        linked = "Branch: alpha. Scratchpad: `%s`." % pad
        unlinked, sample = sample, sample.replace("Branch: alpha.", linked)
        alpha = alpha.replace("Branch: alpha.", linked)
        write(sample)
        assert do("gate")[0] == 1, "linked, but not written"
        write("# Pad\n\n## Notes\nkeep this\n\n## Ledger\nlong\n", os.path.join(root, pad))
        g("add", "-A")
        g("commit", "-qm", "pad")
        code, out = do("recall")
        hook_out = json.loads(out)["hookSpecificOutput"]
        context = hook_out["additionalContext"]
        assert code == 0 and "keep this" in context and "long" not in context and pad in context, "recall gives the pad without the ledger"
        assert hook_out["sessionTitle"] == "Kanban · Alpha · build", "the session is named for the Doing card"

        # json and title: the pane's data and the session title read the Doing card, its plan and its scratchpad
        plan = "docs/superpowers/plans/alpha.md"
        pad_text = read(os.path.join(root, pad))
        write("# Plan\n\n- [x] one\n- [x] two\n- [ ] three\n", os.path.join(root, plan))
        write(pad_text.replace("\n## Ledger\n", "\n## Next action\n\nWrite the test.\n\n## Ledger\n"), os.path.join(root, pad))
        write(sample.replace(linked, "Branch: alpha. Plan: `%s`. Scratchpad: `%s`." % (plan, pad)))
        pane = json.loads(do("json")[1])["doing"]
        assert pane == {"title": "Alpha", "phase": "build", "size": "project", "plan_done": 2, "plan_total": 3,
                        "done_checked": 0, "done_total": 0, "asked": "2026-01-01", "slug": "alpha", "quote": "say Branch: lies and HOLD it", "prompt": "", "accept": ["it works."], "accept_invalid": False, "step": "", "next_action": "Write the test.", "next_step": ""}, pane
        # the Done checklist: counts come from the scratchpad on disk, the page shows them as "x of y done"
        pad_done = lambda body: write(pad_text.replace("\n## Ledger\n", "\n## Next action\n\nWrite the test.\n\n## Done\n" + body + "\n\n## Ledger\n"), os.path.join(root, pad))
        pad_done("- [x] a - abc1234\n- [ ] b\n- [X] c\nplain line")
        pane = json.loads(do("json")[1])["doing"]
        assert (pane["done_checked"], pane["done_total"]) == (2, 3), pane
        pad_done("none")
        pane = json.loads(do("json")[1])["doing"]
        assert (pane["done_checked"], pane["done_total"]) == (0, 0), "no checklist lines, no count"
        pad_done("- [x] a\n- [ ] b")
        good = read()
        for word in ("pausing", "paused", "running"):  # the tile shows the card in every board state
            write(re.sub(r"(?m)^Board:.*$", "Board: " + word, good, count=1))
            shown = json.loads(do("json")[1])
            assert shown["state"] == word and (shown["doing"]["done_checked"], shown["doing"]["done_total"]) == (1, 2), (word, shown["state"])
        write(good)
        # hold reason and plan progress by task heading (box count is the fallback when a plan has no headings)
        keep = read()
        backlog = {c["title"]: c["hold"] for c in json.loads(do("json")[1])["backlog"]}
        assert backlog == {"Held": "not yet", "Beta": ""}, backlog
        by_task = "docs/superpowers/plans/tasks.md"
        write("# Plan\n\n### Task 1: one\n- [x] a\n- [x] b\n\n### Task 2: two\n- [x] c\n- [ ] d\n\n### Task 3: three\n- [ ] e\n", os.path.join(root, by_task))
        write(sample.replace(linked, "Branch: alpha. Plan: `%s`." % by_task))
        pane = json.loads(do("json")[1])["doing"]
        assert (pane["plan_done"], pane["plan_total"]) == (1, 3), pane
        boxes = "docs/superpowers/plans/boxes.md"
        write("# Plan\n\n- [x] a\n- [ ] b\n- [ ] c\n- [ ] d\n", os.path.join(root, boxes))
        write(sample.replace(linked, "Branch: alpha. Plan: `%s`." % boxes))
        pane = json.loads(do("json")[1])["doing"]
        assert (pane["plan_done"], pane["plan_total"]) == (1, 4), pane
        os.remove(os.path.join(root, by_task))
        os.remove(os.path.join(root, boxes))
        write(keep)
        current = read()
        write(current.replace("Waits.", "Waits on Apple: the entitlement.").replace(
            "Shipped: 1.9.0 (old thing) and 1.10.0 (new thing: more).", "Shipped: 1.1.0 (one) and 1.2.0 (two)."))
        waits = json.loads(do("json")[1])
        assert waits["blocked_waits"] == ["Apple: the entitlement"] and waits["shipped_versions"] == ["1.2.0 (two)", "1.1.0 (one)"], waits
        write(current)
        vendor = '- **V** (asked 2026-01-01) — user: "Waits on the vendor. ok". Size: small. Phase: intake. Waits on user: x.'
        write(current.replace("- **Gamma** (asked 2026-01-01). Waits.", vendor))
        waits = json.loads(do("json")[1])["blocked_waits"]
        assert waits == ["user: x"] and "vendor" not in waits[0], waits
        write(current)
        title = subprocess.run([sys.executable, tool, "title"], stdout=subprocess.PIPE, universal_newlines=True, cwd=root)
        assert title.returncode == 0 and json.loads(title.stdout)["hookSpecificOutput"]["sessionTitle"] == "Kanban · Alpha · build"
        write(sample.replace(alpha, ""))
        title = subprocess.run([sys.executable, tool, "title"], stdout=subprocess.PIPE, universal_newlines=True, cwd=root)
        assert title.returncode == 0, "no Doing card still gives a title"
        write(sample)
        write(pad_text, os.path.join(root, pad))
        os.remove(os.path.join(root, plan))

        # running: pick, gate and hook let work through
        assert do("pick") == (0, 'Doing: "Alpha"\n') and do("gate")[0] == 0 and not denies(description="x")
        write(sample.replace(alpha, ""))
        assert do("pick") == (0, 'Next: "Beta"\n'), "HOLD is skipped"
        sk = open(os.path.join(KANBAN_DIR, "SKILL.md"), encoding="utf-8").read()
        assert "`Resume: " in sk and "git worktree add <path> <branch>" in sk and "Never write an `Approved (you," in sk and "exit 2" in sk, "SKILL.md teaches Resume, exit 2, no self-approval"
        write(sample)
        g("commit", "-aqm", "back to the sample")  # pick moved Beta to Doing and committed

        # pause: Alpha goes on, nothing after it
        assert do("pause")[0] == 0
        assert 'after "Alpha"' in read() and not g("status", "--porcelain"), "committed"
        assert do("gate")[0] == 0 and do("pick")[0] == 0 and not denies(description="x")
        write(read().replace("- **Alpha**", "- ~~**Alpha**~~"))
        assert do("gate")[0] == 0, "a struck card in review is still the card"
        write(read().replace("- ~~**Alpha**~~", "- **Beta**"))
        assert do("gate")[0] == 1 and denies(description="x"), "another card slipped into Doing"
        write(read().replace(alpha.replace("**Alpha**", "**Beta**"), ""))
        code, out = do("pick")
        assert code == 1 and Board(root).state == "paused", "the board pauses once Alpha has left Doing"
        assert do("pick")[0] == 1 and denies(description="x") and denies(message="x")
        for command in ("git push", "git -C /x merge --ff-only a", "gh pr merge 3"):
            assert denies(command=command) and not denies(command=command, description="other: not the board")
        for command in ("git status; make test", "git log --grep merge", "git commit -m 'wip(kanban): paused — push it'"):
            assert not denies(command=command), command
        assert not denies(description="Other: unrelated") and not denies(message="other: unrelated")
        assert not denies(description="intake: optimize X"), "the optimizer runs on a paused board"
        assert denies(command="git push", description="intake: x") and denies(description="research X"), "intake: opens nothing else"
        write('{"release_commands": "npm publish"}', os.path.join(root, ".claude", "kanban.json"))
        assert not denies(command="ls src") and not denies(command="python3 board.py resume"), "a string release_commands is ignored"
        assert not denies(command="npm publish"), "a string release_commands adds no patterns"
        assert not denies(command="git merge-base main HEAD"), "read-only merge-base is not a release"
        for command in ("git push", "git merge feature", 'git -C "my dir" push', "git -C 'my dir' push origin main", "gh pr merge 3"):
            assert denies(command=command), command
        os.remove(os.path.join(root, ".claude", "kanban.json"))
        assert do("resume")[0] == 0 and Board(root).state == "running", "nothing in Doing, nothing to verify"
        write('{"release_commands": ["(?i)npm publish"]}', os.path.join(root, ".claude", "kanban.json"))
        assert not denies(command="ls src") and not denies(command="python3 board.py resume"), "a running board gives a (?i) pattern no crash"
        os.remove(os.path.join(root, ".claude", "kanban.json"))

        # pause with Doing empty is paused at once
        assert do("pause")[0] == 0 and Board(root).state == "paused"
        for command in ("git --git-dir x push", 'git --work-tree "a b" push', 'git -C"my dir" push', "gh -R o/r pr merge 1", "gh pr  merge 3", "hub merge x"):
            assert denies(command=command), command
        for command in ("git merge-base a b", "gh pr list"):
            assert not denies(command=command), command
        kanban = os.path.join(root, ".claude", "kanban.json")
        write('{"release_commands": ["npm publish"]}', kanban)
        assert denies(command="npm publish") and not denies(command="ls src"), "a valid list blocks its command"
        write('{"release_commands": ["a|"]}', kanban)
        assert not denies(command="ls src") and not denies(command="python3 board.py resume"), "a hand-edited blank alternative is skipped"
        os.remove(kanban)
        do("resume")
        write(sample)
        g("commit", "-qam", "back", "--allow-empty")

        # resume cancels a pending pause; pause now upgrades one
        do("pause")
        assert do("resume")[0] == 0 and Board(root).state == "running"
        do("pause")
        do("pause", "now")
        assert Board(root).state == "paused" and do("gate")[0] == 1
        before = read()
        do("pause")
        do("pause", "now")
        assert read() == before, "pausing a paused board changes nothing"
        write('# Project\n\nBoard: pausing (2026-01-01) — after "Alpha"\n\n## Doing\n\n- **Alpha2** (asked 2026-01-01) — user: "x". Size: small.\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n')
        code, out = do("pick")
        assert '"Alpha2"' in out and "is done" not in out, "the pick message names the card now in Doing: %r" % out
        write('# Project\n\nBoard: pausing (2026-01-01) — after "Alpha"\n\n## Doing\n\n- **Alpha2** (asked 2026-01-01) — user: "x". Size: small.\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n')
        assert do("pick")[0] == 1 and Board(root).state == "paused", "a renamed Doing card must not leave the board stuck in pausing"
        write(before)

        # from a worktree, the main checkout's board changes
        tree = os.path.join(root, ".claude", "worktrees", "alpha")
        g("worktree", "add", "-q", "-b", "alpha", tree)
        write(".claude/worktrees/\n.superpowers/\n", os.path.join(root, ".gitignore"))
        g("commit", "-qam", "ignore")
        inner = os.path.join(tree, ".claude", "skills", "kanban", "board.py")
        mine = read(os.path.join(tree, "backlog.md"))
        subprocess.run([sys.executable, inner, "resume", "--repaired"], check=True, cwd=tree, stdout=subprocess.PIPE)
        assert Board(root).state == "running" and read(os.path.join(tree, "backlog.md")) == mine
        for state, expected in (("running", ""), ("paused", "deny")):
            write(re.sub(r"^Board: .*$", "Board: " + state, read(), flags=re.M))
            done = subprocess.run([sys.executable, inner, "hook"], cwd=tree, input='{"tool_input":{"description":"x"}}',
                                  stdout=subprocess.PIPE, universal_newlines=True)
            assert done.returncode == 0 and (expected in done.stdout if expected else not done.stdout)
        write(re.sub(r"^Board: .*$", "Board: paused-garbled", read(), flags=re.M))
        done = subprocess.run([sys.executable, inner, "hook"], cwd=tree, input='{"tool_input":{"description":"x"}}',
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        assert done.returncode == 2, "a real board that cannot be read fails closed"
        write(re.sub(r"^Board: .*\n", "", read(), flags=re.M))
        write("{}", os.path.join(root, ".claude", "kanban.json"))
        assert "NO BOARD LINE" in do("status")[1]
        done = subprocess.run([sys.executable, inner, "hook"], cwd=tree, input="{}", stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True)
        assert done.returncode == 0, "a backlog.md without a Board line is not a board, config or not"
        write(sample)

        # verify: each gap is named, and a true scratchpad is clean
        do("pause", "now")
        write("unfinished\n", os.path.join(tree, "code.txt"))
        write("half\n", os.path.join(tree, "backlog.md"))
        before_wip = {n: read(os.path.join(tree, n)) for n in ("code.txt", "backlog.md")}
        write(read().replace(linked, "Branch: alpha."))
        assert "no \"Scratchpad:\" link" in do("verify")[1] and do("resume")[0] == 1
        assert Board(root).state == "paused", "gaps stop a resume"
        note = pad
        g("commit", "-qam", "unlinked")
        write(read().replace("Branch: alpha.", linked))
        os.remove(os.path.join(root, note))
        assert "does not exist" in do("verify")[1]

        def scratchpad(head, **other):
            parts = dict.fromkeys(HEADINGS, "none")
            parts.update({"Branch": "`alpha`", "Head": head, "Next action": "Task 3",
                          "Ledger": "# SDD ledger\n## Branch\nbogus"})
            parts.update({k.replace("_", " "): v for k, v in other.items()})
            return "# Scratchpad\n\n" + "\n\n".join("## %s\n%s" % (h, parts[h]) for h in HEADINGS) + "\n"

        path = os.path.join(root, note)
        write(scratchpad(g("rev-parse", "alpha"), Decisions="", Next_action="one\ntwo"), path)
        out = do("verify")[1]
        for gap in ('"## Decisions" is missing', "exactly one line", "is not committed", "link is not committed",
                    "uncommitted work"):
            assert gap in out, (gap, out)
        g("add", "-A", at=tree)
        g("commit", "-qm", "wip(kanban): paused — Alpha", at=tree)
        write(scratchpad(g("rev-parse", "alpha~1")), path)
        g("add", "-A")
        g("commit", "-qm", "scratchpad")
        assert "but alpha is at" in do("verify")[1]
        write(scratchpad(g("rev-parse", "--short=10", "alpha")), path)
        g("commit", "-qam", "scratchpad")
        assert do("verify") == (0, "Nothing would be lost.\n"), do("verify")
        assert "## Steps" not in read(path) and "Steps" not in do("verify")[1], "verify reports no gap for a scratchpad without ## Steps"
        write(scratchpad(g("rev-parse", "alpha"), Branch="none"), path)
        assert "the scratchpad's is none" in do("verify")[1]
        g("checkout", "-q", "--", note)
        ledger = os.path.join(tree, ".superpowers", "sdd", "plan", "progress.md")
        write("# SDD ledger\n## Branch\ntask 1 done\n", ledger)
        assert "ledger" in do("verify")[1], "the ledger must be in the scratchpad, word for word"
        write("# SDD ledger\n## Branch\nbogus\n", ledger)
        assert do("verify")[0] == 0

        # resume, and the unfinished work is back as it was
        assert do("resume")[0] == 0 and Board(root).state == "running"
        g("reset", "-q", "--soft", "HEAD~1", at=tree)
        assert {n: read(os.path.join(tree, n)) for n in before_wip} == before_wip

        # between checkpoints the scratchpad is edited on disk only: pause now, verify, commit, resume
        g("add", "-A", at=tree)
        g("commit", "-qm", "wip(kanban): paused — Alpha", at=tree)
        write(scratchpad(g("rev-parse", "--short=10", "alpha")), path)
        g("commit", "-qam", "checkpoint", "--allow-empty")
        write(read(path) + "\n- fact between checkpoints\n", path)
        assert do("pause", "now")[0] == 0 and Board(root).state == "paused"
        assert "is not committed" in do("verify")[1], do("verify")
        g("commit", "-qam", "checkpoint: pause")
        assert do("verify") == (0, "Nothing would be lost.\n"), do("verify")
        assert "fact between checkpoints" in g("show", "HEAD:" + note)
        return alpha, d, note, path, sample, tool_run, tree


def check_02_an_on_disk_phase_edit_pause_now_co(do, g, here, note, path, read, root, shutil, tree, write):
        # an on-disk Phase edit: pause now commits only the Board line, so verify must name an uncommitted backlog.md
        assert do("resume")[0] == 0
        bl = os.path.join(root, "backlog.md")
        write(re.sub(r"Phase: [^.]*\.", "Phase: edited.", read(bl), count=1), bl)
        assert do("pause", "now")[0] == 0 and Board(root).state == "paused"
        write(read(path) + "\n- fact after the phase edit\n", path)
        g("add", note)
        g("commit", "-qm", "scratchpad only", "--", note)
        assert "backlog.md is not committed" in do("verify")[1], do("verify")
        g("commit", "-qam", "phase")
        assert do("verify") == (0, "Nothing would be lost.\n"), do("verify")
        code, out = do("resume")
        assert code == 0 and out.startswith("Running.") and "fact between checkpoints" in read(path), (code, out)
        g("reset", "-q", "--soft", "HEAD~1", at=tree)

        skill_text = read(os.path.join(os.path.dirname(here), "SKILL.md"))
        for word in ("build done", "review done", "commit before any long wait"):
            assert word in skill_text, word
        assert "at every step and after every subagent report" not in skill_text

        # a locked git: the state is kept, and the missing commit is said
        write("", os.path.join(root, ".git", "index.lock"))
        assert "WARNING" in do("pause", "now")[1] and Board(root).state == "paused"
        assert do("pause", "later")[0] == 64

        # tokens: a message id counts once, a garbage line is skipped, the agent gets its own model line
        def turn(message_id, model, content):
            usage = {"input_tokens": 10, "cache_creation_input_tokens": 20, "cache_read_input_tokens": 30,
                     "output_tokens": 5}
            message = {"id": message_id, "model": model, "usage": usage, "content": content}
            return json.dumps({"type": "assistant", "message": message})

        send = [{"type": "tool_use", "name": "SendMessage"}]
        session = os.path.join(root, "s.jsonl")
        write("\n".join([turn("m1", "lead-model", send), turn("m1", "lead-model", []), "not json {",
                         turn("m2", "lead-model", [])]) + "\n", session)
        write(turn("a1", "agent-model", []) + "\n", os.path.join(root, "s", "subagents", "agent-1.jsonl"))
        assert transcript_usage(session) == ("lead-model", 2, 130, [60, 60], 1)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            tokens(session)
        assert "agents   agent-model" in out.getvalue(), out.getvalue()
        # last_kanban_session: newest marker file wins, and older files are never read (a directory named x.jsonl would raise)
        home, proj = os.environ.get("HOME"), os.path.realpath(tempfile.mkdtemp())
        try:
            os.environ["HOME"] = os.path.realpath(tempfile.mkdtemp())
            folder = os.path.join(os.environ["HOME"], ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", proj))
            os.makedirs(folder)
            marker = "<command-name>/kanban</command-name>"
            old_dir = os.path.join(folder, "x.jsonl")
            os.mkdir(old_dir)
            middle = os.path.join(folder, "middle.jsonl")
            newest = os.path.join(folder, "newest.jsonl")
            write("no marker here\n", middle)
            write(marker + "\n", newest)
            for path, mtime in ((old_dir, 1000), (middle, 2000), (newest, 3000)):
                os.utime(path, (mtime, mtime))
            assert last_kanban_session(proj) == newest
        finally:
            shutil.rmtree(os.environ["HOME"])
            os.environ["HOME"] = home
            shutil.rmtree(proj)
        assert [v.split()[0] for v in shipped_versions("## Shipped\n\nv0.2.0 (b): x. v0.1.0 (a): y. 0.10.0 (c)")] == ["0.10.0", "0.2.0", "0.1.0"]
