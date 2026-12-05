"""Selftest: the stuck check (heartbeat per in-flight card, board.py watch verdicts, pane data)."""

import contextlib
import io
import json
import os
import shutil
import tempfile

from kanban.base import git
from kanban.cli import run
from kanban.flow import pane_data
from kanban.hooks import hook
from kanban.model import Board
from kanban.watch import heartbeat, watch_rows

from .support import patch

T = 1793491200  # 2026-11-01 00:00 UTC
CARD = '- **%s** (asked 2026-11-01) — user: "x". Size: small. Phase: build.\n'


def selftest_watch():
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        _watch(d)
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
