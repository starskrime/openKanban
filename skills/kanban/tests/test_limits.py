"""Selftest: a card agent is not reused for another stage or card, and a card stops at its token or time limit."""

import json
import os
import shutil
import tempfile

from kanban.base import git, read_text
from kanban.cards import hold_card
from kanban.config import load_config
from kanban.flow import hold_reason, pick
from kanban.hooks import hook
from kanban.limits import saves
from kanban.model import Board
from kanban.watch import watch_rows

CARD = '- **%s** (asked 2026-11-01) — user: "x". Size: small. Phase: %s. Scratchpad: `docs/%s.md`.\n'


def _put(d, name, text):
    path = os.path.join(d, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def _board(d, phase, shipped=False, backlog=""):
    _put(d, "backlog.md", "# P\n\nBoard: running\n\n## Doing\n\n" + ("" if shipped else CARD % ("One", phase, "one")) + CARD % ("Two", "build", "two")
         + "\n## Backlog\n\n" + backlog + "\n## Blocked\n\n## Shipped\n")


def _repo(limits=None):
    d = os.path.realpath(tempfile.mkdtemp())
    git(d, "init", "-q", "-b", "main")
    for k, v in (("user.email", "t@example.com"), ("user.name", "t"), ("commit.gpgsign", "false")):
        git(d, "config", k, v)
    _put(d, ".claude/kanban.json", json.dumps(dict({"parallel": 2, "steps": False, "ready": [], "done": []}, **({} if limits is None else {"limits": limits}))))
    _put(d, "docs/one.md", "# S\n\n## Decisions\n\nnone\n")
    _put(d, "docs/two.md", "# S\n\n## Decisions\n\nnone\n")
    _board(d, "build")
    return d


def _turn(d, who, tokens, n, at=0):
    """One logged message, `at` minutes after midnight; the log writes a message once per block, so twice."""
    row = {"type": "assistant", "timestamp": "2026-11-01T%02d:%02d:00.000Z" % (at // 60, at % 60),
           "message": {"id": "m%d" % n, "usage": {"input_tokens": 1, "cache_read_input_tokens": tokens - 1, "output_tokens": 0}}}
    with open(os.path.join(d, ".git/log/subagents/agent-%s.jsonl" % who), "a", encoding="utf-8") as f:
        f.write((json.dumps(row) + "\n") * 2)


def _agent(d, who, card="one", kind="openkanban:card", said=None):
    _put(d, ".git/log/subagents/agent-%s.meta.json" % who, json.dumps({"agentType": kind, "description": said or "card:%s: lead" % card}))
    _turn(d, who, 1, 1)


def _call(d, who=None, tool="Bash", **asked):
    """The hook's refusal for a call of this agent (no who: the Lead's own call), "" when it passes."""
    call = {"tool_name": tool, "session_id": "s", "transcript_path": os.path.join(d, ".git", "log.jsonl"), "cwd": d, "tool_input": asked}
    out = (hook(d, dict(call, agent_id=who) if who else call) or {}).get("hookSpecificOutput", {})
    return out["permissionDecisionReason"] if out.get("permissionDecision") == "deny" else ""


def selftest_reuse():
    """SendMessage: a new stage or another card is refused; a nudge, an answer and any other agent pass."""
    d = _repo()

    def say(to, text="go on", card="one"):
        return _call(d, tool="SendMessage", to=to, summary="note", message="card:%s: %s" % (card, text))
    try:
        for who, kind in (("b1", "openkanban:card"), ("b2", "openkanban:card-ui"), ("r1", "openkanban:reviewer"), ("e1", "Explore")):
            _agent(d, who, kind=kind)
            assert _call(d, who, command="ls") == ""
        for who in ("b1", "b2", "r1", "e1", "nobody", "main", "../x"):
            assert say(who) == "", ("a nudge in its own stage, or another agent", who, say(who))
            assert _call(d, tool="SendMessage", to=who, summary="card:one: nudge", message="card: fix the header") == "", "words after card: are no card"
        assert "board.py brief two" in say("b1", card="two"), say("b1", card="two")
        assert say("e1", card="two") == "", "not a card agent"
        for phase in ("review", "fix", "qa"):  # the card went on
            _board(d, phase)
            for who in ("b1", "b2"):
                assert "board.py brief one" in say(who, "your next stage is fix, QA and ship"), (phase, who, say(who))
            assert "board.py brief one" in _call(d, tool="SendMessage", to="b1", message="other: next stage"), "other: is no way round"
            assert "board.py brief one" in say(" b1 "), "Claude Code trims the id"
            assert say("r1") == "" and say("e1") == ""
        _agent(d, "f1")
        assert _call(d, "f1", command="ls") == "" and say("f1") == ""
        _board(d, "ship")
        assert say("f1") == "", "fixes, QA and ship is one stage"
        _board(d, "build")
        assert say("f1") == "", "a red run sends the card back to Doing with the same agent"
        _agent(d, "n1")
        _board(d, "qa")
        assert say("n1") == "", "an agent that made no call yet is let through"
        _board(d, "", shipped=True)
        assert "board.py brief two" in say("f1", card="two") and "in flight" in _call(d, tool="SendMessage", to="f1", message="card:two: do this one now")
        os.remove(os.path.join(d, ".git/log/subagents/agent-f1.meta.json"))
        assert say("f1", card="two") == "", "unreadable: let through"
    finally:
        shutil.rmtree(d)


def selftest_unnamed_agents():
    """With one card in flight a card agent that names no card is that card's; any other unnamed agent is left alone."""
    d = _repo({"tokens": 1000, "minutes": 0})
    one = "# P\n\nBoard: running\n\n## Doing\n\n%s\n## Backlog\n\n## Blocked\n\n## Shipped\n"
    try:
        _put(d, "backlog.md", one % (CARD % ("One", "build", "one")))
        for who, kind, said in (("c1", "openkanban:card", "build it"), ("c2", "openkanban:card", "card: fix the header"), ("c3", "openkanban:card", "other: size test"),
                                ("e1", "Explore", "find the parser"), ("e2", "Explore", "card: fix the header"), ("t1", "general-purpose", "card:one: tests"),
                                ("r1", "openkanban:reviewer", "card:one: review")):
            _agent(d, who, kind=kind, said=said)
            assert _call(d, who, command="ls") == "", who
            _turn(d, who, 1000, 2)
        for who, stopped in (("c1", True), ("c2", True), ("t1", True), ("c3", False), ("e1", False), ("e2", False), ("r1", False)):
            assert bool(_call(d, who, command="npm test")) == stopped, (who, _call(d, who, command="npm test"))
        for kind, said, refused in (("openkanban:card", "go on", True), ("openkanban:card", "card: fix the header", True), ("general-purpose", "card:one: tests", True),
                                    ("openkanban:reviewer", "card:one: review", False), ("Explore", "find the parser", False), ("Explore", "other: x", False)):
            assert bool(_call(d, tool="Agent", description=said, prompt="p", subagent_type=kind)) == refused, (kind, said)
        _put(d, "backlog.md", one % (CARD % ("Two", "build", "two")))
        assert _call(d, "c1", command="npm test") == "", "its card left flight"
        assert "no longer in flight" in _call(d, tool="SendMessage", to="c1", message="now this one"), "it stays the first card's agent"
        assert not os.path.exists(os.path.join(d, ".git/kanban-spend/two/c1.json"))
    finally:
        shutil.rmtree(d)


def selftest_saving():
    """At the limit a command passes only when it saves and every part of it is git, board.py or plain text work."""
    for ok in ("git add -A && git commit -m wip", "cd /x/git/app && git status --short | head -5; git log -1 2>&1", "git -C /x commit -qm 'fix (limit); npm test'",
               "git commit -m \"$(cat <<'EOF'\nwip(kanban): limit \u2014 it's saved; npm test\n\nCo-Authored-By: x\nEOF\n)\"", 'python3 "/p/board.py" move one review', 'B="/p q/board.py"; python3 "$B" verify',
               "echo .env >> .git/info/exclude", "cat >> docs/scratchpads/one.md <<'EOF'\n- npm test; it's red\nEOF\ngit add docs", "sed -n '1,40p' /p/card.md",
               "# save\ngit add a \\\n  b\ngit push", "for f in a b; do git add $f; done", "(cd /x && git stash list) || true", "GIT_EDITOR=true git rebase --continue", "/usr/bin/git diff | grep -c x"):
        assert saves(ok), ok
    for no in ("cd /Users/x/git/app && npm test", "cd ~/git/app; npm test", "git status; npm test", "git status && npm test", "npm test | git hash-object --stdin", "git status\nnpm test",
               "npm test # git", "git status & npm test", 'git commit -m "$(npm test)"', "python3 /p/board.py selftest watch", "python3 /p/board.py verify; pytest", "pytest git", "echo git", "ls /x/git",
               "", "git commit -m 'open", "bash -c 'git status; npm test'", "npm test > docs/scratchpads/one.md"):
        assert not saves(no), no


def selftest_limits():
    """A card stops at its limit over all its agents, can save, and goes on only with the Lead's written direction, twice."""
    d = _repo({"tokens": 1000, "minutes": 60})

    def lead(kind="openkanban:card"):
        return _call(d, tool="Agent", description="card:one: go", prompt="p", subagent_type=kind)

    def row(**k):
        return next(r for r in watch_rows(d, sle=False, **k) if r["slug"] == "one")

    def work(who):
        return _call(d, who, command="npm test")
    try:
        _agent(d, "a1")
        _agent(d, "r1", kind="openkanban:reviewer")
        _agent(d, "x1", card="two")
        _turn(d, "a1", 600, 2)
        _turn(d, "r1", 300, 2)
        _turn(d, "x1", 900, 2)
        for who in ("r1", "x1", "a1", "a1"):
            assert work(who) == "", who
        assert row()["tokens"] == 902 and row()["verdict"] == "ok", ("each message counts once, over all agents of the card", row())
        _turn(d, "a1", 200, 3)
        assert "limit" in work("a1") and "Save for a pause" in work("a1"), work("a1")
        assert work("x1") == "" == _call(d, "r1", tool="Grep", pattern="x"), "another card, and a reviewer, go on"
        for ok in (dict(command="git add -A && git commit -m wip"), dict(command='python3 "/p/board.py" ship one'), dict(tool="Read", file_path=os.path.join(d, "docs/one.md")),
                   dict(tool="Edit", file_path=os.path.join(d, "backlog.md"), old_string="a", new_string="b")):
            assert _call(d, "a1", **ok) == "", ("saving passes", ok)
        assert _call(d, "a1", command="python3 board.py selftest watch"), "a test run is not saving"
        assert _call(d, "a1", tool="Read", file_path="/tmp/shot.png"), "one more picture is not saving"
        # a ship is never cut off
        _board(d, "ship")
        assert work("a1") == ""
        _board(d, "build")
        _put(d, ".git/kanban-shipping", "%d\tOne" % os.getpid())
        assert work("a1") == ""
        os.remove(os.path.join(d, ".git/kanban-shipping"))
        # the Lead hears of an agent that goes on past the limit
        assert work("a1") and row()["verdict"] == "over limit"
        stop = json.loads(read_text(os.path.join(d, ".git/kanban-spend/one/.limit")))
        now = stop["last"]
        assert row(since=now - 1, now=now)["verdict"] == "ok", "it is saving"
        _put(d, ".git/kanban-spend/one/.limit", json.dumps(dict(stop, first=now - 400)))
        assert row(since=now - 1, now=now)["verdict"] == "over limit"
        stop = json.loads(read_text(os.path.join(d, ".git/kanban-spend/one/.limit")))
        _put(d, ".git/kanban-spend/one/.limit", json.dumps(dict(stop, last=now - 200)))
        assert _call(d, "a1", command="git status") == "" and row(since=now - 1, now=now)["verdict"] == "over limit", "a saving call is recorded too"
        # the next agent needs the Lead's direction; the reviewer does not
        assert "my call (limit 1)" in lead() and "other:" not in lead(), lead()
        assert lead("openkanban:reviewer") == ""
        _put(d, "docs/one.md", "## Decisions\n\n- my call (limit 1): only the parser — why: x\n")
        assert lead() == ""
        _agent(d, "a2")
        _turn(d, "a2", 400, 2)
        assert work("a2") == "", "half a limit more"
        _turn(d, "a2", 200, 3)
        assert "limit" in work("a2") and "my call (limit 2)" in lead(), lead()
        _put(d, "docs/one.md", "## Decisions\n\n- my call (limit 1): x\n- my call (limit 2): ship what is proven\n")
        assert lead() == "" and work("a2") == ""
        _turn(d, "a2", 600, 4)
        assert "limit" in work("a2") and "HOLD" in lead() and "HOLD" in lead(), "no agent after the third stop"
        _board(d, "ship")
        assert lead() == "", "a ship whose agent died is finished"
        # picked again after an approval or Blocked: the count stands; after a HOLD it starts at zero, and the old directions are used up
        used = row()["tokens"]

        def repick(card, picks=0):
            _board(d, "", shipped=True, backlog=card)
            git(d, "add", "-A")
            git(d, "commit", "-qm", "x")
            assert pick(Board(d)) == picks
        repick(CARD % ("One", "build", "one"))
        assert row()["tokens"] == used and "HOLD" in lead(), "no HOLD, no fresh start"
        held = (CARD % ("One", "build", "one")).rstrip() + " HOLD: stopped at its limit 3 times.\n"
        own_line = (CARD % ("One", "build", "one")) + "  HOLD: stopped at its limit 3 times.\n"  # as a live Lead wrote it
        for who, by_hand, held in (("a3", True, held), ("a4", False, held), ("a5", False, own_line)):
            repick(held)  # goes on with the other card
            assert hold_reason(Board(d).cards("Backlog")[0]) == "stopped at its limit 3 times"
            if by_hand:
                repick(CARD % ("One", "build", "one"))
            else:
                hold_card(d, "one", release=True)
                assert pick(Board(d)) == 0
            assert row()["tokens"] == 0 and lead() == ""
            _agent(d, who)
            _turn(d, who, 1100, 2)
            assert "limit" in work(who) and "my call (limit 1)" in lead(), ("an old direction opens nothing", lead())
            _put(d, "docs/one.md", read_text(os.path.join(d, "docs/one.md")) + "- my call (limit 1): only the reader %s\n" % who)
            assert lead() == ""
            _turn(d, who, 600, 3)
            assert work(who) and "my call (limit 2)" in lead(), "nor the old second one"
        # a new card with the name of an old one
        _put(d, ".git/kanban-spend/one/zz.json", '{"tokens": 5000}')
        repick((CARD % ("One", "intake", "one")).replace(" Scratchpad: `docs/one.md`.", ""))
        assert row()["tokens"] == 0
    finally:
        shutil.rmtree(d)


def selftest_limit_time_and_faults():
    """Working minutes count without long gaps, and nothing that is missing or broken blocks a call."""
    d = _repo({"tokens": 0, "minutes": 60})
    try:
        _agent(d, "a1")
        _turn(d, "a1", 10 ** 9, 2, at=600)
        assert _call(d, "a1", command="npm test") == "", "tokens: 0 is no limit, and a night's pause is 10 minutes"
        for n in range(6):
            _turn(d, "a1", 5, 10 + n, at=609 + n * 9)
        assert "minutes" in _call(d, "a1", command="npm test"), "over 60 worked minutes"
        for bad in ("x", {}, {"tokens": "many", "minutes": -1}, {"tokens": True}):
            _put(d, ".claude/kanban.json", json.dumps({"parallel": 2, "limits": bad}))
            assert "of 20M tokens" in _call(d, "a1", command="npm test"), ("a bad value: the default", bad)
    finally:
        shutil.rmtree(d)
    d = _repo()
    try:
        assert load_config(d)["limits"] == {"tokens": 20000000, "minutes": 240}, "an old kanban.json gets the defaults"
        _agent(d, "a1")
        with open(os.path.join(d, ".git/log/subagents/agent-a1.jsonl"), "a", encoding="utf-8") as f:
            f.write('not json\n[1]\n{"message": 3}\n{"type": "assistant", "message": {"usage": null, "id": "z"}}\n{"half a li')
        assert _call(d, "a1", command="npm test") == ""
        for name in ("a1.json", ".limit"):
            _put(d, ".git/kanban-spend/one/" + name, '{"tokens": "x", "at": []}')
            assert _call(d, "a1", command="npm test") == "", name
            assert _call(d, tool="Agent", description="card:one: go", prompt="p", subagent_type="openkanban:card") == "", name
            assert [r["slug"] for r in watch_rows(d, sle=False)] == ["one", "two"], name
        os.remove(os.path.join(d, ".git/log/subagents/agent-a1.jsonl"))
        assert _call(d, "a1", command="npm test") == "" and _call(d, "gone", command="npm test") == ""
    finally:
        shutil.rmtree(d)
