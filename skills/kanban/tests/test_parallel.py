"""Selftest: parallel cards (hook, pause, pick, status, web, ship) on a shared board."""

import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import threading
import time
from datetime import date

from kanban.base import BoardError, HEADINGS, common_file, git, read_text, write_atomic
from kanban.cards import digest, notify_log
from kanban.cli import run
from kanban.flow import pane_data, shipped_all, shipped_entries
from kanban.hooks import drop_lead, hook, read_leads, write_lead
from kanban.metrics import flow_metrics
from kanban.model import Board, open_version, shipping_title
from kanban.moves import COLUMN_ARGS
from kanban.ship import _shipped_entry, ship_version
from kanban.steps import step_brief
from kanban.web import make_server
from .support import BOARD_PY, KANBAN_DIR


def selftest_parallel_hook():
    """Card identity of a call: the card:<slug> prefix, or a Bash cwd inside .claude/worktrees/<slug>; one card needs neither."""
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        pads = os.path.join(d, "docs", "superpowers", "scratchpads")
        os.makedirs(pads)

        def card(t, slug):
            return '- **Card %s** (asked 2026-01-01) \u2014 user: "x". Size: small. Scratchpad: `docs/superpowers/scratchpads/%s.md`.\n\n' % (t, slug)

        def setup(doing, blocked="", pad_for=None):
            with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
                f.write("# Project\n\nBoard: running\n\n## Doing\n\n" + doing + "## Backlog\n\n## Blocked\n\n" + blocked + "## Shipped\n\n")
            for name in os.listdir(pads):
                os.remove(os.path.join(pads, name))
            for slug in pad_for or []:
                with open(os.path.join(pads, slug + ".md"), "w", encoding="utf-8") as f:
                    f.write("# Scratchpad\n")
            drop_lead(d)

        def agent(desc, sid="s1"):
            return {"session_id": sid, "tool_input": {"description": desc}}

        def bash(cwd, sid="s1", cmd="ls"):
            return {"session_id": sid, "cwd": cwd, "tool_input": {"command": cmd}}

        def reason(call):
            out = hook(d, call)
            return out["hookSpecificOutput"].get("permissionDecisionReason") if out and "permissionDecision" in out["hookSpecificOutput"] else None

        # two cards in flight
        setup(card("A", "card-a") + card("B", "card-b"), pad_for=["card-a", "card-b"])
        assert reason(agent("card:card-a: implement")) is None
        r = reason(agent("implement"))
        assert r and "name the card: card:" in r and "card-a" in r and "card-b" in r, r
        assert reason(agent("other: tidy")) is None and reason(agent("intake: optimize")), "intake: names no card"
        assert reason(agent("card:card-b: x", "s2")) is None
        assert "owns the in-flight card" in reason(agent("card:card-b: x", "s1")), "A's session under B"
        assert reason(agent("card:card-a: x", "s2")) and "Card A" in reason(agent("card:card-a: x", "s2"))
        assert reason(agent("card:nobody: x")) and "name the card" in reason(agent("card:nobody: x"))
        for tool in ("SendMessage", "Workflow"):
            call = {"session_id": "s1", "tool_name": tool, "tool_input": {"message": "go", "description": "implement"}}
            assert "name the card" in reason(call), tool
        tree_b = os.path.join(d, ".claude", "worktrees", "card-b")
        tree_a = os.path.join(d, ".claude", "worktrees", "card-a")
        assert "Card B" in reason(bash(tree_b, "s1")), "Bash in card-b's worktree uses B's claim"
        assert reason(bash(os.path.join(tree_b, "src"), "s2")) is None
        assert reason(bash(tree_a, "s1")) is None
        assert reason(bash(d, "s1")) is None and reason({"session_id": "s1", "tool_input": {"command": "ls"}}) is None, "no cwd: as before"
        s = {"session_id": "s1", "tool_input": {"description": "card:card-a: x", "message": "m"}}
        assert reason(s) is None
        two = {"session_id": "s1", "tool_name": "SendMessage", "tool_input": {"message": "card:card-a: x", "summary": "card:card-b: y"}}
        assert "names two cards: card-a, card-b" in reason(two), reason(two)
        assert reason(bash(tree_a, "s2", "python3 skills/kanban/board.py resume")) is None, "board.py is never claim-checked"
        assert "owns the in-flight card" in reason(bash(tree_a, "s2", "git status")), "N>=2: s2 in A's worktree is checked against A's claim"
        # a cwd never names a dispatch's card
        assert "name the card" in reason({"session_id": "s1", "cwd": tree_a, "tool_input": {"description": "implement"}})

        # one card lacking its scratchpad stops only that card
        setup(card("A", "card-a") + card("B", "card-b"), pad_for=["card-a"])
        assert reason(agent("card:card-a: x")) is None
        r = reason(agent("card:card-b: x"))
        assert r and "without a scratchpad" in r and "Card B" in r, r
        assert Board(d).pad_reason("card-a") == "" and "Card B" in Board(d).pad_reason("card-b") and "Card B" in Board(d).pad_reason()

        # one card Blocked: its slug is not in flight, so only calls naming it fall back to the count rule
        setup(card("A", "card-a") + card("B", "card-b"), blocked=card("C", "card-c"), pad_for=["card-a", "card-b", "card-c"])
        assert reason(agent("card:card-a: x")) is None and reason(agent("card:card-b: x", "s2")) is None
        assert "name the card" in reason(agent("card:card-c: x"))

        # N=1: Bash is never claim-checked, even from inside the worktree
        setup(card("A", "card-a"), pad_for=["card-a"])
        assert reason(agent("card:card-a: x", "s1")) is None
        tree_a = os.path.join(d, ".claude", "worktrees", "card-a")
        assert reason(bash(tree_a, "s2", "git status")) is None
        assert reason(bash(tree_a, "s2", "python3 skills/kanban/board.py resume")) is None
        assert "owns the in-flight card" in reason(agent("card:card-a: x", "s2")), "N=2 and N=1: the dispatch is still refused"
        # one card in flight: no prefix needed, same text as before
        setup(card("A", "card-a"), pad_for=["card-a"])
        assert reason(agent("implement")) is None and reason(agent("card:card-a: implement")) is None
        assert "owns the in-flight card" in reason(agent("implement", "s9"))
        setup(card("A", "card-a"))
        r = reason(agent("implement"))
        assert r and "is in Doing without a scratchpad" in r and "name the card" not in r, r

        # gate: no slug lists every card, a slug only that card
        setup(card("A", "card-a") + card("B", "card-b"), pad_for=["card-a"])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(["gate"], d)
        assert code == 1 and "card-a: Go on." in out.getvalue() and "card-b:" in out.getvalue() and "Card B" in out.getvalue(), out.getvalue()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(["gate", "card-a"], d)
        assert code == 0 and "Go on." in out.getvalue() and "Card B" not in out.getvalue() and "card-b" not in out.getvalue(), out.getvalue()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(["gate", "card-b"], d)
        assert code == 1 and "Card B" in out.getvalue() and "Go on." not in out.getvalue(), out.getvalue()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(["gate", "nobody"], d)
        assert code == 1 and "no card in flight with the slug nobody (in flight: card-a, card-b)" in out.getvalue(), out.getvalue()

        # step_brief carries slug, worktree and branch
        setup(card("A", "card-a"), pad_for=["card-a"])
        text = step_brief(d, "card-a", "plan")
        assert "Card slug: card-a" in text and os.path.join(d, ".claude", "worktrees", "card-a") in text and "Branch:" in text, text
    finally:
        shutil.rmtree(d, ignore_errors=True)


