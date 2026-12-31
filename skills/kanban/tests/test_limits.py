"""Selftest: a card agent is not reused for another stage or card, a card stops at its token or time limit, and so do its UI checks."""

import contextlib
import io
import json
import os
import shutil
import tempfile

from kanban.base import BoardError, git, read_text
from kanban.cards import hold_card, move_card, unread_events
from kanban.config import load_config
from kanban.flow import hold_reason, pick
from kanban.hooks import hook
from kanban.limits import BROWSER, looks, naps, saves
from kanban.model import Board, ship_lock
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
               "# save\ngit add a \\\n  b\ngit push", "for f in a b; do git add $f; done", 'SHA=$(git rev-parse HEAD); echo "$SHA" >> docs/scratchpads/one.md', 'SHA="$(git rev-parse HEAD)" && echo "- [x] a ${SHA}" >> docs/one.md', "(cd /x && git stash list) || true", "GIT_EDITOR=true git rebase --continue", "/usr/bin/git diff | grep -c x"):
        assert saves(ok), ok
    for no in ("cd /Users/x/git/app && npm test", "cd ~/git/app; npm test", "git status; npm test", "git status && npm test", "npm test | git hash-object --stdin", "git status\nnpm test",
               "npm test # git", "git status & npm test", 'git commit -m "$(npm test)"', "python3 /p/board.py selftest watch", "python3 /p/board.py verify; pytest", "pytest git", "echo git", "ls /x/git",
               "", "X=$(npm test); git status", "X=$(echo npm test); $X; git status", "git commit -m 'open", "bash -c 'git status; npm test'", "npm test > docs/scratchpads/one.md"):
        assert not saves(no), no


