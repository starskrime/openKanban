"""Selftest: the stuck check (heartbeat per in-flight card, board.py watch verdicts, pane data)."""

import contextlib
import io
import json
import os
import re
import shutil
import tempfile

from kanban.base import git, read_text
from kanban.cli import run
from kanban.flow import pane_data
from kanban.hooks import hook
from kanban.model import Board
from kanban.watch import agent_start, agent_stop, heartbeat, watch_rows, watch_until_stuck

from .support import patch

T = 1793491200  # 2026-11-01 00:00 UTC
CARD = '- **%s** (asked 2026-11-01) — user: "x". Size: small. Phase: build.\n'


def selftest_watch():
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        _watch(d)
    finally:
        shutil.rmtree(d)


def selftest_watch_stuck():
    """watch --until-stuck says nothing while cards move, then ends with the stuck ones; a watcher started again gives a nudged card a fresh period."""
    d = os.path.realpath(tempfile.mkdtemp())
    board = "# P\n\nBoard: %s\n\n## Doing\n\n" + CARD % "One" + CARD % "Two" + "\n## Backlog\n\n## Blocked\n\n## Shipped\n"

    def put(text, name="backlog.md"):
        with open(os.path.join(d, name), "w", encoding="utf-8") as f:
            f.write(text)
    clock = [T]

    def nap(seconds):
        clock[0] += seconds
        assert clock[0] < T + 7200, "it never ended"
        for slug in alive:
            os.makedirs(os.path.join(d, ".claude", "worktrees", slug), exist_ok=True)
            heartbeat(d, {"tool_name": "Bash", "cwd": os.path.join(d, ".claude", "worktrees", slug), "tool_input": {"command": alive[slug] % clock[0], "timeout": 1000}}, now=clock[0])

    def wait():
        began = clock[0]
        return watch_until_stuck(d, now=lambda: clock[0], sleep=nap), (clock[0] - began) / 60
    try:
        git(d, "init", "-q")
        os.makedirs(os.path.join(d, ".claude"))
        put('{"parallel": 2}', ".claude/kanban.json")
        put(board % "running")
        alive = {"one": "ls %d"}  # Two's agent died before its first call
        said, minutes = wait()
        assert "Two" in said and "idle" in said and "One" not in said and 10 <= minutes < 12, (said, minutes)
        said, minutes = wait()
        assert "Two" in said and 10 <= minutes < 12, ("a watcher started again waits a full period", said, minutes)
        alive = {"one": "ls %d", "two": "same %.0s"}
        said, minutes = wait()
        assert "Two" in said and "looping" in said and minutes < 3, (said, minutes)
        put(board % "paused (2026-11-01)")
        assert wait() == ("The board is paused.", 0)
        put("# P\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n")
        assert wait() == ("No card in flight.", 0)
    finally:
        shutil.rmtree(d)