def selftest_parallel_pause():
    """pause, pause now, verify and resume with N cards: a list of cards in the Board line, per-card resume, per-card verify."""
    import io, contextlib, shutil
    dirs = []

    def repo(n, doing):
        d = os.path.realpath(tempfile.mkdtemp())
        dirs.append(d)
        git(d, "init", "-q", "-b", "main")
        git(d, "config", "user.email", "t@example.com")
        git(d, "config", "user.name", "t")
        git(d, "config", "commit.gpgsign", "false")
        pad = "# Scratchpad\n\n" + "\n\n".join("## %s\n%s" % (h, "Task 3" if h == "Next action" else "none") for h in HEADINGS) + "\n"
        cards = "".join('- **%s** (asked 2026-01-01) \u2014 user: "x". Size: small. Scratchpad: `docs/superpowers/scratchpads/%s.md`.\n' % (t, t.lower().replace(" ", "-"))
                        for t in doing)
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# P\n\nBoard: running\n\n## Doing\n\n%s\n## Backlog\n\n## Blocked\n\n## Shipped\n" % cards)
        os.makedirs(os.path.join(d, ".claude"))
        with open(os.path.join(d, ".claude", "kanban.json"), "w", encoding="utf-8") as f:
            json.dump({"parallel": n}, f)
        os.makedirs(os.path.join(d, "docs/superpowers/scratchpads"))
        for t in doing:
            with open(os.path.join(d, "docs/superpowers/scratchpads/%s.md" % t.lower().replace(" ", "-")), "w", encoding="utf-8") as f:
                f.write(pad)
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        return d

    def cap(args, r):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(list(args), r)
        return code, out.getvalue()

    def denied(d, slug, sid="s1"):
        out = hook(d, {"session_id": sid, "tool_input": {"description": "card:%s: x" % slug}})
        return bool(out and out["hookSpecificOutput"].get("permissionDecision") == "deny")

    try:
        # N=1: texts as before
        d = repo(1, ["Card A"])
        assert cap(["pause"], d) == (0, 'Pausing after "Card A". No new card starts.\n')
        assert 'Board: pausing' in open(os.path.join(d, "backlog.md"), encoding="utf-8").read() and 'after "Card A"' in Board(d).line
        assert Board(d).paused_cards == ["Card A"] and Board(d).last_card == "Card A"
        assert cap(["pause"], d) == (0, 'Already pausing after "Card A".\n')
        assert "Go on." in cap(["gate", "card-a"], d)[1] and "pausing: finish this card" in cap(["gate", "card-a"], d)[1], "a pausing board tells the card in flight to finish"
        assert cap(["resume"], d) == (0, 'Running. Resume "Card A" from docs/superpowers/scratchpads/card-a.md.\n') and Board(d).state == "running"
        assert cap(["pause", "now"], d) == (0, 'Paused. "Card A" is in Doing: follow "Pause now" in SKILL.md.\n')
        assert cap(["verify"], d) == (0, "Nothing would be lost.\n")
        assert cap(["resume", "card-a"], d)[0] == 0 and Board(d).state == "running", "resume <slug> at N=1 resumes the card"
        d = repo(1, [])
        assert cap(["pause"], d) == (0, "Paused.\n") and cap(["pause"], d) == (0, "Already paused since %s.\n" % date.today().isoformat())
        assert cap(["resume"], d) == (0, "Running.\n") and cap(["resume"], d) == (0, "Already running.\n")

        # old-form line parses; empty Doing + pausing line ends at once
        d = repo(2, [])
        b = Board(d)
        b.set('pausing (2026-01-01) \u2014 after "X"', "t")
        assert Board(d).paused_cards == ["X"] and Board(d).pausing_over() and "no longer in flight" in Board(d).stop_reason()
        assert cap(["pick"], d)[0] == 1 and Board(d).state == "paused", "stale pausing line: paused at once"

        # N=2, two cards
        d = repo(2, ["Card A", "Card B"])
        code, out = cap(["pause"], d)
        assert code == 0 and out == 'Pausing after "Card A", "Card B". No new card starts.\n', out
        assert Board(d).paused_cards == ["Card A", "Card B"] and 'after in-flight cards: "Card A", "Card B"' in Board(d).line
        assert Board(d).stop_reason() == "" and cap(["pause"], d)[1].startswith("Already pausing")
        assert not git(d, "status", "--porcelain").stdout.strip(), "the line is committed"
        # A leaves Doing: still pausing; B leaves: over
        full = open(os.path.join(d, "backlog.md"), encoding="utf-8").read()
        line_a = next(l for l in full.split("\n") if l.startswith("- **Card A**"))
        line_b = next(l for l in full.split("\n") if l.startswith("- **Card B**"))
        write_text = lambda t: open(os.path.join(d, "backlog.md"), "w", encoding="utf-8").write(t)
        write_text(full.replace(line_a + "\n", ""))
        assert Board(d).state == "pausing" and not Board(d).pausing_over() and Board(d).stop_reason() == "", "B is still in flight"
        write_text(full.replace(line_a + "\n", "").replace(line_b + "\n", ""))
        assert Board(d).pausing_over() and "no longer in flight" in Board(d).stop_reason()
        # Blocked on A: B's claim and the pause state are untouched
        write_text(full.replace(line_a + "\n", "").replace("## Blocked\n", "## Blocked\n\n" + line_a + "\n"))
        write_lead(d, "Card B", "sb")
        assert Board(d).state == "pausing" and Board(d).paused_cards == ["Card A", "Card B"] and sorted(read_leads(d)) == ["card-b"]
        write_text(full)
        drop_lead(d)
        assert cap(["resume"], d)[1].startswith("Running. Resume \"Card A\"") and Board(d).state == "running", "resume clears pausing"

        # pause now: every card denied, resume card-a lets only A go
        assert cap(["pause", "now"], d)[1] == ('Paused. "Card A" is in Doing: follow "Pause now" in SKILL.md.'
                                               ' "Card B" is in Doing: follow "Pause now" in SKILL.md.\n')
        assert denied(d, "card-a") and denied(d, "card-b")
        assert cap(["pause", "now"], d)[1].startswith("Already paused")
        code, out = cap(["verify"], d)
        assert code == 0 and out.count("\n") == 2 and out.startswith("card-a: claim no, worktree none, branch none, scratchpad docs/superpowers/scratchpads/card-a.md"), out
        code, out = cap(["resume", "card-a"], d)
        assert code == 0 and 'Resume "Card A"' in out and 'Still paused: "Card B"' in out, out
        assert Board(d).state == "paused" and Board(d).paused_cards == ["Card B"] and 'cards: "Card B"' in Board(d).line
        assert not denied(d, "card-a") and denied(d, "card-b") and "paused" in Board(d).stop_reason("card-b") and Board(d).stop_reason("card-a") == ""
        assert cap(["pick"], d)[0] == 1, "no pick while any card is paused"
        line_before = Board(d).line
        code, out = cap(["pause"], d)
        assert code == 0 and out.startswith("Already paused") and "Card B" in out and Board(d).line == line_before, out
        assert Board(d).state == "paused" and denied(d, "card-b"), "a plain pause must not un-pause the cards still held"
        push = lambda slug: hook(d, {"session_id": "s1", "cwd": os.path.join(d, ".claude", "worktrees", slug),
                                     "tool_input": {"command": "git push", "description": "card:%s: push" % slug}})
        assert push("card-a") is None, "a resumed card's push passes while another stays paused"
        assert push("card-b")["hookSpecificOutput"].get("permissionDecision") == "deny"
        assert cap(["resume", "nobody"], d)[0] == 1 and Board(d).paused_cards == ["Card B"]
        code, out = cap(["gate", "card-a"], d)
        assert code == 0 and "Go on." in out, out
        assert cap(["gate", "card-b"], d)[0] == 1
        code, out = cap(["resume", "card-b"], d)
        assert code == 0 and Board(d).state == "running" and not denied(d, "card-b") and "Still" not in out, out
        # verify: a missing worktree is named on that card's line only
        write_text(open(os.path.join(d, "backlog.md"), encoding="utf-8").read().replace(
            "Scratchpad: `docs/superpowers/scratchpads/card-b.md`.", "Scratchpad: `docs/superpowers/scratchpads/card-b.md`. Branch: gone."))
        out = cap(["verify"], d)[1].split("\n")
        assert "worktree none" in out[0] and "worktree missing, branch gone" in out[1], out
        assert cap(["resume"], d)[0] in (0, 1)
    finally:
        for d in dirs:
            shutil.rmtree(d, ignore_errors=True)


def selftest_parallel_recall():
    """After a compaction the lead gets one short line per in-flight card, not the first card's whole scratchpad."""
    from kanban.flow import recall
    d = tempfile.mkdtemp()
    try:
        card = "- **%s** (asked 2026-01-01) \u2014 user: \"x\". Size: small. Phase: %s. Branch: feat/%s. Scratchpad: `docs/%s.md`.\n"
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# P\n\nBoard: running\n\n## Doing\n\n" + card % ("One", "build", "one", "one") + "\n## Ready for review\n\n"
                    + card % ("Two", "review", "two", "two") + "\n## QA\n\n" + card % ("Three", "qa", "three", "three") + "\n## Backlog\n\n## Blocked\n\n## Shipped\n")
        os.makedirs(os.path.join(d, "docs"))
        for name in ("one", "two"):  # Three's scratchpad is missing
            with open(os.path.join(d, "docs", name + ".md"), "w", encoding="utf-8") as f:
                f.write("# Scratchpad\n\n## Next action\n\nDo the %s thing.\n\n## Notes\n\n%s\n" % (name, "long " * 3000))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            recall(Board(d))
        said = json.loads(out.getvalue())["hookSpecificOutput"]["additionalContext"]
        rows = [l for l in said.split("\n") if l.startswith("- ")]
        assert len(rows) == 3 and len(said) < 1200, (len(said), said[:400])
        for row, want in zip(rows, (("One", "slug one", "Doing", "Phase: build", "Do the one thing.", "docs/one.md"),
                                    ("Two", "slug two", "Ready for review", "Phase: review", "Do the two thing.", "docs/two.md"), ("Three", "QA", "no scratchpad yet"))):
            assert all(w in row for w in want), (row, want)
    finally:
        shutil.rmtree(d)