def selftest_looks():
    """What counts as looking at the running app, and as a short sleep: everyday commands are neither."""
    d = _repo()
    out = os.path.realpath(tempfile.mkdtemp())
    try:
        _put(out, "qa.sh", "xcrun simctl io $1 screenshot a.png\n")
        _put(out, "shot.mjs", "await page.screenshot({path: 'a.png'})\n")
        _put(out, "own.mjs", "import {open} from './lib.mjs'\nprocess.stdout.write('x')\nawait page.screenshot({path: 'a.png'})\n")
        _put(out, "all.sh", "xcodebuild build\nxcrun simctl launch booted x\n")
        _put(out, "sum.py", "print(1)\n")
        _put(d, "scripts/test.sh", "xcrun simctl launch booted x\n")
        for yes in ("xcrun simctl io booted screenshot a.png", "cd /x && U=1; xcrun simctl launch $U com.x -demo 2>&1 | tail -1", "/usr/bin/xcrun simctl openurl booted https://x", "timeout 60 xcrun simctl io booted recordVideo a.mov",
                    "screencapture -x a.png", "adb -s e1 exec-out screencap -p > a.png", "npx playwright screenshot http://localhost:3000 a.png", "npx -y playwright screenshot x a.png", "bash %s/qa.sh booted" % out, "%s/qa.sh booted" % out,
                    "S=%s; cd $S; node shot.mjs" % out, "node %s/own.mjs > a.out" % out, "cat > a.txt <<'E'\nx\nE\nsh %s/qa.sh" % out,
                    # the look is in the command's own text, or in a script it has just written
                    "python3 - <<'E'\npage.screenshot(path='a.png')\nE", "python3 - <<'E'\nimport subprocess\nsubprocess.run('xcrun simctl io booted screenshot a.png'.split())\nopen('a.txt', 'w').write('ok')\nE", "node -e \"await page.screenshot({path: 'a.png'})\"", "bash -c 'chrome -screenshot a.png'", "bash -c 'chrome --screenshot=a.png'",
                    "python3 -c \"from playwright.sync_api import sync_playwright as s; open('a.png', 'wb').write(s().start().chromium.launch().new_page().screenshot())\"",
                    "node -e \"const w = new WebSocket(u); w.send('Page.captureScreenshot'); fs.writeFileSync('a.png', d)\"", "bash -lc 'xcrun simctl io booted screenshot a.png'", "cat <<E | bash\nxcrun simctl io booted screenshot a.png\nE",
                    "P=%s; cat > $P/new.sh <<'E'\nxcrun simctl io booted screenshot a.png\nE\nchmod +x $P/new.sh; $P/new.sh" % out, "cd %s && cat <<'E' > sum.py\npage.screenshot()\nE\npython3 sum.py" % out,
                    "echo 'screencapture -x a.png' > %s/new.sh; sh %s/new.sh" % (out, out), "tee %s/new.sh <<E\nscreencapture a.png\nE\nsh %s/new.sh" % (out, out), '"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --screenshot=a.png http://x'):
            assert looks(d, "Bash", {"command": yes}, d) == "look", yes
        for both in ("xcodebuild build -quiet && xcrun simctl launch booted x", "npm run build; npx playwright screenshot x a.png", "bash %s/all.sh" % out):
            assert looks(d, "Bash", {"command": both}, d) == "build", both
        for no in ("npm test", "npx playwright test", "npx playwright test --headed e2e/a.spec.ts", "xcodebuild test -scheme A -destination 'platform=iOS Simulator'", "xcrun simctl boot X", "xcrun simctl shutdown all", "xcrun simctl list devices",
                   "xcrun simctl install booted a.app", "grep -rn 'simctl io' scripts", "git commit -m 'simctl io screenshot'", "echo xcrun simctl io", "cat > %s/qa.sh <<'E'\nxcrun simctl io booted screenshot a.png\nE" % out, "cat %s/qa.sh" % out,
                   "scripts/test.sh", "bash scripts/test.sh", "python3 %s/sum.py" % out, "bash %s/gone.sh" % out, "git commit -m 'open", "python3 -c 'print(1)'", "adb install a.apk", "pytest tests/test_screenshot.py", "curl http://x/screenshot", "bash", "", "./gradlew test",
                   "pytest --browser chromium --screenshot only-on-failure", "python3 -m pytest --browser chromium --screenshot=on", "bash -c 'pytest --browser chromium --screenshot only-on-failure'",
                   "cat > %s/notes.md <<'E'\nxcrun simctl io booted screenshot a.png\nE\npython3 %s/sum.py" % (out, out), "cat > %s/qa.sh <<'E'\nnpm test\nE\nbash %s/qa.sh" % (out, out),
                   "git commit -F - <<'E'\nsimctl io screenshot\nE\nnpm test", "python3 - <<'E'\nprint(1)\nE", "echo $((1 << 2)); npm test",
                   "python3 - <<'E'\np = 'docs/one.md'\nopen(p, 'a').write('- shots: xcrun simctl io, page.screenshot()')\nE", "cat <<'E'\nsimctl io booted\nE\npython3 %s/sum.py" % out,
                   "bash -c 'cd .claude/worktrees/add-screenshot-button && npm test'", "python3 -c \"open('docs/a.md', 'a').write('simctl io')\""):
            assert looks(d, "Bash", {"command": no}, d) == "", no
        assert looks(d, "Read", {"file_path": "/x/a.PNG"}) == "look" and looks(d, "Read", {"file_path": "/x/a.svg.md"}) == looks(d, "Read", {}) == looks(d, "Edit", {"file_path": "a.png"}) == ""
        assert looks(d, "mcp__playwright__browser_click", {}) == "look" and looks(d, "mcp__github__get_issue", {}) == ""
        for yes in ("sleep 30", "sleep 45; tail -5 /x/log", "cd /x; sleep 20 && cat out.txt | tail -3", "sleep 60; gh run view 1", "date; sleep 5; pgrep -f build"):
            assert naps(yes), yes
        for no in ("until grep -q done log; do sleep 5; done; tail log", "for i in 1 2 3; do sleep 5; done", "npm start & sleep 2; curl localhost:3000", "sleep 2; npm test", "sleep 1; git push", "echo sleep 5", "tail log", "", "sleep 5; python3 a.py", "sleep '"):
            assert not naps(no), no
    finally:
        shutil.rmtree(d)
        shutil.rmtree(out)
    plugin = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    tools = read_text(os.path.join(plugin, "agents/card-ui.md")).split("\ntools:")[1].split("\n")[0]
    browsers = [t.strip()[:-1] for t in tools.split(",") if "mcp__" in t]
    assert browsers and all(BROWSER.match(b) for b in browsers), browsers
    hooked = [h["matcher"] for h in json.loads(read_text(os.path.join(plugin, "hooks/hooks.json")))["hooks"]["PreToolUse"]]
    assert BROWSER.pattern in hooked, "hooks.json hooks the browsers the code counts"


