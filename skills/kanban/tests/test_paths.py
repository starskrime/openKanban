"""Selftest: paths, worktrees and the files the plugin ships."""

import json
import os
import subprocess
import tempfile

from kanban.base import BoardError, INFLIGHT, git
from kanban.cards import add_card, remove_card_any
from kanban.cli import run
from kanban.flow import pane_data, status
from kanban.hooks import lead_reason, write_lead
from kanban.metrics import METRICS_COLS, flow_metrics
from kanban.model import Board
from kanban.steps import _steps_card


def selftest_paths():
    """Status, pane, pause/stop, lead lock, steps, add-card, approval and metrics all see the three in-flight columns."""
    import io, contextlib, shutil
    dirs = []

    def put(path, body):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(body)

    def repo(body, pad=True):
        d = os.path.realpath(tempfile.mkdtemp())
        dirs.append(d)
        git(d, "init", "-q", "-b", "main")
        git(d, "config", "user.email", "t@example.com")
        git(d, "config", "user.name", "t")
        git(d, "config", "commit.gpgsign", "false")
        put(os.path.join(d, "backlog.md"), body)
        if pad:
            put(os.path.join(d, "docs", "superpowers", "scratchpads", "t.md"), "# Scratchpad: T\n")
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        return d

    def cap(args, r):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(list(args), r)
        return code, out.getvalue()

    def card(title="T"):
        return ('- **%s** (asked 2026-01-01) — user: "x". Size: small. Phase: build. '
                'Scratchpad: `docs/superpowers/scratchpads/t.md`.\n  Accept: it works.\n' % title)

    def board(sec, title="T", state="running", backlog="", shipped=""):
        secs = {"Doing": "", "Ready for review": "", "QA": ""}
        if sec:
            secs[sec] = card(title)
        return ("# P\n\nBoard: %s\n\n" % state + "".join("## %s\n\n%s\n" % kv for kv in secs.items())
                + "## Backlog\n\n%s\n## Blocked\n\n## Shipped\n\n%s" % (backlog, shipped))

    def status_text(d, width):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status(Board(d), width=width)
        return out.getvalue()

    try:
        qa = repo(board("QA"))
        for width in (80, 120):
            out = status_text(qa, width)
            assert "In flight: 1/1 (QA)" in out and "REVIEW 0" in out and "QA 1" in out and "DOING 0" in out, (width, out)
            assert max(len(l) for l in out.split("\n")) <= width, (width, out)
        words = "alpha bravo charlie delta echo foxtrot golf hotel india juliet kilo".split()
        long = " ".join(words)
        out = status_text(repo(board("Ready for review", long)), 80)
        assert max(len(l) for l in out.split("\n")) <= 80 and "REVIEW 1" in out and "…" not in out, out
        assert all(w in out for w in words), "wrapped, not truncated"
        assert "In flight: 0/1" in status_text(repo(board("")), 120)
        assert "In flight: 1/1 (Doing)" in status_text(repo(board("Doing")), 120)
        assert "Scratchpad: docs/superpowers/scratchpads/t.md" in status_text(qa, 120), "scratchpad line follows the in-flight card"
        assert pane_data(Board(qa))["column"] == "QA" and pane_data(Board(repo(board(""))))["column"] == ""
        assert pane_data(Board(qa))["doing"]["title"] == "T"
        assert json.loads(cap(["json"], repo(board("Ready for review")))[1])["column"] == "Ready for review"
        two = repo(board("QA").replace("## Doing\n", "## Doing\n\n" + card("A"), 1))
        assert "more than one card in flight" in status_text(two, 120)
        code, out = cap(["gate"], two)
        assert "more than one card in flight" in out, out
        code, out = cap(["move", "t-2", "doing"], two)
        assert code != 0 and "more than one card in flight" in out and [c.title for c in Board(two).cards("QA")] == ["T"], out

        # gate and the messages that say where the card is
        code, out = cap(["gate"], qa)
        assert code == 0 and "Go on." in out and "QA" in out, out
        nopad = repo(board("QA").replace(" Scratchpad: `docs/superpowers/scratchpads/t.md`.", ""), pad=False)
        assert "is in QA without a scratchpad" in Board(nopad).pad_reason(), Board(nopad).pad_reason()
        for sec in INFLIGHT:
            d = repo(board(sec))
            code, out = cap(["pause"], d)
            assert 'Pausing after "T"' in out and Board(d).state == "pausing", (sec, out)
            assert Board(d).stop_reason() == "", (sec, "the card is still in flight")
            assert cap(["pick"], d)[0] == 0, sec
            code, out = cap(["pause", "now"], d)
            assert '"T" is in %s' % sec in out, (sec, out)
        d = repo(board("QA", "Other", state='pausing (2026-01-01) — after "T"'))
        assert "no longer in flight (Doing, Ready for review or QA)" in Board(d).stop_reason(), Board(d).stop_reason()
        code, out = cap(["pick"], d)
        assert code == 1 and '"Other" is now in QA' in out, out

        # the lead lock is held across a move
        d = repo(board("Doing"))
        write_lead(d, "T", "s1")
        lock = os.path.join(d, ".claude", "kanban-lead.d", "t")
        with open(lock, "rb") as f:
            before = f.read()
        assert cap(["move", "t", "qa"], d)[0] == 0
        with open(lock, "rb") as f:
            assert f.read() == before, "move leaves the lock alone"
        denied = lead_reason(d, Board(d), {"session_id": "s2"})
        assert denied and "owns the in-flight card" in denied and "(QA)" in denied, denied
        assert lead_reason(d, Board(d), {"session_id": "s1"}) is None

        # steps lookup and the add-card duplicate check see every in-flight column
        for sec in INFLIGHT:
            d = repo(board(sec))
            found = _steps_card(d, "t")
            assert found is not None and found.title == "T", sec
            try:
                add_card(d, "T", "words")
                assert False, "duplicate of a card in %s" % sec
            except BoardError as e:
                assert e.args[0] == "Another card already has that title.", e

        # remove_card_any, then approval to Blocked from each column and approve back to Backlog
        for sec in INFLIGHT:
            d = repo(board(sec, backlog=card("Next")))
            lines, gone, raw_block = remove_card_any(Board(d), "t")
            assert raw_block[0].startswith("- **T**"), raw_block
            assert gone.title == "T" and "**T**" not in lines and "**Next**" in lines, (sec, lines)
            try:
                remove_card_any(Board(d), "nope")
                assert False, "no such card"
            except BoardError:
                pass
            put(os.path.join(d, ".claude", "kanban.json"), json.dumps({"gates": ["ship"], "done": []}))
            code, out = cap(["approval", "t", "ship"], d)
            b = Board(d)
            assert code == 1 and "Blocked: T" in out, (sec, out)
            assert [c.title for c in b.cards("Blocked")] == ["T"] and b.inflight() == (None, ""), sec
            assert cap(["approve", "t", "ship"], d)[0] == 0, sec
            b = Board(d)
            top = b.cards("Backlog")[0]
            assert [c.title for c in b.cards("Backlog")] == ["T", "Next"] and top.field("Phase") == "build", sec
            assert "Approved (you" in top.text and not b.cards("Blocked"), sec
            # a blank line inside the card survives Blocked and approve
            d = repo(board(sec).replace("t.md`.\n", "t.md`.\n  Prompt: P.\n\n  More: Q.\n", 1))
            put(os.path.join(d, ".claude", "kanban.json"), json.dumps({"gates": ["ship"], "done": []}))
            assert cap(["approval", "t", "ship"], d)[0] == 1 and "P.\n\n  More: Q." in open(os.path.join(d, "backlog.md"), encoding="utf-8").read(), sec
            assert cap(["approve", "t", "ship"], d)[0] == 0 and "P.\n\n  More: Q." in open(os.path.join(d, "backlog.md"), encoding="utf-8").read(), sec
        code, out = cap(["approval", "other", "ship"], d)
        assert code == 2 and "not the card in flight" in out, (code, out)

        # metrics: Doing to Shipped is unchanged; a trip through Review and QA is still one span
        T0 = 1793491200
        ship = "- **T** — v0.1.0 (2026-11-02): done. Story: `docs/superpowers/cards/t.md`.\n"

        def commit(d, hours, body):
            put(os.path.join(d, "backlog.md"), body)
            env = dict(os.environ, GIT_AUTHOR_DATE="%d +0000" % (T0 + hours * 3600), GIT_COMMITTER_DATE="%d +0000" % (T0 + hours * 3600))
            subprocess.run(["git", "-C", d, "add", "-A"], check=True, env=env)
            subprocess.run(["git", "-C", d, "commit", "-q", "--allow-empty", "-m", "board"], check=True, env=env)

        for trail in (("Doing",), ("Doing", "QA", "Doing"), ("Doing", "Ready for review", "QA")):
            m = repo(board("", backlog=card("T")), pad=False)
            for hours, sec in enumerate(trail, 1):
                commit(m, hours, board(sec))
            commit(m, 12, board("", shipped=ship))
            w = flow_metrics(m, 30, now=T0 + 40 * 3600)["window"]
            assert w["shipped"]["n"] == 1 and w["cycle"]["n"] == 1 and w["cycle"]["median"] == 11 * 3600, (trail, w)
        assert METRICS_COLS == ("Backlog", "Doing", "Ready for review", "QA", "Blocked", "Shipped")
    finally:
        for d in dirs:
            shutil.rmtree(d, ignore_errors=True)