def selftest_agent_hooks():
    """The scratchpad goes in with a card agent, and the agent is sent back once when it stops with the scratchpad behind."""
    d = os.path.realpath(tempfile.mkdtemp())
    pad = os.path.join(d, "docs", "one.md")
    good = "# Scratchpad\n\n## Step\n\n6 Build\n\n## Done\n\n- [x] size\n\n## Next action\n\nReview.\n"

    def save(text, path=pad):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        git(d, "add", "-A")
        git(d, "commit", "-qm", "x")
    try:
        git(d, "init", "-q", "-b", "main")
        git(d, "config", "user.email", "t@example.com")
        git(d, "config", "user.name", "t")
        os.makedirs(os.path.join(d, "docs"))
        os.makedirs(os.path.join(d, ".claude"))
        save('{"parallel": 2, "steps": false}', os.path.join(d, ".claude", "kanban.json"))
        card = CARD.rstrip("\n") + " Scratchpad: `docs/%s.md`.\n"
        board = "# P\n\nBoard: running\n\n## Doing\n\n" + card % ("One", "one") + card % ("Two", "two") + "\n## Backlog\n\n## Blocked\n\n## Shipped\n"
        save(board, os.path.join(d, "backlog.md"))
        save(good)
        save(good, os.path.join(d, "docs", "two.md"))
        go = lambda slug, kind="openkanban:card": hook(d, {"tool_name": "Agent", "session_id": "s", "tool_input": {"description": "card:%s: lead" % slug, "prompt": "p", "subagent_type": kind}})
        # in: one waiting dispatch gets its scratchpad, once; two waiting at the same time are not guessed at
        assert agent_start(d, now=T) is None, "no dispatch waits"
        go("one")
        out = agent_start(d)
        assert "docs/one.md" in out["hookSpecificOutput"]["additionalContext"] and "Review." in out["hookSpecificOutput"]["additionalContext"], out
        assert agent_start(d) is None, "given once"
        go("one")
        go("two")
        assert agent_start(d) is None and agent_start(d) is None, "two wait: neither is guessed"
        go("one", "Explore")
        assert agent_start(d) is None, "only card agents"
        go("two")
        save(good + "x" * 10000, os.path.join(d, "docs", "two.md"))
        assert agent_start(d) is None, "over the hook's text limit: the agent reads it itself"
        # out: refused once while the scratchpad is behind, then let go
        subs = os.path.join(d, ".git", "log", "subagents")
        os.makedirs(subs)
        n = [0]

        def stop(card="one", again=False, kind="openkanban:card", **k):  # a new agent each time, unless `again`
            n[0] += 0 if again else 1
            name = os.path.join(subs, "agent-a%d" % n[0])
            with open(name + ".jsonl", "w", encoding="utf-8") as f:
                f.write(json.dumps({"timestamp": "2026-11-01T00:00:00.000Z"}) + "\n")
            with open(name + ".meta.json", "w", encoding="utf-8") as f:
                json.dump({"agentType": kind, "description": "card:%s: lead" % card}, f)
            return agent_stop(d, dict({"agent_id": "a%d" % n[0], "transcript_path": os.path.join(d, ".git", "log.jsonl"), "hook_event_name": "SubagentStop"}, **k))
        assert stop() is None, "written since the agent began, committed, complete"
        os.utime(pad, (T - 60, T - 60))
        assert "not updated" in stop()["reason"], stop()
        assert stop(again=True) is None, "one refusal per agent"
        seen = read_text(os.path.join(d, "backlog.md"))
        kept = lambda: os.path.join(d, ".git", "kanban-review", "one", "a%d.md" % n[0])
        report = "f.py:1 can't work\nVerdict: fix 1"
        assert "not updated" in stop(kind="openkanban:card-ui")["reason"], "the browser variant is a card agent too"
        assert stop(kind="openkanban:reviewer", last_assistant_message=report) is None and not os.path.exists(kept()), "not in review: a late report is not kept"
        save(re.sub(r"(\*\*One\*\*.*?Phase: )\w+", r"\1review", seen), os.path.join(d, "backlog.md"))
        assert stop(kind="openkanban:reviewer", last_assistant_message="Stopped, no review done.") is None and not os.path.exists(kept()), "no verdict, no report"
        assert stop(kind="openkanban:reviewer", hook_event_name="PreToolUse", tool_input={"message": report}) is None, "a read-only agent has no scratchpad to write"
        assert stop(kind="openkanban:reviewer", again=True, last_assistant_message="bye, verdict given") is None
        with open(kept(), encoding="utf-8") as f:
            assert f.read() == report, "its report is kept word for word, and closing words do not replace it"
        save(seen, os.path.join(d, "backlog.md"))
        assert stop(stop_hook_active=True) is None, "never twice in a row"
        out = stop(hook_event_name="PreToolUse")["hookSpecificOutput"]
        assert out["permissionDecision"] == "deny" and "not updated" in out["permissionDecisionReason"], out
        save(good.replace("Review.", ""))
        assert "Next action" in stop()["reason"]
        with open(pad, "w", encoding="utf-8") as f:
            f.write(good + "more\n")
        assert "commit" in stop()["reason"]
        assert stop("other") is None and agent_stop(d, {"agent_id": "zz"}) is None, "not a known card: let go"
        save(good)
        save(board.replace("## Doing\n\n" + card % ("One", "one"), "## Doing\n\n"), os.path.join(d, "backlog.md"))
        os.utime(pad, (T - 60, T - 60))
        assert stop() is None, "a shipped or blocked card has nothing to hand on"
    finally:
        shutil.rmtree(d)