def selftest_ui_minutes():
    """The UI checks of a card stop at their minutes, over all its agents; everything else goes on, and a second short sleep in a row is sent to one call."""
    d = _repo()
    n = [100]

    def log(who, at, kind, *blocks, mid=None):
        n[0] += 1
        row = {"type": kind, "cwd": d, "timestamp": "2026-11-01T01:%02d:%02d.000Z" % divmod(at, 60), "message": {"id": mid or "u%d" % n[0], "content": list(blocks)}}
        with open(os.path.join(d, ".git/log/subagents/agent-%s.jsonl" % who), "a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")

    def use(who, at, end, tool="Bash", **asked):
        log(who, at, "assistant", {"type": "tool_use", "name": tool, "input": asked})
        log(who, end, "user", {"type": "tool_result", "content": "ok"})

    def ui(who):
        assert _call(d, who, command="ls") == ""
        return json.loads(read_text(os.path.join(d, ".git/kanban-spend/one/%s.json" % who)))["ui"]
    shot = "xcrun simctl io booted screenshot a.png"
    try:
        for who, card, kind in (("a1", "one", "openkanban:card"), ("a2", "one", "openkanban:card-ui"), ("r1", "one", "openkanban:reviewer"), ("x1", "two", "openkanban:card-ui")):
            _agent(d, who, card=card, kind=kind)
        use("a1", 0, 100, command=shot)
        assert ui("a1") == 100
        log("a1", 110, "assistant", {"type": "text", "text": "I see"})
        use("a1", 300, 500, command="npm test")
        assert ui("a1") == 130, ("a reaction counts at most 30 s, a test run not at all", ui("a1"))
        use("a1", 510, 900, command="xcodebuild build && " + shot)
        use("a1", 910, 920, tool="Read", file_path="/x/a.png")
        log("a1", 1500, "user", {"type": "text", "text": "a nudge much later"})
        use("a1", 1510, 1520, command="ls")
        assert ui("a1") == 170, ("building is not checking, and an idle agent does not look", ui("a1"))
        log("a1", 1521, "api-request-blob", {"type": "tool_use", "name": "Bash", "input": {"command": shot}})  # Claude Code logs what it sent, old calls too
        log("a1", 1540, "assistant", {"type": "text", "text": "done"})
        assert ui("a1") == 170, ("a repeated row is no call", ui("a1"))
        use("a2", 0, 129, tool="mcp__playwright__browser_snapshot")
        log("a2", 129, "assistant", {"type": "tool_use", "name": "Bash", "input": {"command": "ls"}})
        assert ui("a2") == 129 and _call(d, "a2", command=shot) == "", "a second short of 5 minutes"
        use("a2", 200, 201, tool="Read", file_path="/x/a.png")
        for who in ("a2", "a1"):
            for look in (dict(command=shot), dict(tool="Read", file_path="/x/a.png"), dict(tool="mcp__playwright__browser_click", element="x"), dict(command="xcodebuild build && " + shot)):
                why = _call(d, who, **look)
                assert "5.0 of 5 minutes" in why and "Not proven:" in why and "ask nobody" in why, (who, look, why)
            for ok in (dict(command="npm test"), dict(command="xcodebuild build"), dict(command="git commit -m wip"), dict(command="xcrun simctl shutdown all"), dict(tool="Read", file_path=os.path.join(d, "docs/one.md")),
                       dict(tool="mcp__github__get_issue"), dict(tool="Edit", file_path="/x/a.py", old_string="a", new_string="b")):
                assert _call(d, who, **ok) == "", (who, ok)
        for who in ("r1", "x1", None):  # the reviewer, another card, and the Lead who looks at the early picture
            assert _call(d, who, command=shot) == _call(d, who, tool="Read", file_path="/x/a.png") == _call(d, who, tool="mcp__playwright__browser_click") == "", who
        _put(d, "backlog.md", read_text(os.path.join(d, "backlog.md")).replace("Board: running", "Board: paused"))
        assert _call(d, tool="mcp__playwright__browser_click") == "", "a browser outside the board works while it is paused"
        _board(d, "build")
        for limits, refused in (({"ui_minutes": 0}, False), ({"ui_minutes": 6}, False), ({"ui_minutes": "x"}, True), ({"tokens": 0}, True), ({"ui_minutes": 4}, True), (3, True)):
            _put(d, ".claude/kanban.json", json.dumps({"parallel": 2, "limits": limits}))
            assert bool(_call(d, "a1", command=shot)) == refused, limits
        _board(d, "", shipped=True)
        assert _call(d, "a1", command=shot) == "", "a card that left flight"
        _board(d, "build")
        # waiting
        nap = "sleep 30; tail -3 /x/log"
        assert _call(d, "x1", command=nap) == "" and "timeout" in _call(d, "x1", command=nap) and _call(d, "x1", command="sleep 9"), "still the second in a row"
        assert _call(d, "x1", command="until grep -q done /x/log; do sleep 5; done") == "" and _call(d, "x1", command=nap) == "", "a loop is the way, and clears it"
        assert _call(d, "x1", command="npm test") == "" and _call(d, "x1", command=nap) == ""
        for between, refused in ((dict(tool="Edit", file_path="/x/a.py"), False), (dict(command=nap), True)):  # the hook sees no Edit, the log does
            assert _call(d, "x1", command="ls") == _call(d, "x1", command=nap) == ""
            use("x1", 700, 701, **between)
            assert bool(_call(d, "x1", command=nap)) == refused, between
        assert _call(d, command=nap) == _call(d, command=nap) == "", "the Lead and sessions without a card"
        _put(d, ".git/kanban-spend/one/a1.json", '{"ui": "x", "look": 3, "naps": []}')
        assert _call(d, "a1", command=shot) == _call(d, "a1", command=nap) == "", "a broken file blocks nothing"
    finally:
        shutil.rmtree(d)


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
        # but never while it ships, nor while its ship waits for another card's
        _put(d, ".git/kanban-shipping", "%d\tOne" % os.getpid())
        assert row(since=now - 1, now=now)["verdict"] == row()["verdict"] == "ok", "stopped in the middle of a merge"
        _put(d, ".git/kanban-shipping", "%d\tTwo" % os.getpid())
        assert row(since=now - 1, now=now)["verdict"] == "over limit"
        assert _call(d, "a1", command='B="/p/board.py"; python3 "$B" ship one') == "" and row(since=now - 1, now=now)["verdict"] == "ok", "its ship waits"
        os.remove(os.path.join(d, ".git/kanban-shipping"))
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


