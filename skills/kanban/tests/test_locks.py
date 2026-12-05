"""Selftest: the board and ship locks, claims and lock order."""

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

from kanban.base import BoardError, MAX_PARALLEL, SKELETON, common_file, git
from kanban.cards import hold_card
from kanban.config import DEFAULTS, check_setup, load_config
from kanban.flow import pick
from kanban.hooks import drop_lead, hook, lead_reason, read_leads, write_lead
from kanban.model import BOARD_LOCK_WAIT, Board, SHIP_LOCK_WAIT, _BOARD_LOCKS, board_lock, ship_lock, shipping_title, write_shipping
from kanban.ship import archive
from kanban.steps import _steps_lock
from .support import patch


def selftest_parallel_setting():
    """The parallel setting: default 1, max 4, checked on save, read by Board.limit, shown on the setup page."""
    assert DEFAULTS["parallel"] == 1 and MAX_PARALLEL == 4
    base = {"framework": "none", "models": json.loads(json.dumps(DEFAULTS["models"]))}
    assert check_setup(base)[0]["parallel"] == 1, "missing key saves the default"
    for ok in (1, 2, 4):
        assert check_setup({**base, "parallel": ok})[0]["parallel"] == ok
    for bad in (0, 5, "2", True, 1.5):
        try:
            check_setup({**base, "parallel": bad})
            assert False, bad
        except BoardError as e:
            assert str(e).startswith("parallel"), e
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(SKELETON)
        assert load_config(d)["parallel"] == 1 and Board(d).limit == 1, "no config file reads 1"
        os.makedirs(os.path.join(d, ".claude"))
        cfg = os.path.join(d, ".claude", "kanban.json")
        with open(cfg, "w", encoding="utf-8") as f:
            f.write('{"framework": "bmad"}')
        assert load_config(d)["parallel"] == 1 and Board(d).limit == 1, "old file without the key reads 1"
        with open(cfg, "w", encoding="utf-8") as f:
            f.write('{"parallel": 2}')
        assert Board(d).limit == 2
        with open(cfg, "w", encoding="utf-8") as f:
            f.write('{"parallel": 9}')
        assert Board(d).limit == 1, "a hand-edited bad value falls back to 1"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def _race(root, slug, tag, n=20):
    """Module-level so a child process can run it: n notes on one held card, each a read-modify-write-commit."""
    for i in range(n):
        hold_card(root, slug, note="%s-%d" % (tag, i))


def _hold_lock(root, ready, secs):
    with board_lock(root):
        open(ready, "w").close()
        time.sleep(secs)