def selftest_parallel_pick():
    """pick fills up to N in-flight cards under the board lock; the S2 refusal applies only above N."""
    import io, contextlib, shutil, subprocess
    dirs = []

    def card(title, slug):
        return ('- **%s** (asked 2026-01-01) — user: "x". Size: small. Scratchpad: `docs/superpowers/scratchpads/%s.md`.\n' % (title, slug))

    def repo(n, doing=(), backlog=(), pads=None):
        d = os.path.realpath(tempfile.mkdtemp())
        dirs.append(d)
        git(d, "init", "-q", "-b", "main")
        git(d, "config", "user.email", "t@example.com")
        git(d, "config", "user.name", "t")
        git(d, "config", "commit.gpgsign", "false")
        text = "# P\n\nBoard: running\n\n## Doing\n\n%s\n## Backlog\n\n%s\n## Blocked\n\n## Shipped\n" % (
            "".join(card(t, t.lower()) for t in doing), "".join(card(t, t.lower()) for t in backlog))
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(text)
        os.makedirs(os.path.join(d, ".claude"))
        with open(os.path.join(d, ".claude", "kanban.json"), "w", encoding="utf-8") as f:
            json.dump({"parallel": n}, f)
        for name, body in (pads or {}).items():
            os.makedirs(os.path.join(d, "docs/superpowers/scratchpads"), exist_ok=True)
            with open(os.path.join(d, "docs/superpowers/scratchpads/%s.md" % name), "w", encoding="utf-8") as f:
                f.write(body)
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        return d

    def cap(args, r):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(list(args), r)
        return code, out.getvalue()

    def titles(d, sec):
        return [c.title for c in Board(d).cards(sec)]

    try:
        # N=1: the first pick takes the head and prints today's line; the second prints the card in flight
        d = repo(1, backlog=("A", "B"))
        assert cap(["pick"], d) == (0, 'Next: "A"\n')
        assert titles(d, "Doing") == ["A"] and titles(d, "Backlog") == ["B"]
        assert cap(["pick"], d) == (0, 'Doing: "A"\n') and titles(d, "Backlog") == ["B"]
        assert not git(d, "status", "--porcelain").stdout.strip(), "the pick is committed"
        # N=2, 3 in Backlog
        d = repo(2, backlog=("A", "B", "C"))
        assert cap(["pick"], d) == (0, 'Next: "A"\nNext: "B"\n')
        assert titles(d, "Doing") == ["B", "A"] or titles(d, "Doing") == ["A", "B"]
        assert titles(d, "Backlog") == ["C"]
        assert cap(["pick"], d) == (0, 'Doing: "%s"\nDoing: "%s"\n' % tuple(titles(d, "Doing")))
        assert titles(d, "Backlog") == ["C"]
        # N=2 with one in flight: exactly one more
        d = repo(2, doing=("A",), backlog=("B", "C"))
        assert cap(["pick"], d) == (0, 'Next: "B"\n') and sorted(titles(d, "Doing")) == ["A", "B"] and titles(d, "Backlog") == ["C"]
        # a head Blocked in its scratchpad is skipped; HOLD too
        d = repo(1, backlog=("A", "B"), pads={"a": "# a\n\n## Step\n\nblocked: waits on you\n\n## Ledger\n"})
        assert cap(["pick"], d) == (0, 'Next: "B"\nskipped "A": its scratchpad says blocked\n') and titles(d, "Backlog") == ["A"]
        d = repo(1, backlog=("A", "B"), pads={"a": "# a\n\n## Blocked\n\nold note\n\n## Step\n\nbuild\n"})
        assert cap(["pick"], d) == (0, 'Next: "A"\n'), "a stale Blocked section is not the marker"
        d = repo(2, backlog=("A",), pads={"a": "# a\n\n## Step\n\nblocked on a credential\n"})
        assert cap(["pick"], d) == (1, 'skipped "A": its scratchpad says blocked\nNothing to pick: Backlog is empty or on HOLD.\n')
        d = repo(1, backlog=("A",), pads={"a": "# a\n\n## Step\n\nblocked\n"})
        with open(os.path.join(d, "backlog.md"), encoding="utf-8") as f:
            text = f.read().replace("a.md`.\n", "a.md`.\n  Approved (you, 2026-11-28): spec\n", 1)
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(text)
        git(d, "commit", "-qam", "approved")
        assert cap(["pick"], d) == (0, 'Next: "A"\n'), "an approved card is picked despite the note"
        # After: <slug or title> waits until that card is in Shipped
        def after(d, title, dep, shipped=""):
            with open(os.path.join(d, "backlog.md"), encoding="utf-8") as f:
                text = f.read().replace("%s.md`." % title.lower(), "%s.md`. After: %s." % (title.lower(), dep), 1).replace("## Shipped\n", "## Shipped\n\n" + shipped, 1)
            with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
                f.write(text)
            git(d, "commit", "-qam", "after")
        d = repo(1, backlog=("A", "B"))
        after(d, "A", "`Some Feature`")
        assert cap(["pick"], d) == (0, 'Next: "B"\nskipped "A": waits on "Some Feature" to ship\n') and titles(d, "Backlog") == ["A"]
        d = repo(1, backlog=("A",))
        after(d, "A", "feat-x")
        assert cap(["pick"], d) == (1, 'skipped "A": waits on "feat-x" to ship\nNothing to pick: Backlog is empty or on HOLD.\n')
        story = "- **Some Feature** — v1.2.0 (2026-11-28): x. Story: `docs/superpowers/cards/feat-x.md`.\n"
        for dep in ("feat-x", "`Some Feature`", "`some feature`"):
            d = repo(1, backlog=("A", "B"))
            after(d, "A", dep, story)
            assert cap(["pick"], d) == (0, 'Next: "A"\n'), dep
        # a too-big plan is split at sizing: add --after chains the slices, and pick works them in order
        def ship(d, title):
            with open(os.path.join(d, "backlog.md"), encoding="utf-8") as f:
                kept = [l for l in f.read().split("\n") if not l.startswith("- **%s** " % title)]
            text = "\n".join(kept).replace("## Shipped\n", "## Shipped\n\n- **%s** \u2014 v1.0.0 (2026-11-28): x. Story: `docs/superpowers/cards/%s.md`.\n" % (title, title.lower()), 1)
            with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
                f.write(text)
            git(d, "commit", "-qam", "ship " + title)
        d = repo(1, doing=("Big Plan",))
        assert cap(["add", "slice", "two", "--title", "Big Plan 2", "--after", "Big Plan"], d) == (0, 'Added: Big Plan 2.\n')
        assert cap(["add", "slice", "three", "--after", "big-plan-2", "--title", "Big Plan 3"], d)[0] == 0
        text = open(os.path.join(d, "backlog.md"), encoding="utf-8").read()
        assert "After: `Big Plan`." in text and "After: `Big Plan 2`." in text, "a slug resolves to the card's title"
        assert cap(["add", "x", "--follow-up", "Big Plan", "--after", "Big Plan"], d)[0] == 1
        assert cap(["add", "x", "--title", "Orphan", "--after", "No Such Card"], d) == (1, 'ERROR: --after names no card on the board or in Shipped: "No Such Card".\n')
        assert titles(d, "Backlog") == ["Big Plan 2", "Big Plan 3"], "the orphan is not added"
        ship(d, "Big Plan")
        assert cap(["pick"], d) == (0, 'Next: "Big Plan 2"\n')
        assert titles(d, "Backlog") == ["Big Plan 3"]
        ship(d, "Big Plan 2")
        assert cap(["pick"], d) == (0, 'Next: "Big Plan 3"\n')
        # a failed commit puts backlog.md back
        d = repo(1, backlog=("A",))
        before = open(os.path.join(d, "backlog.md"), "rb").read()
        os.makedirs(os.path.join(d, ".git", "hooks"), exist_ok=True)
        hook = os.path.join(d, ".git", "hooks", "pre-commit")
        with open(hook, "w") as f:
            f.write("#!/bin/sh\nexit 1\n")
        os.chmod(hook, 0o755)
        try:
            cap(["pick"], d)
            failed = False
        except BoardError:
            failed = True
        assert failed and open(os.path.join(d, "backlog.md"), "rb").read() == before, "pick restored backlog.md"
        # pausing: nothing new is picked
        d = repo(2, doing=("A",), backlog=("B",))
        with open(os.path.join(d, "backlog.md"), encoding="utf-8") as f:
            text = f.read().replace("Board: running", 'Board: pausing (2026-01-01) — after "A"')
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(text)
        assert cap(["pick"], d) == (0, 'Doing: "A"\n') and titles(d, "Backlog") == ["B"]
        # two processes pick at once, N=2, 2 cards: each taken once
        d = repo(2, backlog=("A", "B"))
        script = BOARD_PY
        procs = [subprocess.Popen([sys.executable, script, "pick"], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                 for _ in range(2)]
        outs = [p.communicate(timeout=60)[0] for p in procs]
        lines = [l for o in outs for l in o.splitlines() if l.startswith("Next:")]
        assert sorted(lines) == ['Next: "A"', 'Next: "B"'], outs
        assert sorted(titles(d, "Doing")) == ["A", "B"] and titles(d, "Backlog") == [], "no card taken twice"
    finally:
        for x in dirs:
            shutil.rmtree(x, ignore_errors=True)


def selftest_parallel_status():
    """status and pane_data list every in-flight card; N=1 output keeps its shape."""
    import io, contextlib, shutil
    dirs = []

    def repo(n, cols):
        d = os.path.realpath(tempfile.mkdtemp())
        dirs.append(d)
        git(d, "init", "-q", "-b", "main")
        git(d, "config", "user.email", "t@example.com")
        git(d, "config", "user.name", "t")
        git(d, "config", "commit.gpgsign", "false")
        pad = "# Scratchpad\n\n" + "\n\n".join("## %s\n%s" % (h, "Task 3" if h == "Next action" else "none") for h in HEADINGS) + "\n"
        body = ""
        for sec in ("Doing", "Ready for review", "QA"):
            body += "## %s\n\n" % sec + "".join(
                '- **%s** (asked 2026-01-01) \u2014 user: "x". Size: small. Scratchpad: `docs/superpowers/scratchpads/%s.md`.\n' % (t, t.lower().replace(" ", "-"))
                for t in cols.get(sec, ())) + "\n"
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# P\n\nBoard: running\n\n%s## Backlog\n\n## Blocked\n\n## Shipped\n" % body)
        os.makedirs(os.path.join(d, ".claude"))
        with open(os.path.join(d, ".claude", "kanban.json"), "w", encoding="utf-8") as f:
            json.dump({"parallel": n}, f)
        os.makedirs(os.path.join(d, "docs/superpowers/scratchpads"))
        for ts in cols.values():
            for t in ts:
                with open(os.path.join(d, "docs/superpowers/scratchpads/%s.md" % t.lower().replace(" ", "-")), "w", encoding="utf-8") as f:
                    f.write(pad)
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        return d

    def status_out(d):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            run(["status"], d)
        return out.getvalue()

    try:
        d = repo(1, {"Doing": ["Card A"]})
        out = status_out(d)
        assert "In flight: 1/1 (Doing)" in out and "WARNING" not in out, out
        p = pane_data(Board(d))
        assert p["doing"]["title"] == "Card A" and [c["title"] for c in p["cards"]] == ["Card A"], p["cards"]
        assert p["cards"][0]["column"] == "Doing" and {k: v for k, v in p["cards"][0].items() if k != "column"} == p["doing"]
        d = repo(1, {})
        p = pane_data(Board(d))
        assert p["cards"] == [] and not p["doing"]
        d = repo(2, {"Doing": ["Card A"], "QA": ["Card B"]})
        out = status_out(d)
        assert "In flight: 2/2" in out and "WARNING" not in out, out
        assert "Card A" in out.split("In flight:")[1] and "Card B" in out.split("In flight:")[1], out
        assert [(c["title"], c["column"]) for c in pane_data(Board(d))["cards"]] == [("Card A", "Doing"), ("Card B", "QA")]
        assert pane_data(Board(d))["column"] == "Doing"
        assert "WARNING: more than one card in flight" in status_out(repo(1, {"Doing": ["Card A", "Card B"]}))
        assert "WARNING: more than one card in flight" in status_out(repo(2, {"Doing": ["A", "B"], "QA": ["C"]}))
        d = repo(2, {"Doing": ["Card A"], "QA": ["Card B"]})
        for line in ("Board: paused since 2026-01-01", 'Board: pausing after "Card A"'):
            with open(os.path.join(d, "backlog.md"), encoding="utf-8") as f:
                t = re.sub(r"Board: .*", line, f.read(), count=1)
            with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
                f.write(t)
            out = status_out(d)
            assert line.replace("Board: ", "Board: ").split(" since")[0].upper().split()[0] in out.upper() and "Card B" in out.split("In flight:")[1], out
            assert len(pane_data(Board(d))["cards"]) == 2
    finally:
        for x in dirs:
            shutil.rmtree(x, ignore_errors=True)


def selftest_parallel_run_n():
    """resume --cards N: pick starts exactly N cards (in-flight ones count), then the board pauses; /api/start with a slug runs only that card."""
    import io, contextlib, shutil, urllib.error, urllib.request
    dirs = []

    def repo(n, backlog=("A", "B", "C"), doing=(), line="running", extra=""):
        d = os.path.realpath(tempfile.mkdtemp())
        dirs.append(d)
        for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
            git(d, *a)
        card = lambda t: '- **%s** (asked 2026-01-01) \u2014 user: "x". Size: small.%s\n' % (t, extra if t == "H" else "")
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# P\n\nBoard: %s\n\n## Doing\n\n%s\n## Backlog\n\n%s\n## Blocked\n\n## Shipped\n" % (line, "".join(map(card, doing)), "".join(map(card, backlog))))
        os.makedirs(os.path.join(d, ".claude"))
        with open(os.path.join(d, ".claude", "kanban.json"), "w", encoding="utf-8") as f:
            json.dump({"parallel": n, "steps": False, "ready": [], "done": []}, f)
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        return d

    def cap(args, r):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(list(args), r)
        return code, out.getvalue()

    def titles(d, sec):
        return [c.title for c in Board(d).cards(sec)]

    def ask(d, body):
        srv, tok = make_server(d, False)
        threading.Thread(target=srv.serve_forever, args=(0.05,), daemon=True).start()
        try:
            req = urllib.request.Request("http://127.0.0.1:%d/api/start" % srv.server_address[1], data=json.dumps(body).encode(), headers={"X-Token": tok})
            with urllib.request.urlopen(req) as r:
                return json.loads(r.read())
        finally:
            srv.shutdown()
            srv.server_close()

    def ship(d, title):  # the card leaves Doing and lands in Shipped, as ship does
        with open(os.path.join(d, "backlog.md"), encoding="utf-8") as f:
            text = f.read()
        text = re.sub(r"- \*\*%s\*\*[^\n]*\n" % title, "", text, count=1).replace("## Shipped\n", "## Shipped\n\n- **%s** \u2014 v1.0.0 (2026-01-01): done.\n" % title)
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(text)

    try:
        # resume --cards 2: two picks, then the board pauses and pick refuses
        d = repo(1)
        n = int(git(d, "rev-list", "--count", "HEAD").stdout)
        assert cap(["resume", "--cards", "2"], d) == (0, "Running. Runs 2 more cards, then pauses.\n")
        assert int(git(d, "rev-list", "--count", "HEAD").stdout) == n + 1 and git(d, "log", "-1", "--format=%s").stdout.strip() == "backlog.md: board runs 2 cards", "a run starts in one commit"
        assert Board(d).state == "running" and Board(d).cards_left == 2
        assert cap(["pick"], d) == (0, 'Next: "A"\n') and Board(d).cards_left == 1, "N=1: A took one off the budget"
        ship(d, "A")
        assert cap(["pick"], d) == (0, 'Next: "B"\n') and Board(d).state == "running" and Board(d).cards_left == 0, "the budget is spent: B works, the board still reads running"
        assert cap(["pick"], d) == (0, 'Doing: "B"\n') and titles(d, "Backlog") == ["C"], "a spent budget starts nothing more"
        assert Board(d).stop_reason() == "", "B is still in flight"
        ship(d, "B")
        code, out = cap(["pick"], d)
        assert code == 1 and out.startswith("Paused:") and Board(d).state == "paused" and titles(d, "Backlog") == ["C"], out
        # parallel 3: both start in one pick; in-flight cards count toward N
        d = repo(3, doing=("X",))
        assert cap(["resume", "--cards", "2"], d)[0] == 0 and Board(d).cards_left == 1, "X counts: one more card"
        assert cap(["pick"], d)[0] == 0 and sorted(titles(d, "Doing")) == ["A", "X"] and Board(d).state == "running" and Board(d).cards_left == 0 and titles(d, "Backlog") == ["B", "C"]
        d = repo(3, doing=("X", "Y"))
        assert cap(["resume", "--cards", "2"], d)[0] == 0 and Board(d).state == "running" and Board(d).cards_left == 0, "N already in flight: no more cards start"
        assert cap(["pick"], d)[0] == 0 and sorted(titles(d, "Doing")) == ["X", "Y"]
        # usage errors, and a paused board with a gap still refuses
        for bad in (["0"], ["-1"], ["x"], []):
            assert cap(["resume", "--cards"] + bad, d)[0] != 0, bad
        d = repo(1, doing=("X",), line="paused (2026-01-01)")
        assert cap(["resume", "--cards", "2"], d)[0] == 1 and Board(d).state == "paused", "a gap refuses; the budget is not set"
        # plain resume and pick: no budget
        d = repo(3)
        assert cap(["pick"], d)[0] == 0 and Board(d).cards_left is None and Board(d).state == "running" and len(titles(d, "Doing")) == 3
        # /api/start with a slug: runs only that card, from every board state
        for line in ("running", "paused (2026-01-01)", 'pausing (2026-01-01) \u2014 after "Z"'):
            d = repo(2, line=line)
            r = ask(d, {"slug": "b"})
            assert r["ok"] is True and r["state"] == "running", (line, r)
            assert titles(d, "Backlog")[0] == "B" and Board(d).cards_left == 1, line
            assert cap(["pick"], d)[0] == 0 and titles(d, "Doing") == ["B"] and Board(d).state == "running" and Board(d).cards_left == 0, line
            assert cap(["pause"], d)[0] == 0 and Board(d).state == "pausing", "only pause writes pausing: " + line
            assert cap(["resume", "--cards", "1"], d)[0] == 0 and Board(d).cards_left == 0, "resume while B works: B is the one card"
            assert cap(["pick"], d)[0] == 0 and titles(d, "Backlog") == ["A", "C"], "spent budget does not pick A: " + line
        d = repo(2, line="running (2026-01-01) \u2014 cards left: 0")  # a spent run, nothing in flight: the header shows Start
        r = ask(d, {})
        assert r["ok"] is True and Board(d).state == "running" and Board(d).cards_left is None, ("Start lifts a spent budget", r)
        d = repo(2, doing=("X",))
        r = ask(d, {"slug": "b"})
        assert r["ok"] is True and Board(d).cards_left == 1 and titles(d, "Backlog")[0] == "B", "idle slot at N=2: X counts, B takes the last"
        d = repo(1, doing=("X",))
        r = ask(d, {"slug": "b"})
        assert r["ok"] is False and r["message"] == "A card is in Doing: start this card when it ships.", ("running at the limit", r)
        d = repo(1, doing=("X",), line="paused (2026-01-01)")
        r = ask(d, {"slug": "b"})
        assert r["ok"] is False and r["message"] == "A card is in Doing: use Resume to continue it.", ("paused with a card in flight", r)
        # refusals: unknown slug, HOLD, After:
        d = repo(1, backlog=("A", "H"), extra=" HOLD: later.")
        for slug, word in (("nope", ""), ("h", "Release")):
            r = ask(d, {"slug": slug})
            assert r["ok"] is False and word in r["message"] and Board(d).cards_left is None and titles(d, "Backlog") == ["A", "H"], (slug, r)
        d = repo(1, backlog=("A", "H"), extra=" After: nothing-yet.")
        r = ask(d, {"slug": "h"})
        assert r["ok"] is False and "nothing-yet" in r["message"] and titles(d, "Backlog") == ["A", "H"], r
        d = repo(1, backlog=("A", "H"), extra=" Scratchpad: `h.md`.")  # its scratchpad says blocked: pick would skip it
        with open(os.path.join(d, "h.md"), "w", encoding="utf-8") as f:
            f.write("# P\n\n## Step\nblocked on the user\n")
        git(d, "add", "-A")
        git(d, "commit", "-qm", "pad")
        r = ask(d, {"slug": "h"})
        assert r["ok"] is False and "blocked" in r["message"] and titles(d, "Backlog") == ["A", "H"] and Board(d).cards_left is None, r
        # no slug: the whole-board Start is unchanged
        d = repo(1)
        assert ask(d, {})["ok"] is True and Board(d).cards_left is None and titles(d, "Backlog")[0] == "A"
        # the rule: every Backlog card not on HOLD shows Start, whatever the board state; the server says why it can't start
        with open(os.path.join(KANBAN_DIR, "web", "board.js"), encoding="utf-8") as f:
            js = f.read()
        assert ('if (!c.hold) {' in js and 'var go = button("Start"' in js
                and 'act(row, "/api/start", { slug: c.slug })' in js and '"Start only " + c.title' in js), "per-card Start button"
        # the real backlog (HOLD cards, old files): resume --cards 2 never puts more than 2 in flight
        src = os.path.dirname(os.path.dirname(KANBAN_DIR))
        if os.path.isfile(os.path.join(src, "backlog.md")):
            d = repo(2, backlog=())
            shutil.copy(os.path.join(src, "backlog.md"), os.path.join(d, "backlog.md"))
            git(d, "add", "-A")
            git(d, "commit", "-qm", "real")
            was = len(Board(d).inflight_all())
            assert cap(["resume", "--cards", "2"], d)[0] in (0, 1)
            cap(["pick"], d)
            assert len(Board(d).inflight_all()) <= max(2, was)
    finally:
        for x in dirs:
            shutil.rmtree(x, ignore_errors=True)


def selftest_parallel_web():
    """The web board at N=1 and N=2: pane cards and limit on /api/board, /api/start follows the limit, the page maps columns."""
    import shutil, urllib.error, urllib.request
    dirs = []

    def repo(n, state, cols):
        d = os.path.realpath(tempfile.mkdtemp())
        dirs.append(d)
        for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
            git(d, *a)
        body = "".join("## %s\n\n" % sec + "".join('- **%s** (asked 2026-01-01) \u2014 user: "x". Size: small.\n' % t for t in cols.get(sec, ())) + "\n"
                       for sec in ("Doing", "Ready for review", "QA"))
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# P\n\nBoard: %s\n\n%s## Backlog\n\n- **Next** (asked 2026-01-01) \u2014 user: \"y\". Size: small.\n\n## Blocked\n\n## Shipped\n" % (state, body))
        os.makedirs(os.path.join(d, ".claude"))
        with open(os.path.join(d, ".claude", "kanban.json"), "w", encoding="utf-8") as f:
            json.dump({"parallel": n, "steps": False, "ready": [], "done": []}, f)
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        return d

    def ask(d, path, body=None):
        srv, tok = make_server(d, False)
        threading.Thread(target=srv.serve_forever, args=(0.05,), daemon=True).start()
        try:
            req = urllib.request.Request("http://127.0.0.1:%d%s" % (srv.server_address[1], path),
                                         data=None if body is None else json.dumps(body).encode(), headers={"X-Token": tok})
            with urllib.request.urlopen(req) as r:
                return json.loads(r.read())
        finally:
            srv.shutdown()
            srv.server_close()

    try:
        one, two = {"Doing": ["Card A"]}, {"Doing": ["Card A"], "QA": ["Card B"]}
        for n in (1, 2):
            for state in ("running", "pausing", "paused"):
                for cols in ({}, one, two):
                    if len(cols and sum(cols.values(), [])) > n:
                        continue
                    count = len(sum(cols.values(), []))
                    d = repo(n, {"pausing": 'pausing after "Card A"', "paused": "paused since 2026-01-01"}.get(state, state), cols)
                    ctx = (n, state, count)
                    b = ask(d, "/api/board")
                    assert b["limit"] == n and [c["title"] for c in b["cards"]] == sum(cols.values(), []), (ctx, b)
                    r = ask(d, "/api/start", {})
                    if count and (count >= n or state != "running"):
                        assert r["ok"] is False and "A card is in " in r["message"] and "use Resume to continue it." in r["message"], (ctx, r)
                        assert r["state"] == state
                    else:
                        assert r["ok"] is True and r["state"] == ("pausing" if state == "pausing" else "running"), (ctx, r)
        d = repo(1, "running", one)
        assert ask(d, "/api/start", {})["message"] == "A card is in Doing: use Resume to continue it.", "N=1 keeps today's text"
        d = repo(2, "running", two)
        assert ask(d, "/api/start", {})["message"] == "A card is in Doing, QA: use Resume to continue it."
        # the page: one tile per card via textContent, and the column names it compares are the ones pane_data sends
        with open(os.path.join(KANBAN_DIR, "web", "board.js"), encoding="utf-8") as f:
            js = f.read()
        m = re.search(r"var COL_ID = (\{[^}]*\});", js)
        assert m and json.loads(m.group(1)) == {v: k for k, v in COLUMN_ARGS.items()}, "the page maps every pane_data column to its id"
    finally:
        for x in dirs:
            shutil.rmtree(x, ignore_errors=True)


def selftest_parallel_real_state():
    """This repo's own backlog, scratchpads, cards and lead file in a temp repo: N=1 behaves as before, N=2 fills a second card; events carry slugs."""
    import shutil, subprocess
    src = os.path.dirname(os.path.dirname(KANBAN_DIR))
    if not os.path.isfile(os.path.join(src, "backlog.md")):
        return  # an installed plugin has no board of its own
    me = BOARD_PY
    d = os.path.realpath(tempfile.mkdtemp())

    def run(*args):
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        p = subprocess.run([sys.executable, me] + list(args), cwd=d, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        return p.returncode, p.stdout

    try:
        git(d, "init", "-q", "-b", "main")
        for k, v in (("user.email", "t@example.com"), ("user.name", "t"), ("commit.gpgsign", "false")):
            git(d, "config", k, v)
        shutil.copy(os.path.join(src, "backlog.md"), os.path.join(d, "backlog.md"))
        for rel in (os.path.join("docs", "superpowers", "scratchpads"), os.path.join("docs", "superpowers", "cards")):
            if os.path.isdir(os.path.join(src, rel)):
                shutil.copytree(os.path.join(src, rel), os.path.join(d, rel))
        for rel in (os.path.join(".claude", "kanban-lead"), os.path.join(".claude", "kanban.json")):
            if os.path.exists(os.path.join(src, rel)):
                os.makedirs(os.path.join(d, ".claude"), exist_ok=True)
                (shutil.copytree if os.path.isdir(os.path.join(src, rel)) else shutil.copy)(os.path.join(src, rel), os.path.join(d, rel))
        cfg = os.path.join(d, ".claude", "kanban.json")
        conf = json.load(open(cfg, encoding="utf-8")) if os.path.isfile(cfg) else {}
        conf.pop("parallel", None)
        os.makedirs(os.path.join(d, ".claude"), exist_ok=True)
        json.dump(conf, open(cfg, "w", encoding="utf-8"))
        git(d, "add", "-A")
        git(d, "commit", "-qm", "copy")
        # keep the copy's Backlog from being empty: top up with plain cards when the real one is short of pickable cards
        bl = read_text(os.path.join(d, "backlog.md"))
        write_atomic(os.path.join(d, "backlog.md"), re.sub(r"(?m)^Board:.*$", "Board: running", bl, count=1))
        board = Board(d)
        assert board.limit == 1, "no parallel key means N=1"
        for k in range(len([c for c in board.cards("Backlog") if not c.hold]) + len(board.inflight_all()), 3):  # held cards are never picked
            text = read_text(os.path.join(d, "backlog.md"))
            text = text.replace("## Backlog\n", "## Backlog\n\n- **Filler %d** (asked 2026-01-01) \u2014 user: \"x\". Size: small. Phase: intake.\n" % k, 1)
            write_atomic(os.path.join(d, "backlog.md"), text)
        # N=1: the commands answer, pick fills one card, a second pick adds nothing
        for cmd in ("status", "json", "gate", "verify"):
            code, out = run(cmd)
            assert "Traceback" not in out and code in (0, 1), (cmd, code, out)
        json.loads(run("json")[1])
        inflight0 = len(Board(d).inflight_all())
        code, out = run("pick")
        assert "Traceback" not in out, out
        after1 = len(Board(d).inflight_all())
        assert after1 == max(inflight0, 1), ("N=1 fills one card, never more", inflight0, after1)
        assert run("pick")[0] in (0, 1) and len(Board(d).inflight_all()) == after1
        # the legacy kanban-lead file maps to the in-flight card it names
        first = Board(d).inflight_all()[0][0]
        with open(os.path.join(d, ".claude", "kanban-lead"), "w", encoding="utf-8") as f:
            json.dump({"card": first.title, "session": "legacy-s"}, f)
        assert [v["session"] for v in read_leads(d).values()] == ["legacy-s"], read_leads(d)
        os.remove(os.path.join(d, ".claude", "kanban-lead"))
        json.loads(run("json")[1])
        assert "Traceback" not in run("status")[1]
        # N=2: pick fills a second card, status lists both
        conf["parallel"] = 2
        json.dump(conf, open(cfg, "w", encoding="utf-8"))
        run("pick")
        flight = Board(d).inflight_all()
        assert len(flight) == max(inflight0, 2), (inflight0, [c.title for c, _ in flight])
        out = run("status")[1]
        assert all(c.title in out for c, _ in flight) and "Traceback" not in out, out
        assert len(json.loads(run("json")[1])["cards"]) == len(flight)  # the real board may already hold more than 2
        # events carry a slug
        assert run("notify", "shipped", "A Real Title", "--detail", "v1")[0] == 0
        assert run("notify", "blocked", "Other", "--slug", "other-slug")[0] == 0
        rows = [json.loads(l) for l in read_text(notify_log(d)).splitlines()]
        assert [r["slug"] for r in rows[-2:]] == ["a-real-title", "other-slug"], rows[-2:]
        assert all(e.get("slug") for e in digest(d, 0)["events"])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def selftest_parallel_ship():
    """ship: rebase, retest on the rebased sha, version, CHANGELOG, release, archive; one at a time, in a throwaway repo."""
    import shutil, subprocess
    dirs = []
    me = BOARD_PY

    def sh(cmd, cwd):
        return subprocess.run(cmd, shell=True, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)

    def board_py(d, *args):
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        return subprocess.Popen([sys.executable, me] + list(args), cwd=d, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, universal_newlines=True)

    def run_cli(d, *args):
        p = board_py(d, *args)
        out = p.communicate()[0]
        return p.returncode, out

    def repo(cards, tests="true", plugin=None, changelog=True):
        """cards: (title, slug, branch, kind-field). Returns (root, tools, log, {slug: worktree})."""
        d = os.path.realpath(tempfile.mkdtemp())
        tools = os.path.realpath(tempfile.mkdtemp())
        dirs.extend([d, tools])
        for c in ("init -q -b main", "config user.email t@example.com", "config user.name t", "config commit.gpgsign false"):
            git(d, *c.split())
        qa = "".join('- **%s** (asked 2026-01-01) — user: "x". Size: small. Branch: %s. %sScratchpad: `docs/superpowers/scratchpads/%s.md`.\n'
                     % (t, b, k, s) for t, s, b, k in cards)
        for name, text in [("backlog.md", "# P\n\nBoard: running\n\n## Doing\n\n## QA\n\n%s\n## Backlog\n\n## Blocked\n\n## Shipped\n" % qa),
                           ("base.txt", "base\n")] + ([("CHANGELOG.md", "# Changelog\n\n## [0.28.0] - 2026-01-01\n\n### Added\n- old\n")] if changelog else []) + ([(".claude-plugin/plugin.json", json.dumps({"version": plugin}))] if plugin else []) + [(".claude/kanban.json", json.dumps({"parallel": 3, "steps": False, "tests": tests, "ready": [], "done": []}))]:
            os.makedirs(os.path.dirname(os.path.join(d, name)), exist_ok=True)
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write(text)
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        git(d, "tag", "-a", "v0.28.0", "-m", "v0.28.0")
        log = os.path.join(tools, "log")
        for name, body in (("tests.sh", 'echo "ts $(python3 -c "import time;print(time.time())") $(basename $PWD) $(git rev-parse HEAD)" >> %s\nsleep 0.05\n'
                                        'echo "te $(python3 -c "import time;print(time.time())")" >> %s\n' % (log, log)),
                           ("release.sh", 'echo "rs $(python3 -c "import time;print(time.time())") $1" >> %s\nsleep 0.05\n'
                                          'git tag -a "v$1" -m "v$1"\necho "re $(python3 -c "import time;print(time.time())")" >> %s\n' % (log, log))):
            with open(os.path.join(tools, name), "w") as f:
                f.write(body)
        wts = {}
        for t, s, b, k in cards:
            wts[s] = d + "-wt-" + s
            dirs.append(wts[s])
            assert git(d, "worktree", "add", "-q", "-b", b, wts[s], "main").returncode == 0
            with open(os.path.join(wts[s], s + ".txt"), "w") as f:
                f.write(s + "\n")
            os.makedirs(os.path.join(wts[s], "docs/superpowers/scratchpads"))
            with open(os.path.join(wts[s], "docs/superpowers/scratchpads/%s.md" % s), "w") as f:
                f.write("# Scratchpad: %s\n\n## Release\n\nDid the %s thing.\n" % (t, s))
            git(wts[s], "add", "-A")
            git(wts[s], "commit", "-qm", "work " + s)
        return d, tools, log, wts

    def ship_args(d, tools, slug, tests=None, release=None):
        return ["ship", slug, "--tests", tests or "sh " + os.path.join(tools, "tests.sh"),
                "--release", release or "sh " + os.path.join(tools, "release.sh")]

    def where(d, title):
        b = Board(d)
        return [n for n in b.sections if any(c.title == title for c in b.cards(n))]

    def events(log):
        with open(log) as f:
            return [l.split() for l in f.read().splitlines()]

    try:
        # versions: latest v* tag by version sort; fix/ or Kind: bug is a patch, anything else a minor, never major
        d, tools, log, wts = repo([("Fx", "fix-x", "fix/fix-x", ""), ("Fy", "feat-y", "feat/feat-y", ""), ("Bz", "bug-z", "feat/bug-z", "Kind: bug. ")], tests="")
        git(d, "tag", "-a", "v0.9.0", "-m", "x")
        git(d, "tag", "-a", "v0.10.0", "-m", "x")  # sorts after v0.9.0 only by version, not by name
        git(d, "tag", "-d", "v0.10.0")
        assert ship_version(d, "fix-x") == "0.28.1" and ship_version(d, "feat-y") == "0.29.0" and ship_version(d, "bug-z") == "0.28.1"

        # an empty tests setting and no argument refuses before touching anything
        rc, out = run_cli(d, "ship", "feat-y", "--release", "true")
        assert rc != 0 and "no tests command" in out, (rc, out)
        assert "kanban.json" in out and "board.py evidence" in out and "Configuration" in out, ("the refusal says how to go on", out)
        assert where(d, "Fy") == ["QA"] and not os.path.exists(common_file(d, "kanban-shipping"))

        # an empty tests setting ships with the command the card's evidence recorded, and still retests with it; a red one goes back to Doing
        for slug, cmd, landed in (("feat-y", "sh " + os.path.join(tools, "tests.sh"), True), ("fix-x", "false", False)):
            pad = os.path.join(d, "docs/superpowers/scratchpads/%s.md" % slug)
            os.makedirs(os.path.dirname(pad), exist_ok=True)
            with open(pad, "w") as f:
                f.write("# Scratchpad: x\n\n## Evidence\n\n- Tests: `%s` -> 1 passed (on abc1234)\n\n## Release\n\nDid it.\n" % cmd)
            git(d, "add", "-A")
            git(d, "commit", "-qm", "evidence")
            assert git(wts[slug], "rebase", "-q", "-X", "ours", "main").returncode == 0
            rc, out = run_cli(d, "ship", slug, "--release", "sh " + os.path.join(tools, "release.sh"))
            assert (rc == 0) == landed and "from the card's evidence" in out and cmd in out, (rc, out)
            assert where(d, {"feat-y": "Fy", "fix-x": "Fx"}[slug]) == (["Shipped"] if landed else ["Doing"]), out
        assert [e[0] for e in events(log)] == ["ts", "te", "rs", "re"], "the recorded command ran once, before the one release"

        # a ship moves the older Shipped entries to docs/superpowers/shipped.md, word for word; everything that reads Shipped still sees all of them
        d, tools, log, wts = repo([("New", "new", "feat/new", "")])
        old = ["- **Old %d** \u2014 v0.%d.0 (2026-01-%02d): did `it` %d. Story: `docs/superpowers/cards/old-%d.md`." % (i, i, i, i, i) for i in range(20, 0, -1)]
        prose = "v0.0.9 (2025-12-01): the first one, in prose"
        with open(os.path.join(d, "backlog.md"), encoding="utf-8") as f:
            text = f.read()
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(text.rstrip("\n") + "\n\n" + "\n".join(old) + "\n\n" + prose + "\n")
        os.makedirs(os.path.join(d, "docs/superpowers/cards"))
        with open(os.path.join(d, "docs/superpowers/cards/old-2.md"), "w") as f:
            f.write("# Old 2\n")
        git(d, "add", "-A")
        git(d, "commit", "-qam", "history")
        before = [(e["title"], e["version"], e["clause"]) for e in shipped_all(Board(d).sections["Shipped"], None)]
        rc, out = run_cli(d, *ship_args(d, tools, "new"))
        assert rc == 0, out
        kept = read_text(os.path.join(d, "backlog.md"))
        moved = read_text(os.path.join(d, "docs/superpowers/shipped.md"))
        assert "**New**" in kept and [l for l in old if l in kept] == old[:7] and prose in kept, kept
        assert [l for l in moved.split("\n") if l.startswith("- ")] == old[7:], moved
        after = [(e["title"], e["version"], e["clause"]) for e in shipped_all(Board(d).sections["Shipped"], None)]
        assert after[0][:2] == ("New", "0.29.0") and after[1:] == before, after
        assert git(d, "status", "--porcelain").stdout == "", "both files are in the archive commit"
        rc, out = run_cli(d, "add", "--title", "Old 3", "again")
        assert rc == 1 and "already has that title" in out, "a moved title is still taken: " + out
        rc, out = run_cli(d, "add", "--title", "Next", "--after", "old-2", "more")
        assert rc == 0 and "After: `Old 2`" in read_text(os.path.join(d, "backlog.md")), out
        rc, out = run_cli(d, "add", "--follow-up", "old-2", "--kind", "bug", "it broke")
        assert rc == 0 and "Follow-up of: `docs/superpowers/cards/old-2.md`" in read_text(os.path.join(d, "backlog.md")), out
        assert flow_metrics(d, 36500)["all"]["reopened"]["count"] == 1, "metrics still tie a moved entry to its follow-up"

        # hand edits survive a move: details under an entry go with it, prose in shipped.md stays, an unreadable shipped.md is left alone
        hist = os.path.join(d, "docs/superpowers/shipped.md")

        def land(name, entries, history):
            for path, body in ((os.path.join(d, "backlog.md"), "# P\n\nBoard: running\n\n## Doing\n\n## QA\n\n- **%s** (asked 2026-01-01) — user: \"x\". Size: small. Scratchpad: `docs/superpowers/scratchpads/%s.md`.\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n%s\n" % (name, name.lower(), "\n".join(entries))),
                               (hist, history)):
                with open(path, "wb") as f:
                    f.write(body if isinstance(body, bytes) else body.encode("utf-8"))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                _shipped_entry(d, name.lower(), "0.40.0")
            with open(hist, "rb") as f:
                return read_text(os.path.join(d, "backlog.md")), f.read(), out.getvalue()
        detailed = [l for e in old[:9] for l in (e, "  detail of " + e[4:10])]
        kept, moved, said = land("Pa", detailed, "# Shipped\n\nv0.0.9 (2025-12-01): prose\n\n" + old[15] + "\n  its detail\n")
        assert moved.decode("utf-8") == "# Shipped\n\nv0.0.9 (2025-12-01): prose\n\n" + "\n".join(detailed[14:]) + "\n" + old[15] + "\n  its detail\n", moved.decode("utf-8")
        assert [l for l in kept.split("\n") if l in detailed] == detailed[:14], kept
        bad = b"# Shipped\n\n- **Old \xff**\n"
        kept, moved, said = land("Pb", old, bad)
        assert moved == bad and all(l in kept for l in old) and "**Pb**" in kept and "WARNING" in said, (moved, said)
        git(d, "checkout", "-q", "--", ".")

        # two ships started together: one after the other, distinct ascending versions, each retested on its rebased sha
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", ""), ("Bob", "bob", "feat/bob", "")])
        procs = [board_py(d, *ship_args(d, tools, s)) for s in ("ann", "bob")]
        outs = [p.communicate(timeout=60)[0] for p in procs]
        assert [p.returncode for p in procs] == [0, 0], outs
        ev = events(log)
        assert [e[0] for e in ev] == ["ts", "te", "rs", "re"] * 2, ev
        times = [float(e[1]) for e in ev]
        assert times == sorted(times), "two ships overlapped: %r" % ev
        versions = [e[2] for e in ev if e[0] == "rs"]
        assert versions == ["0.29.0", "0.30.0"], versions

        first, second = [e[2].rsplit("-wt-", 1)[1] for e in ev if e[0] == "ts"], [e[3] for e in ev if e[0] == "ts"]
        for slug, version in zip(first, versions):
            assert "Shipped %s as v%s" % (slug, version) in "".join(outs), outs
        second_sha = second[1]
        assert git(d, "rev-parse", "refs/heads/feat/" + first[1]).stdout.strip() == second_sha, "retest was not on the rebased tip"
        assert git(d, "merge-base", "--is-ancestor", "v0.29.0", second_sha).returncode == 0, "second ship was not rebased on the first's main"
        assert git(d, "merge-base", "--is-ancestor", second_sha, "main").returncode == 0
        tags = git(d, "tag", "--list", "v*").stdout.split()
        assert sorted(tags) == ["v0.28.0", "v0.29.0", "v0.30.0"], tags
        cl = read_text(os.path.join(d, "CHANGELOG.md"))
        assert "## [0.29.0]" in cl and "## [0.30.0]" in cl and cl.index("[0.30.0]") < cl.index("[0.29.0]") < cl.index("[0.28.0]"), cl
        assert "### Added" in cl and "Did the %s thing." % first[0] in cl and "Did the %s thing." % first[1] in cl, cl
        for s in ("ann", "bob"):
            assert os.path.exists(os.path.join(d, "docs/superpowers/cards/%s.md" % s)), s
            assert not os.path.exists(os.path.join(d, "docs/superpowers/scratchpads/%s.md" % s))
        assert where(d, "Ann") == ["Shipped"] and where(d, "Bob") == ["Shipped"], "ship leaves the card in Shipped"
        bl = read_text(os.path.join(d, "backlog.md"))
        for s, t in (("ann", "Ann"), ("bob", "Bob")):
            assert ("): Did the %s thing. Story: `docs/superpowers/cards/%s.md`." % (s, s)) in bl and ("- **%s** — v0." % t) in bl, bl
        assert not git(d, "status", "--porcelain").stdout.strip(), git(d, "status", "--porcelain").stdout
        assert not os.path.exists(common_file(d, "kanban-shipping"))

        # a red retest: back to Doing with a finding, rc != 0, the lock is free, the other ship takes version 0.29.0
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", ""), ("Bob", "bob", "feat/bob", ""), ("Cat", "cat", "feat/cat", "")])
        before = git(d, "rev-parse", "main").stdout.strip()
        rc, out = run_cli(d, *ship_args(d, tools, "ann", tests="false"))
        assert rc != 0 and "tests failed" in out, (rc, out)
        assert where(d, "Ann") == ["Doing"] and git(d, "rev-parse", "main").stdout.strip() != before  # the board move is a commit
        assert git(d, "diff", "--name-only", before, "main").stdout.split() == ["backlog.md"], "main moved beyond the card's move"
        assert "tests failed" in read_text(os.path.join(wts["ann"], "docs/superpowers/scratchpads/ann.md")), "no finding in the scratchpad"
        assert not os.path.exists(common_file(d, "kanban-shipping"))
        rc, out = run_cli(d, *ship_args(d, tools, "bob"))
        assert rc == 0 and "Shipped bob as v0.29.0" in out, (rc, out)

        # a rebase conflict: rebase aborted, card in Doing, the next ship unaffected
        with open(os.path.join(wts["cat"], "base.txt"), "w") as f:
            f.write("cat\n")
        git(wts["cat"], "commit", "-qam", "cat edits base")
        with open(os.path.join(d, "base.txt"), "w") as f:
            f.write("main\n")
        git(d, "commit", "-qam", "main edits base")
        rc, out = run_cli(d, *ship_args(d, tools, "cat"))
        assert rc != 0 and "rebase" in out, (rc, out)
        marker = git(wts["cat"], "rev-parse", "--git-path", "rebase-merge").stdout.strip()
        assert not os.path.exists(os.path.join(wts["cat"], marker)) and git(wts["cat"], "status", "--porcelain").stdout.split("\n")[0] == " M docs/superpowers/scratchpads/cat.md", "rebase not aborted"
        assert where(d, "Cat") == ["Doing"] and not os.path.exists(common_file(d, "kanban-shipping"))

        # the release fails after the merge: main is not reset, the half-done state is named, the card stays in QA
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", "")])
        rc, out = run_cli(d, *ship_args(d, tools, "ann", release="false"))
        assert rc != 0 and "half-done" in out and "0.29.0" in out, (rc, out)
        assert os.path.exists(os.path.join(d, "ann.txt")) and "## [0.29.0]" in read_text(os.path.join(d, "CHANGELOG.md")), "main was reset"
        assert where(d, "Ann") == ["QA"] and not os.path.exists(common_file(d, "kanban-shipping"))

        # no CHANGELOG.md yet: ship creates it, commits it and finishes
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", "")], changelog=False)
        rc, out = run_cli(d, *ship_args(d, tools, "ann"))
        assert rc == 0 and "Shipped ann as v0.29.0" in out, (rc, out)
        cl = read_text(os.path.join(d, "CHANGELOG.md"))
        assert cl.startswith("# Changelog\n\n## [0.29.0] - ") and "- Did the ann thing." in cl, cl
        assert git(d, "ls-files", "--error-unmatch", "CHANGELOG.md").returncode == 0 and not git(d, "status", "--porcelain").stdout.strip()

        # no release command, no scripts/release.sh, no v* tag yet: the config tests run on the CHANGELOG commit, then the first
        # version is tagged and main and the tag are pushed to origin
        marks = os.path.realpath(tempfile.mkdtemp())
        dirs.append(marks)
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", "")], tests="git rev-parse HEAD > %s/cfg" % marks, changelog=False)
        git(d, "tag", "-d", "v0.28.0")
        origin = d + "-origin.git"
        dirs.append(origin)
        assert git(d, "init", "-q", "--bare", origin).returncode == 0 and git(d, "remote", "add", "origin", origin).returncode == 0
        git(d, "push", "-q", "origin", "main")
        rc, out = run_cli(d, "ship", "ann", "--tests", "sh " + os.path.join(tools, "tests.sh"))
        assert rc == 0 and "Shipped ann as v0.1.0" in out, (rc, out)
        assert read_text(os.path.join(marks, "cfg")).strip() == git(d, "rev-parse", "v0.1.0^{commit}").stdout.strip(), "config tests not run on the tagged commit"
        assert git(d, "log", "-1", "--format=%s", "v0.1.0").stdout.strip() == "changelog v0.1.0 (ann)"
        assert git(origin, "rev-parse", "v0.1.0").stdout.strip() == git(d, "rev-parse", "v0.1.0").stdout.strip(), "tag not pushed"
        assert git(origin, "merge-base", "--is-ancestor", "v0.1.0", "main").returncode == 0, "main not pushed"
        sh = [l for l in bl.split("## Shipped", 1)[1].split("\n") if l.startswith("- **") or not l.strip()]
        assert any(a.startswith("- **") and b.startswith("- **") for a, b in zip(sh, sh[1:])), "Shipped entries stay one list"
        assert git(origin, "rev-parse", "main").stdout == git(d, "rev-parse", "main").stdout, "archive commit not pushed"
        assert where(d, "Ann") == ["Shipped"] and "- **Ann** — v0.1.0 (" in read_text(os.path.join(d, "backlog.md"))
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", "")])  # no origin remote: tag only
        rc, out = run_cli(d, "ship", "ann", "--tests", "true")
        assert rc == 0 and "nothing pushed" in out and "Shipped ann as v0.29.0" in out and "v0.29.0" in git(d, "tag", "--list").stdout, (rc, out)

        # fix round 1: the tested sha is what merges; a commit after the retest is refused
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", "")])
        before = git(d, "rev-parse", "main").stdout.strip()
        late = "sh -c 'sh %s; git commit -q --allow-empty -m late'" % os.path.join(tools, "tests.sh")
        rc, out = run_cli(d, *ship_args(d, tools, "ann", tests=late))
        assert rc != 0 and "moved after the retest" in out, (rc, out)
        assert git(d, "rev-parse", "main").stdout.strip() == before and "v0.29.0" not in git(d, "tag", "--list").stdout, "something merged"
        assert where(d, "Ann") == ["QA"] and not os.path.exists(common_file(d, "kanban-shipping"))

        # a release that failed before tagging blocks the next ship; no duplicate section
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", ""), ("Bob", "bob", "feat/bob", "")])
        rc, out = run_cli(d, *ship_args(d, tools, "ann", release="false"))
        assert rc != 0 and "half-done" in out, (rc, out)
        after = git(d, "rev-parse", "main").stdout.strip()
        rc, out = run_cli(d, *ship_args(d, tools, "bob"))
        assert rc != 0 and ("half-done release v0.29.0: finish it with scripts/release.sh 0.29.0 or remove that CHANGELOG section") in out, (rc, out)
        assert read_text(os.path.join(d, "CHANGELOG.md")).count("## [0.29.0]") == 1 and git(d, "rev-parse", "main").stdout.strip() == after
        assert where(d, "Bob") == ["QA"]

        # archive's preconditions run before the merge: nothing changes, the tests never ran
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", "")])
        os.makedirs(os.path.join(d, "docs/superpowers/cards"))
        with open(os.path.join(d, "docs/superpowers/cards/ann.md"), "w") as f:
            f.write("old\n")
        git(d, "add", "-A")
        git(d, "commit", "-qm", "story exists")
        before = git(d, "rev-parse", "main").stdout.strip()
        rc, out = run_cli(d, *ship_args(d, tools, "ann"))
        assert rc != 0 and "docs/superpowers/cards/ann.md already exists" in out, (rc, out)
        assert git(d, "rev-parse", "main").stdout.strip() == before and not os.path.exists(log), "ship went on past the archive check"

        # another card's state file, also a Blocked card's, does not stop a ship
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", ""), ("Bob", "bob", "feat/bob", "")])
        path = os.path.join(d, "backlog.md")
        text = read_text(path)
        line = next(l for l in text.split("\n") if "**Bob**" in l)
        write_atomic(path, text.replace(line + "\n", "").replace("## Blocked\n", "## Blocked\n\n%s\n" % line))
        git(d, "commit", "-qam", "bob waits")
        os.makedirs(os.path.join(d, "docs/superpowers/scratchpads"))
        write_atomic(os.path.join(d, "docs/superpowers/scratchpads/bob.json"), "{}\n")
        rc, out = run_cli(d, *ship_args(d, tools, "ann"))
        assert rc == 0 and "Shipped ann as v0.29.0" in out, (rc, out)

        # archive fails after a good release: say so, and a retry archives without releasing again
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", "")])
        with open(os.path.join(tools, "release_bad.sh"), "w") as f:
            f.write('git tag -a "v$1" -m "v$1"\nmkdir -p docs/superpowers/cards\necho x > docs/superpowers/cards/ann.md\n')
        rc, out = run_cli(d, *ship_args(d, tools, "ann", release="sh " + os.path.join(tools, "release_bad.sh")))
        assert rc != 0 and "released v0.29.0; archive failed" in out and "run board.py archive ann" in out, (rc, out)
        os.remove(os.path.join(d, "docs/superpowers/cards/ann.md"))
        rc, out = run_cli(d, *ship_args(d, tools, "ann"))
        assert rc == 0 and "Shipped ann as v0.29.0" in out, (rc, out)
        assert git(d, "tag", "--list", "v*").stdout.split() == ["v0.28.0", "v0.29.0"] and [e[0] for e in events(log)] == ["ts", "te"], "released twice"

        # one release per run: each card is tested and merged, the notes gather under one open version, and one release puts them out
        d, tools, log, wts = repo([("Ann", "ann", "fix/ann", ""), ("Bob", "bob", "feat/bob", "")])
        cfg = os.path.join(d, ".claude/kanban.json")
        with open(cfg, encoding="utf-8") as f:
            conf = dict(json.load(f), release_per="run")
        with open(cfg, "w", encoding="utf-8") as f:
            json.dump(conf, f)
        git(d, "commit", "-qam", "one release per run")
        assert "Nothing to release" in run_cli(d, "release")[1]
        for slug in ("ann", "bob"):
            rc, out = run_cli(d, *ship_args(d, tools, slug))
            assert rc == 0 and "Merged %s for v0.29.0" % slug in out, (rc, out)
            assert "Release: " not in run_cli(d, "pick")[1] or slug == "bob", "not while a card is in flight"
        assert [e[0] for e in events(log)] == ["ts", "te"] * 2 and git(d, "tag", "--list", "v0.29*").stdout == "", "tested each, released none"
        with open(os.path.join(d, "CHANGELOG.md"), encoding="utf-8") as f:
            text = f.read()
        assert text.count("## [0.29.0]") == 1 and text.index("Did the ann") < text.index("Did the bob") < text.index("## [0.28.0]"), text
        assert [e["version"] for e in shipped_entries(Board(d).sections["Shipped"])] == ["0.29.0", "0.29.0"]
        rc, out = run_cli(d, "pick")
        assert rc == 0 and out.startswith("Release: ") and "v0.29.0" in out and "Merged, not released yet: v0.29.0" in run_cli(d, "status")[1], out
        rc, out = run_cli(d, "release", "--release", "false")
        assert rc == 1 and "run board.py release again" in out and git(d, "tag", "--list", "v0.29*").stdout == "", out
        # neither a pause nor going back to one release per card hides what is merged
        assert run_cli(d, "pause", "now")[0] == 0 and "Merged and not released: v0.29.0" in run_cli(d, "pick")[1] and run_cli(d, "resume")[0] == 0
        for per in ("card", "run"):
            with open(cfg, "w", encoding="utf-8") as f:
                json.dump(dict(conf, release_per=per), f)
            assert "Merged, not released yet: v0.29.0" in run_cli(d, "status")[1], per
        # origin does not answer: the tag may be there, so it stays and the way to finish is named
        git(d, "remote", "add", "origin", os.path.join(d, "nowhere.git"))
        rc, out = run_cli(d, "release")
        assert rc == 1 and "git push --atomic origin main v0.29.0" in out and git(d, "tag", "--list", "v0.29*").stdout.strip() == "v0.29.0", out
        git(d, "tag", "-d", "v0.29.0")
        # origin refuses the push and has no such tag: the tag is taken back, so the release can run again
        bare = os.path.realpath(tempfile.mkdtemp())
        dirs.append(bare)
        git(bare, "init", "-q", "--bare", "-b", "main")
        with open(os.path.join(bare, "hooks", "pre-receive"), "w") as f:
            f.write("#!/bin/sh\nexit 1\n")
        os.chmod(os.path.join(bare, "hooks", "pre-receive"), 0o755)
        git(d, "remote", "set-url", "origin", bare)
        rc, out = run_cli(d, "release")
        assert rc == 1 and "run board.py release again" in out and git(d, "tag", "--list", "v0.29*").stdout == "", out
        git(d, "remote", "remove", "origin")
        rc, out = run_cli(d, "release", "--release", "sh " + os.path.join(tools, "release.sh"))
        assert rc == 0 and "Released v0.29.0" in out and git(d, "tag", "--list", "v0.29*").stdout.strip() == "v0.29.0", out
        assert "Nothing to release" in run_cli(d, "release")[1] and "Nothing to pick" in run_cli(d, "pick")[1]
        assert not git(d, "status", "--porcelain").stdout.strip()

        def commit_all(d, message):
            git(d, "add", "-A")
            git(d, "commit", "-qm", message)

        def run_repo(cards, tests="true"):
            d, tools, log, wts = repo(cards, tests=tests)
            cfg = os.path.join(d, ".claude/kanban.json")
            write_atomic(cfg, json.dumps(dict(json.loads(read_text(cfg)), release_per="run")))
            commit_all(d, "one release per run")
            return d, tools, log, wts

        # a release that makes no tag here (npm publish) runs once; in the default mode it is not asked for at all
        d, tools, log, wts = run_repo([("Ann", "ann", "feat/ann", "")])
        assert run_cli(d, *ship_args(d, tools, "ann"))[0] == 0
        once = "sh -c 'echo published >> %s'" % log
        assert run_cli(d, "release", "--release", once)[0] == 0 and "Nothing to release" in run_cli(d, "release", "--release", once)[1]
        assert read_text(log).count("published") == 1
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", "")])
        assert run_cli(d, *ship_args(d, tools, "ann", release="true"))[0] == 0 and "Nothing to pick" in run_cli(d, "pick")[1]

        # no test command: no default release; a tag that never reached origin is said, not called released
        d, tools, log, wts = run_repo([("Ann", "ann", "feat/ann", ""), ("Bob", "bob", "feat/bob", "")], tests="")
        origin = os.path.realpath(tempfile.mkdtemp())
        dirs.append(origin)
        git(origin, "init", "-q", "--bare", "-b", "main")
        assert run_cli(d, *ship_args(d, tools, "ann"))[0] == 0
        rc, out = run_cli(d, "release")
        assert rc == 1 and "--tests" in out and git(d, "tag", "--list", "v0.29*").stdout == "", out
        # a card merged for the run and then changed again is tested and merged again, never archived with commits left behind
        text = read_text(os.path.join(d, "backlog.md"))
        entry = next(l for l in text.split("\n") if l.startswith("- **Ann**"))
        card = '- **Ann** (asked 2026-01-01) — user: "x". Size: small. Branch: feat/ann. Scratchpad: `docs/superpowers/scratchpads/ann.md`.'
        write_atomic(os.path.join(d, "backlog.md"), text.replace(entry + "\n", "").replace("## QA\n\n", "## QA\n\n%s\n" % card))
        os.remove(os.path.join(d, "docs/superpowers/cards/ann.md"))
        commit_all(d, "ann is back in QA")
        git(wts["ann"], "rebase", "-q", "main")
        os.makedirs(os.path.join(wts["ann"], "docs/superpowers/scratchpads"), exist_ok=True)
        write_atomic(os.path.join(wts["ann"], "docs/superpowers/scratchpads/ann.md"), "# Scratchpad: Ann\n\n## Release\n\nAnn again.\n")
        write_atomic(os.path.join(wts["ann"], "more.txt"), "more\n")
        commit_all(wts["ann"], "more work")
        rc, out = run_cli(d, *ship_args(d, tools, "ann"))
        assert rc == 0 and os.path.exists(os.path.join(d, "more.txt")), (rc, out)
        # a section written on top meanwhile does not take the next card's notes
        path = os.path.join(d, "CHANGELOG.md")
        write_atomic(path, read_text(path).replace("## [0.29.0]", "## [Unreleased]\n\n- mine\n\n## [0.29.0]", 1))
        commit_all(d, "notes of my own")
        rc, out = run_cli(d, *ship_args(d, tools, "bob"))
        text = read_text(path)
        assert rc == 0 and text.count("## [0.29.0]") == 1 and text.index("## [0.29.0]") < text.index("Did the bob"), (out, text)
        git(d, "remote", "add", "origin", origin)
        rc, out = run_cli(d, "release", "--release", "sh -c 'git tag -a v$1 -m x; exit 1' x")
        assert rc == 1 and "git push --atomic origin main v0.29.0" in out, out
        rc, out = run_cli(d, "release")
        assert rc == 1 and "origin does not have the tag" in out and "Nothing to release" not in out, out
        git(d, "push", "-q", "--atomic", "origin", "main", "v0.29.0")
        assert "Nothing to release" in run_cli(d, "release")[1]

        # a CHANGELOG whose newest section ship did not write (its tag has no v) is not an open release
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", "")])
        git(d, "tag", "-d", "v0.28.0")
        git(d, "tag", "0.28.0")
        assert open_version(d) == "" and "Nothing to release" in run_cli(d, "release")[1]

        # a mutator during a ship waits for it
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", ""), ("Bob", "bob", "feat/bob", "")])
        slow = "sh -c 'sleep 0.5; true'"
        p = board_py(d, *ship_args(d, tools, "ann", tests=slow))
        deadline = time.time() + 20
        while not shipping_title(common_file(d, "kanban-shipping")) and time.time() < deadline:
            time.sleep(0.02)
        rc, out = run_cli(d, "move", "bob", "doing")
        assert rc == 0 and "waiting: Ann is shipping" in out, (rc, out)
        assert "v0.29.0" in git(d, "tag", "--list").stdout, "the mutator finished before the ship"
        assert p.communicate(timeout=30)[0] and p.returncode == 0

        # main dirty only with another in-flight card's scratchpad and a web Configuration save: ship commits just those
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", ""), ("Bob", "bob", "feat/bob", "")])
        pad, cfg = "docs/superpowers/scratchpads/bob.md", ".claude/kanban.json"
        os.makedirs(os.path.join(d, "docs/superpowers/scratchpads"))
        with open(os.path.join(d, pad), "w") as f:
            f.write("bob notes\n")
        conf = json.loads(read_text(os.path.join(d, cfg)))
        conf["parallel"] = 2
        with open(os.path.join(d, cfg), "w") as f:
            f.write(json.dumps(conf))
        with open(os.path.join(d, "base.txt"), "w") as f:
            f.write("user edit\n")
        rc, out = run_cli(d, *ship_args(d, tools, "ann"))  # any other change still refuses and is left as it was
        assert rc != 0 and "must be checked out and clean" in out and "base.txt" in out, out
        assert read_text(os.path.join(d, "base.txt")) == "user edit\n" and where(d, "Ann") == ["QA"]
        assert git(d, "log", "-1", "--format=%s").stdout.strip() == "start", "refusal committed something"
        git(d, "checkout", "-q", "--", "base.txt")
        rc, out = run_cli(d, *ship_args(d, tools, "ann"))
        assert rc == 0 and "Shipped ann as v0.29.0" in out, out
        assert git(d, "show", "main:" + pad).stdout == "bob notes\n" and json.loads(git(d, "show", "main:" + cfg).stdout)["parallel"] == 2
        assert not git(d, "status", "--porcelain").stdout.strip(), git(d, "status", "--porcelain").stdout
    finally:
        for x in dirs:
            shutil.rmtree(x, ignore_errors=True)