def selftest_third_stop():
    """The last stop, a third stuck verdict and a second thrash need no user: the run goes on with the smaller card, also on a budget of 1, and uncommitted work is not left behind."""
    d = _repo({"tokens": 1000, "minutes": 0})
    top = "# P\n\nBoard: running (2026-11-01) \u2014 cards left: %d\n\n## Doing\n\n%s\n## Backlog\n\n%s\n## Blocked\n\n## Shipped\n"
    one, small = CARD % ("One", "build", "one"), '- **Small** (asked 2026-11-01) \u2014 user: "x". Size: ?. Phase: intake.\n'
    held = one.rstrip() + " HOLD: stopped at its limit 3 times.\n"

    def stopped(stops=2, tokens=1000):
        _put(d, ".git/kanban-spend/one/a1.json", json.dumps({"tokens": tokens}))
        _put(d, ".git/kanban-spend/one/.limit", json.dumps({"stops": stops, "allowed": [1000, 0]}))

    def picked(left, doing, backlog):
        """(pick's answer, titles in flight, cards left)"""
        _put(d, "backlog.md", top % (left, doing, backlog))
        git(d, "add", "-A")
        git(d, "commit", "-qm", "x")
        code, board = pick(Board(d)), Board(d)
        return code, [c.title for c in board.doing_all], board.cards_left

    def lead():
        return _call(d, tool="Agent", description="card:one: go", prompt="p", subagent_type="openkanban:card")
    try:
        _put(d, "backlog.md", top % (0, one, ""))
        _put(d, ".gitignore", ".claude/worktrees/\n")
        git(d, "add", "-A")
        git(d, "commit", "-qm", "x")
        tree = os.path.join(d, ".claude/worktrees/one")
        git(d, "worktree", "add", "-q", "-b", "feat/one", tree)
        stopped()
        assert "HOLD" in lead() and "top of the Backlog" in lead() and "uncommitted" not in lead(), lead()
        _put(tree, "new.py", "x = 1\n")
        assert "uncommitted" in lead() and tree in lead() and "wip(kanban): limit" in lead() and "info/exclude" in lead(), lead()
        assert picked(0, "", held + small) == (0, ["Small"], 0), "a --cards 1 run goes on with the smaller card"
        assert picked(0, "", held + small)[:2] == (1, []), "the slot comes back once"
        stopped()
        two = CARD % ("Two", "build", "two")
        assert picked(0, two, held + small) == (0, ["Small", "Two"], 0), "beside another card, at the budget's end"
        for stops, tokens in ((0, 1000), (1, 1000), (2, 900)):
            stopped(stops, tokens)
            assert picked(0, "", held + small)[:2] == (1, []), ("held for another reason", stops, tokens)
        _put(d, ".git/kanban-spend/one/.limit", '{"stops": "x"}')
        assert picked(1, "", held + small) == (0, ["Small"], 0), "a broken file blocks nothing"
        for why in ("stuck 3 times in build", "thrashed 2 times in build", "Stuck 4 times"):  # far under its limit, no stop before
            out = held.replace("stopped at its limit 3 times", why)
            shutil.rmtree(os.path.join(d, ".git/kanban-spend/one"), ignore_errors=True)
            _agent(d, "s1")
            _put(d, "backlog.md", top % (0, one, ""))
            assert _call(d, "s1", command="ls") == ""
            assert picked(0, "", out + small) == (0, ["Small"], 0), ("a --cards 1 run goes on", why)
            _call(d, "s1", command="ls")  # an agent that was not stopped
            assert picked(0, "", out + small)[:2] == (1, []), ("the slot comes back once", why)
            stopped(0, 10)
            assert picked(0, "", held.replace("stopped at its limit 3 times", "wait for me") + small)[:2] == (1, []), "the user's own HOLD"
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
        assert load_config(d)["limits"] == {"tokens": 20000000, "minutes": 240, "ui_minutes": 5}, "an old kanban.json gets the defaults"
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


