"""Selftest: the Scrum loop (Goal line, run goal, run review, run retro, SLE and work item age)."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import tempfile

from kanban.base import git
from kanban.cli import run
from kanban.flow import pane_data, resume
from kanban.metrics import flow_metrics, metrics_text
from kanban.model import Board

T0 = 1793491200  # 2026-11-01 00:00 UTC
CARD = '- **%s** (asked 2026-11-01) — user: "x". Size: small.%s\n'
SHIP = "- **%s** — v0.1.%d (2026-11-01): did %s. Story: `docs/superpowers/cards/%s.md`.\n"
RETRO = ("# S\n\n## Done\n\n- build — abc\n\n## Retro\n\n- Slowed us: x\n- Fix waves: 1\n- Open findings at ship: none\n"
         "- Blocked waits: 1\nLesson candidate: Run the targeted tests before the review starts\n\n## Release\n\nx\n")


def selftest_scrum():
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        _scrum(d)
    finally:
        shutil.rmtree(d)


def _scrum(d):
    for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
        git(d, *a)
    os.makedirs(os.path.join(d, ".claude"))
    with open(os.path.join(d, ".claude", "kanban.json"), "w", encoding="utf-8") as f:
        json.dump({"parallel": 1, "steps": False, "ready": [], "done": []}, f)

    def write(rel, body):
        os.makedirs(os.path.dirname(os.path.join(d, rel)) or d, exist_ok=True)
        with open(os.path.join(d, rel), "w", encoding="utf-8") as f:
            f.write(body)

    def commit(hours, files, msg="board"):
        for rel, body in files.items():
            write(rel, body)
        env = dict(os.environ, GIT_AUTHOR_DATE="%d +0000" % (T0 + hours * 3600), GIT_COMMITTER_DATE="%d +0000" % (T0 + hours * 3600))
        subprocess.run(["git", "-C", d, "add", "-A"], check=True, env=env)
        subprocess.run(["git", "-C", d, "commit", "-q", "--allow-empty", "-m", msg], check=True, env=env)

    def board(line="running", doing="", backlog="", blocked="", shipped=""):
        return ("# P\n\nBoard: %s\nGoal: A scrum loop for the board\n\n## Doing\n\n%s\n## Backlog\n\n%s\n## Blocked\n\n%s\n## Shipped\n\n%s\n"
                % (line, doing, backlog, blocked, shipped))

    def cap(*args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(list(args), d)
        return code, out.getvalue()

    # five cards, one hour each; the run starts between C3 and C4
    later = CARD % ("Misc chores", "") + CARD % ("Scrum review page", "")
    old = CARD % ("Old", " Waits on you: a key.")  # Blocked before the run began
    shipped = ""
    commit(0, {"backlog.md": board(backlog=later, blocked=old)})
    for i in range(1, 6):
        t = "C%d" % i
        if i == 4:
            commit(6.5, {"backlog.md": board(line="running (2026-11-01) — cards left: 2", shipped=shipped, backlog=later, blocked=old)}, "backlog.md: board runs 2 cards")
        commit(2 * i - 1, {"backlog.md": board(doing=CARD % (t, ""), shipped=shipped, backlog=later, blocked=old)})
        shipped = SHIP % (t, i, t, t.lower()) + shipped
        commit(2 * i, {"backlog.md": board(shipped=shipped, backlog=later, blocked=old), "docs/superpowers/cards/%s.md" % t.lower(): RETRO if i >= 4 else "# S\n"})
    commit(11, {"backlog.md": board(doing=CARD % ("A", " Phase: build."), blocked=old + CARD % ("B", " Waits on you: approve ship."), shipped=shipped, backlog=later)})

    # Goal line: read, never written; status and brief show it
    b = Board(d)
    assert b.goal == "A scrum loop for the board" and b.run_goal == "", (b.goal, b.run_goal)
    code, out = cap("status")
    assert code == 0 and "Goal: A scrum loop for the board" in out, out
    code, out = cap("brief", "a")
    assert code == 0 and "A scrum loop for the board" in out, out
    pane = pane_data(b)
    assert pane["goal"] == "A scrum loop for the board" and pane["run_goal"] == "", pane

    # metrics: SLE is the all-time p85 cycle time; A is in flight past it
    m = flow_metrics(d, 30, now=T0 + 14 * 3600)
    assert m["sle"]["n"] == 5 and m["sle"]["seconds"] == 3600 and not m["sle"]["few"], m["sle"]
    assert m["age"] == [{"title": "A", "column": "Doing", "seconds": 3 * 3600, "over": True}], m["age"]
    text = metrics_text(m)
    assert "85% of cards ship within 1.0 h" in text and "A: 3.0 h in Doing  ALERT: past the SLE" in text, text
    code, out = cap("metrics", "--json")
    assert code == 0 and {"sle", "age"} <= set(json.loads(out)), out

    # run review and run retro: read-only, scoped to the run
    before = open(os.path.join(d, "backlog.md"), encoding="utf-8").read()
    code, out = cap("run-review")
    assert code == 0, out
    assert "Run review (since 2026-11-01 06:30 UTC)" in out and "Product Goal: A scrum loop for the board" in out, out
    assert "C5 — v0.1.5: did C5" in out and "C4" in out and "C3" not in out, out
    assert "A: in Doing, Phase: build" in out and "B: Blocked, waits on you: approve ship" in out, out
    nots, still = out.split("Not shipped:")[1].split("Age alerts:")[0].split("Still blocked from before this run (1):")
    assert "Old" not in nots and "B: Blocked" in nots and "- Old: Blocked, waits on you: a key" in still, out
    assert "A: " in out.split("Age alerts")[1] and "past the SLE" in out, out
    proposal = out.split("Proposed Backlog order")[1]
    assert proposal.index("Scrum review page") < proposal.index("Misc chores"), out
    code, out = cap("run-retro")
    assert code == 0, out
    assert "Cards shipped this run: 2" in out and "Fix waves: 2 (in 2 of 2 cards)" in out and "Blocked waits: 2" in out, out
    assert "Run the targeted tests before the review starts" in out and out.count("Improvement ") == 2, out
    assert open(os.path.join(d, "backlog.md"), encoding="utf-8").read() == before, "run review and retro change nothing"
    assert git(d, "status", "--porcelain").stdout.strip() == "", git(d, "status", "--porcelain").stdout

    # run goal: resume --cards N --goal writes it in one commit; a goal-less --cards clears it
    code, out = cap("resume", "--cards", "2", "--goal", "Ship the  review page")
    assert code == 0 and "Run goal: Ship the review page." in out, out
    assert Board(d).run_goal == "Ship the review page" and Board(d).cards_left == 1 and Board(d).goal == "A scrum loop for the board"
    assert git(d, "status", "--porcelain").stdout.strip() == "" and git(d, "log", "-1", "--format=%s").stdout.strip() == "backlog.md: run goal"
    code, out = cap("status")
    assert "Run goal: Ship the review page" in out, out
    code, out = cap("run-review")
    assert "Run goal: Ship the review page" in out and "Shipped this run (0)" in out, out
    with contextlib.redirect_stdout(io.StringIO()):  # the web board's per-card Start passes no goal: the run goal stays
        resume(Board(d), False, cards=1)
    assert Board(d).run_goal == "Ship the review page"
    code, out = cap("resume", "--cards", "1")
    assert code == 0 and Board(d).run_goal == "" and "Run goal:" not in open(os.path.join(d, "backlog.md"), encoding="utf-8").read(), out
    assert cap("resume", "--cards", "1", "--goal", "")[0] == 64 and cap("resume", "--goal", "x")[0] == 64