def selftest_board_lock():
    """Two processes write the board at once: no lost update, one commit per write; a busy lock times out."""
    import multiprocessing
    ctx = multiprocessing.get_context("fork")
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        git(d, "init", "-q", "-b", "main")
        for a in (["config", "user.email", "t@example.com"], ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
            git(d, *a)
        cards = "".join('- **Card %s** (asked 2026-01-01) \u2014 user: "x". Size: small. HOLD: wait.\n  Prompt: P.\n\n' % t for t in "AB")
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n" + cards + "## Blocked\n\n## Shipped\n\n")
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        before = int(git(d, "rev-list", "--count", "HEAD").stdout)
        procs = [ctx.Process(target=_race, args=(d, "card-%s" % t.lower(), t.lower())) for t in "AB"]
        for p in procs:
            p.start()
        for p in procs:
            p.join(120)
        assert [p.exitcode for p in procs] == [0, 0], [p.exitcode for p in procs]
        with open(os.path.join(d, "backlog.md"), encoding="utf-8") as f:
            text = f.read()
        for t in "ab":
            for i in range(20):
                assert re.search(r"^  Note \(you, [\d-]+\): %s-%d$" % (t, i), text, re.M), "lost update %s-%d" % (t, i)
        Board(d)
        assert int(git(d, "rev-list", "--count", "HEAD").stdout) - before == 40, "one commit per write"
        assert git(d, "status", "--porcelain", "--", "backlog.md").stdout == "", "backlog.md committed"
        ready = os.path.join(d, "ready")
        holder = ctx.Process(target=_hold_lock, args=(d, ready, 3))
        holder.start()
        for _ in range(100):
            if os.path.exists(ready):
                break
            time.sleep(0.05)
        try:
            with board_lock(d, timeout=0.5):
                assert False, "lock was free"
        except BoardError as e:
            assert "board lock busy (held by" in str(e) and str(holder.pid) in str(e), e
        holder.terminate()
        holder.join(10)
        # ship wait: a live pid in kanban-shipping earns the long wait and the message; a dead pid or none is stale
        ship = common_file(d, "kanban-shipping")
        assert shipping_title(ship) == ""
        write_shipping(d, "Card A")
        assert open(ship).read() == "%d\tCard A" % os.getpid() and shipping_title(ship) == "Card A"
        dead = subprocess.Popen([sys.executable, "-c", "pass"])
        dead.wait()
        with open(ship, "w") as f:
            f.write("%d\tCard A" % dead.pid)
        assert shipping_title(ship) == "", "dead pid is stale"
        with open(ship, "w") as f:
            f.write("garbage")
        assert shipping_title(ship) == ""
        saved = BOARD_LOCK_WAIT, SHIP_LOCK_WAIT
        patch("BOARD_LOCK_WAIT", 0.3)
        patch("SHIP_LOCK_WAIT", 1.2)
        try:
            for pid, long_wait in ((os.getpid(), True), (dead.pid, False)):
                with open(ship, "w") as f:
                    f.write("%d\tCard A" % pid)
                holder = ctx.Process(target=_hold_lock, args=(d, ready + "2", 3))
                holder.start()
                while not os.path.exists(ready + "2"):
                    time.sleep(0.05)
                os.remove(ready + "2")
                out, t0 = io.StringIO(), time.time()
                try:
                    with contextlib.redirect_stdout(out):
                        with board_lock(d):
                            assert False, "lock was free"
                except BoardError:
                    pass
                took = time.time() - t0
                assert (took >= 1.1 and "waiting: Card A is shipping" in out.getvalue()) if long_wait else (took < 1.0 and not out.getvalue()), (long_wait, took, out.getvalue())
                holder.terminate()
                holder.join(10)
        finally:
            patch("BOARD_LOCK_WAIT", saved[0])
            patch("SHIP_LOCK_WAIT", saved[1])
            os.remove(ship)
        # pick decides under the lock: a stale "pausing" read must not pause a board that is running now
        with open(os.path.join(d, "backlog.md"), encoding="utf-8") as f:
            running = f.read()
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(running.replace("Board: running", 'Board: pausing (2026-01-01) \u2014 after "Gone"', 1))
        stale = Board(d)
        assert stale.state == "pausing"
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(running)
        with contextlib.redirect_stdout(io.StringIO()):
            pick(stale)
        assert "Board: running" in open(os.path.join(d, "backlog.md"), encoding="utf-8").read(), "pick paused a running board"
        with board_lock(d):
            with board_lock(d):
                pass
    finally:
        shutil.rmtree(d, ignore_errors=True)


def selftest_parallel_claims():
    """Each in-flight card has its own lead claim in kanban-lead.d/<slug>; a legacy kanban-lead file still counts."""
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        cards = "".join('- **Card %s** (asked 2026-01-01) \u2014 user: "x". Size: small.\n\n' % t for t in "AB")
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# Project\n\nBoard: running\n\n## Doing\n\n" + cards + "## Backlog\n\n## Shipped\n\n")
        board = Board(d)
        write_lead(d, "Card A", "s1")
        write_lead(d, "Card B", "s2")
        assert set(read_leads(d)) == {"card-a", "card-b"}, read_leads(d)
        assert read_leads(d)["card-a"] == {"card": "Card A", "session": "s1"}
        assert lead_reason(d, board, {"session_id": "s1"}, "card-a") is None
        denied = lead_reason(d, board, {"session_id": "s1"}, "card-b")
        assert denied and "owns the in-flight card" in denied, denied
        assert lead_reason(d, board, {"session_id": "s2"}, "card-b") is None
        drop_lead(d, "card-a")
        assert set(read_leads(d)) == {"card-b"}
        drop_lead(d)
        assert read_leads(d) == {}
        # a legacy single-file claim is the claim of the first in-flight card; the next write_lead removes it
        legacy = os.path.join(d, ".claude", "kanban-lead")
        with open(legacy, "w", encoding="utf-8") as f:
            f.write('{"card": "Card A", "session": "old"}')
        assert read_leads(d)["card-a"]["session"] == "old", read_leads(d)
        assert lead_reason(d, board, {"session_id": "other"}) is not None, "the legacy claim still denies"
        assert lead_reason(d, board, {"session_id": "old"}) is None
        write_lead(d, "Card A", "s9")
        assert not os.path.exists(legacy), "write_lead for the card the legacy file names deletes it"
        assert read_leads(d) == {"card-a": {"card": "Card A", "session": "s9"}}, read_leads(d)
        with open(legacy, "w", encoding="utf-8") as f:
            f.write("not json")
        assert read_leads(d) == {"card-a": {"card": "Card A", "session": "s9"}}, "a garbled legacy file is ignored"
        drop_lead(d)
        assert not os.path.exists(legacy) and read_leads(d) == {}, "drop_lead() with no slug drops everything"
        # N=2: a legacy claim is mapped by its card title, and only the write/drop of that card deletes it
        with open(legacy, "w", encoding="utf-8") as f:
            f.write('{"card": "Card B", "session": "old"}')
        assert list(read_leads(d)) == ["card-b"] and read_leads(d)["card-b"]["session"] == "old", read_leads(d)
        assert lead_reason(d, board, {"session_id": "s1"}, "card-b") is not None
        assert lead_reason(d, board, {"session_id": "s1"}, "card-a") is None
        write_lead(d, "Card A", "s1")
        assert os.path.exists(legacy), "writing card A's claim keeps the legacy file that names card B"
        drop_lead(d, "card-a")
        assert os.path.exists(legacy), "dropping card A keeps it too"
        drop_lead(d, "card-b")
        assert not os.path.exists(legacy), "dropping card B removes the legacy claim that names it"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    # claims are keyed by card_slug (the scratchpad stem), as step, move and archive key a card
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        git(d, "init", "-q", "-b", "main")
        for a in (["config", "user.email", "t@example.com"], ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
            git(d, *a)
        pads = os.path.join(d, "docs", "superpowers", "scratchpads")
        os.makedirs(pads)
        cards = "".join('- **Title %s words** (asked 2026-01-01) \u2014 user: "x". Size: small. Scratchpad: `docs/superpowers/scratchpads/stem-%s.md`.\n\n' % (t, t) for t in "AB")
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# Project\n\nBoard: running\n\n## Doing\n\n" + cards + "## Backlog\n\n## Shipped\n\n")
        for t in "AB":
            with open(os.path.join(pads, "stem-%s.md" % t), "w", encoding="utf-8") as f:
                f.write("# Scratchpad: Title %s words\n" % t)
        board = Board(d)
        write_lead(d, "Title A words", "s1")
        write_lead(d, "Title B words", "s2")
        assert sorted(os.listdir(os.path.join(d, ".claude", "kanban-lead.d"))) == ["stem-A", "stem-B"]
        denied = lead_reason(d, board, {"session_id": "s1"}, "stem-B")
        assert denied and "owns the in-flight card" in denied, denied
        assert lead_reason(d, board, {"session_id": "s2"}, "stem-B") is None
        drop_lead(d, "stem-A")
        assert sorted(os.listdir(os.path.join(d, ".claude", "kanban-lead.d"))) == ["stem-B"]
        # archive drops the claim of the card that left flight
        board_text = open(os.path.join(d, "backlog.md"), encoding="utf-8").read()
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        shipped = board_text.replace("## Doing\n\n" + cards, "## Doing\n\n").replace("## Shipped\n\n", "## Shipped\n\n" + cards.split("\n\n")[1] + "\n\n")
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(shipped)
        write_lead(d, "Title B words", "s2")
        assert os.path.exists(os.path.join(d, ".claude", "kanban-lead.d", "stem-B"))
        with contextlib.redirect_stdout(io.StringIO()):
            archive(d, "stem-B")
        assert os.path.exists(os.path.join(d, "docs", "superpowers", "cards", "stem-B.md")), "the card was archived"
        assert not os.path.exists(os.path.join(d, ".claude", "kanban-lead.d", "stem-B")), "archive drops the claim"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def selftest_parallel_lock_order():
    """ship -> board -> step: two threads serialize on the ship lock; the reverse order is refused, not deadlocked."""
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        git(d, "init", "-q")
        spans, results = [], []

        def worker():
            try:
                with ship_lock(d, timeout=20, title="card %d" % len(spans)):
                    t0 = time.monotonic()
                    with board_lock(d):
                        with _steps_lock(d, "a"):
                            time.sleep(0.3)
                            results.append("ok")
                    spans.append((t0, time.monotonic()))
            except BaseException as e:
                results.append(repr(e))
        threads = [threading.Thread(target=worker) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(20)
        assert results == ["ok", "ok"], results
        spans.sort()
        assert spans[0][1] <= spans[1][0], "two ships overlapped: %r" % spans
        assert not os.path.exists(common_file(d, "kanban-shipping")), "shipping file left behind"
        # the shipping file names the holder while held, and goes even when the body raises
        try:
            with ship_lock(d, title="  my\ncard "):
                assert shipping_title(common_file(d, "kanban-shipping")) == "my card"
                raise ValueError("boom")
        except ValueError:
            pass
        assert not os.path.exists(common_file(d, "kanban-shipping"))
        with ship_lock(d):
            with ship_lock(d):
                with board_lock(d):
                    pass
        with board_lock(d):
            try:
                with ship_lock(d):
                    assert False, "ship under board was allowed"
            except BoardError as e:
                assert "lock order" in str(e), e
            with board_lock(d):
                pass
        with _steps_lock(d, "a"):
            try:
                with board_lock(d):
                    assert False, "board under step was allowed"
            except BoardError as e:
                assert "lock order" in str(e), e
        with board_lock(d):
            pass  # the failed attempts left no rank behind
        assert not getattr(_BOARD_LOCKS, "ranks", None), _BOARD_LOCKS.ranks
    finally:
        shutil.rmtree(d, ignore_errors=True)


def selftest_lead_agent_calls():
    """The openkanban:card dispatch and the card agent's own calls carry the lead's session_id (plus an agent_id); the owner passes, another session is refused."""
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        pads = os.path.join(d, "docs", "superpowers", "scratchpads")
        os.makedirs(pads)
        cards = "".join('- **Card %s** (asked 2026-01-01) \u2014 user: "x". Size: small. Scratchpad: `docs/superpowers/scratchpads/card-%s.md`.\n\n' % (t, t.lower()) for t in "AB")
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# Project\n\nBoard: running\n\n## Doing\n\n" + cards + "## Backlog\n\n## Shipped\n\n")
        for t in "ab":
            with open(os.path.join(pads, "card-%s.md" % t), "w", encoding="utf-8") as f:
                f.write("# Scratchpad: Card %s\n" % t.upper())
        write_lead(d, "Card A", "s1")
        write_lead(d, "Card B", "s2")
        wt = os.path.join(d, ".claude", "worktrees", "card-a")
        calls = [{"tool_input": {"description": "card:card-a: lead", "prompt": "x"}},
                 {"cwd": wt, "tool_input": {"command": "git push", "description": "card:card-a: push"}}]
        for call in calls:
            owner = dict(call, session_id="s1", agent_id="ag1")
            assert hook(d, owner) is None, ("the owner's agent_id call passes", call)
            out = hook(d, dict(call, session_id="s2", agent_id="ag1"))
            assert out and out["hookSpecificOutput"].get("permissionDecision") == "deny" \
                and "Another session owns" in out["hookSpecificOutput"]["permissionDecisionReason"], (out, call)
    finally:
        shutil.rmtree(d, ignore_errors=True)