def selftest_taken_out():
    """The user takes a card out of flight on the web board: its agent only saves, no new one starts, its place is free, and it comes back where it was."""
    out = " HOLD: taken out by the user."

    def titles(d):
        return {sec: [c.title for c in Board(d).cards(sec)] for sec in ("Doing", "Ready for review", "QA", "Backlog", "Blocked")}

    def refused(d, *args, **kw):
        before = read_text(os.path.join(d, "backlog.md"))
        try:
            move_card(d, *args, **kw)
        except BoardError as e:
            assert read_text(os.path.join(d, "backlog.md")) == before, "a refusal changes nothing"
            return e.code, str(e)
        raise AssertionError("not refused: %r" % (args,))

    def picked(d):
        with contextlib.redirect_stdout(io.StringIO()) as said:
            pick(Board(d))
        return said.getvalue()

    d = _repo()
    try:
        _board(d, "build", backlog=CARD % ("Next", "intake", "next"))
        _put(d, "docs/superpowers/scratchpads/one.md", "# S\n\n## Branch\nfeat/one\n\n## Step\n6 Build\n")
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        tree = os.path.join(d, ".claude", "worktrees", "one")
        git(d, "worktree", "add", "-q", "-b", "feat/one", tree)
        _put(tree, "half.txt", "not committed")
        for who, card, kind in (("a1", "one", "openkanban:card"), ("r1", "one", "openkanban:reviewer"), ("a2", "two", "openkanban:card")):
            _agent(d, who, card, kind)
            assert _call(d, who, command="npm test") == ""

        assert refused(d, "One", "backlog-top")[0] == 409, "only the web, which names the column, takes a card out of flight"
        assert refused(d, "One", "backlog", "qa") == (409, "The board changed; try again."), "a stale page"
        assert refused(d, "Next", "doing", "backlog")[1] == "unknown column", "nothing is moved into flight"
        with ship_lock(d, title="One"):
            code, why = refused(d, "One", "backlog", "doing")
            assert code == 409 and "shipping" in why, why
            assert refused(d, "One", "blocked", "doing", "later") == (code, why)
            assert refused(d, "Two", "backlog", "doing") == (code, why) and '"One"' in why, "its ship holds the board lock, so another card would wait for minutes"
            move_card(d, "Next", "blocked", "backlog", "later")
        git(d, "reset", "-q", "--hard", "HEAD~1")
        unread_events(d)

        # a full board: the card leaves for the Backlog, its place goes to the next card
        assert "Next" not in picked(d) and len(Board(d).inflight_all()) == 2
        move_card(d, "One", "backlog", "doing")
        card = Board(d).cards("Backlog")[-1]
        assert card.title == "One" and card.hold and hold_reason(card) == "taken out by the user", card.text
        assert card.field("Phase") == "build" and card.field("Branch") == "feat/one" and card.scratchpad == "docs/one.md", card.text
        said = unread_events(d)
        assert '"One" taken out of Doing by the user' in said and "do not dispatch it again" in said, said
        assert read_text(os.path.join(tree, "half.txt")) == "not committed" and git(d, "rev-parse", "-q", "--verify", "refs/heads/feat/one").returncode == 0
        for who in ("a1", "r1"):
            why = _call(d, who, command="npm test")
            assert "no longer in flight" in why and "Save for a pause" in why and "Backlog" in why, why
        assert _call(d, "a1", command="git add -A && git commit -qm wip") == "" and _call(d, "a1", tool="Read", file_path="/x/card.md") == ""
        for no in ("git merge feat/one", "git -C %s push origin main" % d, "git commit -qam wip && git push"):
            assert "not push or merge" in _call(d, "a1", command=no), no
        assert _call(d, "a1", command="git -C %s commit -qam 'wip: merge the lists'" % tree) == "" and _call(d, "a2", command="git push") == ""
        assert _call(d, "a2", command="npm test") == "", "the other card goes on"
        assert "board.py pick" in _call(d, tool="Agent", description="card:one: lead", prompt="p", subagent_type="openkanban:card"), "not dispatched again"
        assert 'Next: "Next"' in picked(d)
        assert titles(d) == {"Doing": ["Next", "Two"], "Ready for review": [], "QA": [], "Backlog": ["One"], "Blocked": []}, titles(d)

        # released: it goes on from its branch
        move_card(d, "Next", "blocked", "doing", "later")
        hold_card(d, "one", release=True)
        assert 'Resume: "One" (Phase: build)' in picked(d)
        assert "HOLD" not in Board(d).text and _call(d, "a1", command="npm test") == ""

        # a ship that failed after its merge is finished, not taken out
        git(tree, "add", "-A")
        git(tree, "commit", "-qm", "work")
        with_branch = CARD % ("One", "qa", "one") + "\n## Backlog\n\n## Blocked\n\n## Shipped\n"
        _put(d, "backlog.md", "# P\n\nBoard: running\n\n## Doing\n\n## QA\n\n" + with_branch)
        git(d, "commit", "-qam", "one in QA")
        git(d, "merge", "-q", "--no-edit", "feat/one")
        for to in ("backlog", "blocked"):
            code, why = refused(d, "One", to, "qa", "later")
            assert code == 409 and "already merged into main" in why and "finish the ship" in why, why
        git(d, "reset", "-q", "--hard", "HEAD~1")

        # to Blocked, from each column in flight, and with nothing written on its card yet
        for sec in ("Doing", "Ready for review", "QA"):
            _put(d, "backlog.md", "# P\n\nBoard: running\n\n## Doing\n\n" + ("" if sec == "Doing" else "## %s\n\n" % sec) + CARD % ("One", "intake", "one") + "\n## Backlog\n\n## Blocked\n\n## Shipped\n")
            git(d, "commit", "-qam", "one in " + sec)
            frm = {"Doing": "doing", "Ready for review": "review", "QA": "qa"}[sec]
            assert refused(d, "One", "blocked", frm) == (400, "Say what the card waits for.")
            move_card(d, "One", "blocked", frm, "a key")
            assert titles(d)["Blocked"] == ["One"] and Board(d).cards("Blocked")[0].text.split("\n")[0].endswith("Waits on user: a key.")
            assert "Blocked" in _call(d, "a1", command="npm test") and picked(d).startswith("Nothing to pick")
        assert out.strip() not in Board(d).text
        _put(d, "backlog.md", Board(d).text + "\n")
        assert refused(d, "One", "backlog", "blocked")[0] == 409, "uncommitted backlog.md"
    finally:
        shutil.rmtree(d)

    # one card at a time, and an agent that names no card: it stays the card's that left, also after the next pick, and no slot comes back for that card
    d = _repo({"tokens": 1000, "minutes": 0})
    try:
        _put(d, "backlog.md", "# P\n\nBoard: running (2026-11-01) \u2014 cards left: 1\n\n## Doing\n\n" + CARD % ("One", "build", "one") + "\n## Backlog\n\n" + CARD % ("Next", "intake", "next") + "\n## Blocked\n\n## Shipped\n")
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        _agent(d, "c1", said="build it")
        assert _call(d, "c1", command="npm test") == ""
        _turn(d, "c1", 1000, 2)
        _call(d, "c1", command="ls")
        _put(d, ".git/kanban-spend/one/.limit", json.dumps({"stops": 2, "allowed": [1000, 0]}))
        move_card(d, "One", "backlog", "doing")
        assert 'Next: "Next"' in picked(d) and Board(d).cards_left == 0, Board(d).line
        assert "no longer in flight" in _call(d, "c1", command="npm test") and not os.path.exists(os.path.join(d, ".git/kanban-spend/next/c1.json"))
    finally:
        shutil.rmtree(d)