def _watch(d):
    for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
        git(d, *a)
    os.makedirs(os.path.join(d, ".claude"))

    def config(**extra):
        with open(os.path.join(d, ".claude", "kanban.json"), "w", encoding="utf-8") as f:
            json.dump(dict({"parallel": 2, "steps": False, "ready": [], "done": []}, **extra), f)

    config()
    with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
        f.write("# P\n\nBoard: running\n\n## Doing\n\n%s%s\n## Backlog\n\n\n## Blocked\n\n\n## Shipped\n\n" % (CARD % "A", CARD % "B"))
    git(d, "add", "-A")
    git(d, "commit", "-q", "-m", "board")
    wt = os.path.join(d, ".claude", "worktrees", "a")
    os.makedirs(wt)
    os.makedirs(os.path.join(d, ".claude", "worktrees", "b"))

    def row(now, slug="a", **kw):
        return next(r for r in watch_rows(d, now=now, **kw) if r["slug"] == slug)

    def call(command, **kw):
        return {"cwd": wt, "tool_name": "Bash", "tool_input": dict({"command": command}, **kw)}

    # no heartbeat yet: ok, no minutes
    r = row(T)
    assert r["verdict"] == "ok" and r["minutes"] is None and r["phase"] == "build" and r["column"] == "Doing", r
    # a call 1 min ago: ok; 11 min ago: idle (default 10)
    heartbeat(d, call("ls", timeout=60000), now=T)
    assert row(T + 60)["verdict"] == "ok" and row(T + 60)["minutes"] == 1, row(T + 60)
    assert row(T + 11 * 60)["verdict"] == "idle", row(T + 11 * 60)
    assert row(T + 11 * 60, "b")["verdict"] == "ok", "the call was a's, not b's"
    # not idle while a command may still run (its timeout), idle once it is past
    heartbeat(d, call("sleep 1200", timeout=30 * 60000), now=T)
    assert row(T + 20 * 60)["verdict"] == "ok", row(T + 20 * 60)
    assert row(T + 41 * 60)["verdict"] == "idle"
    # reading three files is work, reading one place three times is a loop; a reviewer has only such calls
    for n in range(3):
        heartbeat(d, {"tool_name": "Read", "tool_input": {"file_path": os.path.join(wt, "f%d.py" % n)}}, now=T)
    assert row(T + 60)["verdict"] == "ok", row(T + 60)
    for n in range(3):
        heartbeat(d, {"tool_name": "Read", "tool_input": {"file_path": os.path.join(wt, "f.py")}}, now=T)
    assert row(T + 60)["verdict"] == "looping", row(T + 60)
    # so with a browser: three different clicks are work, one click three times is a loop
    for n in range(6):
        heartbeat(d, {"cwd": wt, "tool_name": "mcp__playwright__browser_click", "tool_input": {"element": "button", "ref": "e%d" % min(n, 3)}}, now=T)
        assert row(T + 60)["verdict"] == ("looping" if n == 5 else "ok"), (n, row(T + 60))
    # a background command returns at once
    heartbeat(d, call("serve", run_in_background=True, timeout=600000), now=T)
    assert row(T + 11 * 60)["verdict"] == "idle"
    # the threshold is a kanban.json setting
    config(watch={"idle_minutes": 5})
    heartbeat(d, call("ls"), now=T)
    assert row(T + 4 * 60)["verdict"] == "ok" and row(T + 6 * 60)["verdict"] == "ok", "running: default timeout 2 min"
    assert row(T + 8 * 60)["verdict"] == "idle"
    config(watch={"idle_minutes": "x", "loop_count": 0})  # bad values: the defaults
    assert row(T + 11 * 60)["verdict"] == "ok" and row(T + 13 * 60)["verdict"] == "idle"
    config(watch=[])
    assert row(T + 13 * 60)["verdict"] == "idle"
    config()
    # looping: the same command 3 times in a row; a different one breaks it
    for _ in range(3):
        heartbeat(d, call("python3 -m pytest t.py"), now=T)
    assert row(T + 60)["verdict"] == "looping", row(T + 60)
    heartbeat(d, call("git diff"), now=T)
    assert row(T + 60)["verdict"] == "ok"
    # over SLE: from the metrics' work item age
    patch("flow_metrics", lambda root, days=30, now=None: {"age": [{"title": "A", "column": "Doing", "seconds": 9, "over": True}]})
    try:
        assert row(T + 60)["verdict"] == "over SLE" and row(T + 60, sle=False)["verdict"] == "ok"
    finally:
        from kanban import metrics
        patch("flow_metrics", metrics.flow_metrics)
    # attribution: a card:<slug> prefix, or a worktree path in the command; nothing for no card
    heartbeat(d, {"cwd": d, "tool_input": {"description": "card:b: build", "prompt": "x"}}, now=T)
    heartbeat(d, {"cwd": d, "tool_input": {"command": "git -C .claude/worktrees/b status"}}, now=T + 60)
    assert row(T + 120, "b")["minutes"] == 1
    heartbeat(d, {"cwd": d, "tool_input": {"command": "ls"}}, now=T)  # no card: no file, no error
    heartbeat("/nonexistent/x", call("ls"), now=T)  # never raises
    heartbeat(d, {}, now=T)
    # the hook records it on every Bash call
    hook(d, call("echo hooked"))
    assert row(None)["minutes"] == 0, row(None)
    # board.py watch prints each card and a verdict; --json gives the rows
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = run(["watch"], d)
    assert code == 0 and "A (Doing, Phase: build): last call 0 min" in out.getvalue() and "B (Doing" in out.getvalue(), out.getvalue()
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = run(["watch", "--json"], d)
    rows = json.loads(out.getvalue())
    assert code == 0 and [r["slug"] for r in rows] == ["a", "b"] and "verdict" in rows[0], rows
    # the web board's data: last activity and a stuck badge (idle / looping only)
    for _ in range(3):
        heartbeat(d, call("same"), now=T)
    cards = {c["slug"]: c for c in pane_data(Board(d))["cards"]}
    assert cards["a"]["stuck"] == "idle" and cards["a"]["last_activity"] > 10, cards["a"]
    assert cards["b"]["stuck"] == "idle"
