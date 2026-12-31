"""kanban.limits: a card agent works one stage of one card, a card stops at its token or time limit, and its UI checks stop at theirs. The hook asks
on every call, so each agent's transcript is read only from where the last call stopped; one small file per agent in the git dir keeps the sums."""

import glob
import json
import os
import re
import shlex
import shutil
import time
from datetime import datetime

from .base import _read_json, common_file, git, read_text, write_atomic
from .config import DEFAULTS, load_config, release_match
from .hooks import CARD_PREFIX
from .model import Board, card_slug, card_slugs, shipping_title
from .tokens import used_tokens

GAP = 600  # seconds: a longer pause between two messages is not work, as no foreground command runs longer
# The browser servers of agents/card-ui.md; hooks.json hooks the same ones.
BROWSER = re.compile(r"^mcp__(claude-in-chrome|Claude_Browser|playwright|plugin_playwright_playwright|chrome-devtools|plugin_chrome-devtools-mcp_chrome-devtools|puppeteer)__")
STOPS = 3  # at the last one the card gets no new agent
# Plain text work an agent chains with a save; no program that can start another one.
GLUE = set("cd echo printf cat head tail grep sed awk wc ls cut tr sort tee date pwd mkdir export set true false test [ for".split())
WORDS = set("do then else elif if while until fi done time ! { }".split())
SAVED = re.compile(r"scratchpads/|info/exclude|\.md\b")
# A look at the running app. A test run, a build, and starting or stopping a simulator are none.
LOOKS = (r"simctl (?:io|launch|openurl|ui|push|status_bar)\b", r"screencapture\b", r"idb (?:screenshot|record|video|ui|launch)\b", r"(?:playwright|playwright-cli) screenshot\b",
         r"adb .*\b(?:screencap|screenrecord|input)\b")
LOOK = re.compile("|".join(LOOKS), re.I)
SHOT = r"(?<![\w-])--?screenshot\b(?![= ](?:on|off|only-on-failure)\b)"  # with such a value it is a setting of a test runner
BROWSER_SHOT = re.compile(r"[^/]*(?:chrom|edge|firefox)[^/]*", re.I), re.compile(" " + SHOT)  # the program's name, and its line
SCRIPT_LOOK = re.compile("|".join(LOOKS) + "|" + SHOT + r"|\.screenshot\(|captureScreenshot|\.recordVideo\b", re.I)
BUILD = re.compile(r"(?:xcodebuild|gradlew?|make|(?:swift|cargo|go|flutter|vite|next) build|(?:npm|yarn|pnpm|bun)(?: run)? build\S*)(?: |$)")
PICTURE = re.compile(r"\.(?:png|jpe?g|gif|webp|heic)$", re.I)
RUNNERS = re.compile(r"(?:ba|z)?sh|node|bun|python[\d.]*")
BEFORE = set("xcrun time nohup env command exec npx caffeinate timeout gtimeout".split())  # the real command comes after these
INLINE = re.compile(r"<<<|-\w*[cep]|--eval|--print")  # the word after it is the program itself
EDITS, STARTS = re.compile(r"write_text|writeFile|\.write\("), re.compile(r"subprocess|os\.system|spawn|exec\w*\(|playwright|puppeteer|selenium|webdriver|chromium|websocket|\bgoto\(", re.I)
REACT = 30  # seconds of an agent's reaction to a look that count as looking; the rest is writing its next command
READING = GLUE | set("sleep ps pgrep gh stat find du".split())
STAGES = ("size and build", "review", "fixes, QA and ship")


def _folder(root, slug):
    return common_file(root, os.path.join("kanban-spend", slug))


def _directions(pad):
    """The Lead's direction lines in a scratchpad."""
    return re.findall(r"my call \(limit \d+\):[^\n]*\S", read_text(pad))


def forget(root, card):
    """A new card, and one the Lead or the user put on HOLD, starts at zero; its old direction lines are used up."""
    slug = card_slug(card, set())
    shutil.rmtree(_folder(root, slug), ignore_errors=True)
    old = _directions(os.path.join(root, card.scratchpad)) if card.scratchpad else []
    if old:
        os.makedirs(_folder(root, slug), exist_ok=True)
        write_atomic(_stop_file(root, slug), json.dumps({"old": old}))


def gave_up(root, card):
    """True when the Lead took the card out, until forget: over its limit with no direction left (its third stop), or an agent worked on it and its HOLD says stuck or thrashed."""
    from .flow import hold_reason  # lazy: flow imports hooks
    slug = card_slug(card, set())
    try:
        if re.match(r"(stuck|thrashed) \d+ times\b", hold_reason(card), re.I):
            return any(spent(root, slug))
        return (_read_json(_stop_file(root, slug)) or {}).get("stops", 0) >= STOPS - 1 and bool(at_limit(root, slug))
    except (TypeError, AttributeError):  # a broken file
        return False


def _split(text):
    """The words of each command in this shell text, without leading keywords and assignments."""
    lex = shlex.shlex(text, posix=True, punctuation_chars="();<>|&\n")
    lex.whitespace, lex.whitespace_split, lex.commenters = " \t\r", True, ""
    parts = [[]]
    for word in lex:
        if word and not word.strip("();<>|&\n") and ("(" in word or not set(word) & set("<>")):
            parts.append([])
        else:
            parts[-1].append(word)
    for part in parts:
        while part and (part[0] in WORDS or re.match(r"\w+=", part[0])):
            part = part[1:]
        if part:
            yield part


def _parts(text):
    """Whether these shell commands save something; None when one of them is other work."""
    saved = False
    for part in _split(text):
        if re.match(r"python[\d.]*$", os.path.basename(part[0])):
            part = part[1:] or [""]
        name = os.path.basename(part[0])
        if name == "git" or name == "board.py" and part[1:2] != ["selftest"]:
            saved = True
        elif name not in GLUE:
            return None
        else:
            saved = saved or any(SAVED.search(w) for w in part[1:])
    return saved


def _plain(command, bodies=None):
    """The command as it runs: here-documents and comments out, its own variables filled in. With `bodies` it collects the here-documents and leaves `<< <number>` for each."""
    def here(m):
        if bodies is None:
            return m.group(3)
        bodies.append(m.group(4))
        return " << %d %s" % (len(bodies) - 1, m.group(3))
    text = re.sub(r"<<-?[ \t]*(['\"]?)([\w.-]+)\1([^\n]*)\n((?:.*?\n)??)[ \t]*\2[ \t]*$", here, command, flags=re.S | re.M)  # a here-document is text
    text = re.sub(r"^\s*#.*$", "", text.replace("\\\n", " "), flags=re.M)
    for name, value in re.findall(r"(?:^|[\s;&(])(\w+)=(\"[^\"\n]*\"|'[^'\n]*'|[^\s;&|]+)", text):
        if "$(" in value:
            continue  # what it prints is not known here; saves() judges the command inside
        text = re.sub(r"\$(?:%s\b|\{%s\})" % (name, name), lambda m: value.strip("\"'"), text)
    return text


def saves(command):
    """True when a Bash command saves the card's work and each part of it is git, board.py or plain text work: a test run chained after git is not."""
    text = _plain(command)
    try:
        while True:
            inner = re.search(r"\$\(([^()]*)\)", text)
            if not inner:
                return "$(" not in text and bool(_parts(text))
            if _parts(inner.group(1)) is None:
                return False
            text = text[:inner.start()] + "X" + text[inner.end():]
    except ValueError:  # an open quote
        return False


def _throwaway(root, path):
    """The text of a script outside the repository: checks are written there, while the project's own scripts are its tests and builds."""
    if path.startswith(os.path.realpath(root) + os.sep) or not os.path.isfile(path) or os.path.getsize(path) > 200000:
        return ""
    return read_text(path)


def looks(root, tool, asked, cwd=""):
    """"look" when a call looks at the running app, "build" when it also builds it, else ""."""
    if str(tool).startswith("mcp__"):
        return "look" if BROWSER.match(tool) else ""
    if tool == "Read":
        return "look" if PICTURE.search(str(asked.get("file_path"))) else ""
    if tool != "Bash":
        return ""
    look = build = False
    bodies, written, piped = [], {}, ""  # here-documents; the scripts this command writes; what the part before printed

    def place(name):
        return os.path.realpath(os.path.join(cwd, os.path.expanduser(name)))

    def script(name):
        return written[place(name)] if place(name) in written else _throwaway(root, place(name))
    try:
        for part in _split(_plain(str(asked.get("command") or ""), bodies)):
            while part and (os.path.basename(part[0]) in BEFORE or re.match(r"-|\w+=|[\d.]+[smh]?$", part[0])):
                part = part[1:]
            if not part:
                continue
            name = os.path.basename(part[0])
            pairs = list(zip(part, part[1:]))
            given = "".join(bodies[int(b)] for a, b in pairs if a == "<<" and b.isdigit() and int(b) < len(bodies))
            before, piped = piped, "" if ">" in part else given
            if name == "cd":
                cwd = os.path.join(cwd, os.path.expanduser(part[1] if part[1:] else "~"))
                continue
            if given or name in ("echo", "printf"):
                for a, b in pairs:
                    if a in (">", ">>", "tee"):
                        written[place(b)] = (script(b) if a == ">>" else "") + (given or " ".join(part[1:]))
            if name in GLUE or name == "git":
                continue
            line = " ".join([name] + part[1:])
            build = build or bool(BUILD.match(line))
            look = look or bool(LOOK.match(line) or BROWSER_SHOT[0].fullmatch(name) and BROWSER_SHOT[1].search(line))
            runs = RUNNERS.fullmatch(name)
            file = next((w for a, w in pairs if a not in ("<<", ">", ">>") and not w.startswith(("-", "<", ">"))), "") if runs else part[0] if "/" in part[0] else ""
            if (file or runs) and not look:
                text = script(file) if file else given or before
                if runs:
                    inline = [b for a, b in pairs if INLINE.fullmatch(a)]
                    text = "\n".join([text, given] + inline)
                    if not name.endswith("sh") and (not file or file in inline or place(file) in written) and EDITS.search(text) and not STARTS.search(text):
                        continue  # it edits a file that speaks of looks, and can start none
                look, build = bool(SCRIPT_LOOK.search(text)), build or "xcodebuild" in text
    except (ValueError, OSError):
        pass  # what cannot be read is not refused
    return "build" if look and build else "look" if look else ""


def naps(command):
    """True for a short sleep that only waits for something else: no loop, and nothing but plain reading beside it."""
    text = _plain(command)
    try:
        names = [os.path.basename(part[0]) for part in _split(text)]
    except ValueError:
        return False
    return "sleep" in names and all(n in READING for n in names) and not re.search(r"\b(?:for|while|until)\b", text)


def _naps(tool, asked):
    return tool == "Bash" and not asked.get("run_in_background") and naps(str(asked.get("command") or ""))


def _agent(root, call, who):
    """(path of the agent's log without its ending, card slug, agent type), or None when it is no agent of a card. What it was counted for first stays;
    a card agent that names no card is the only in-flight card's."""
    log = os.path.join(str(call.get("transcript_path") or "")[:-len(".jsonl")], "subagents", "agent-%s" % who)
    meta = _read_json(log + ".meta.json") or {}
    said, kind = str(meta.get("description") or "").strip().lower(), str(meta.get("agentType"))
    if not meta or said.startswith("other:"):
        return None
    counted = glob.glob(os.path.join(glob.escape(_folder(root, "")), "*", glob.escape(who) + ".json"))
    if counted:
        return log, os.path.basename(os.path.dirname(counted[0])), kind
    named = CARD_PREFIX.match(str(meta.get("description") or ""))
    flight = [slug for _, _, slug in card_slugs(Board(root))]
    if named and named.group(1) in flight:
        return log, named.group(1), kind
    if named and re.match(r"card:\S", said):
        return log, named.group(1), kind  # a card that left flight
    return (log, flight[0], kind) if _is_card_agent(kind) and len(flight) == 1 else None


def _is_card_agent(kind):
    return kind.endswith((":card", ":card-ui"))


def _find(board, slug):
    return next(((c, col) for c, col, sl in card_slugs(board) if sl == slug), (None, None))


def _stage(card, column):
    from .flow import card_stage  # lazy: flow imports hooks
    return card_stage("qa" if column == "QA" else card.field("Phase"))[0]


def _count(root, slug, who, path):
    """Adds what the agent's transcript gained since its last call."""
    mine = os.path.join(_folder(root, slug), who + ".json")
    old = _read_json(mine)
    if old is None:
        card, column = _find(Board(root), slug)
        if not card:
            return
        old = {"stage": _stage(card, column)}
    at, tokens, seconds, last, ids = (old.get(k, d) for k, d in (("at", 0), ("tokens", 0), ("seconds", 0), ("last", 0), ("ids", [])))
    slept = old.get("naps", 0)
    ui, look = old.get("ui", 0), old.get("look")  # look: [message that looked, seconds of reaction left], None after any other call
    with open(path, "rb") as f:
        f.seek(at)
        new = f.read()
    new = new[:new.rfind(b"\n") + 1]  # a line still being written waits for the next call
    for line in new.splitlines():
        try:
            row = json.loads(line)
            message = row.get("message")
            when = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")).timestamp() if row.get("timestamp") else last
            gap = min(max(when - last, 0), GAP) if last else 0
            seconds, last = seconds + gap, when
            blocks = [b for b in (message or {}).get("content") or [] if isinstance(b, dict) and row.get("type") in ("assistant", "user")]  # other rows repeat old calls
            if look:
                ran = any(b.get("type") == "tool_result" for b in blocks)
                gap = gap if ran else min(gap, look[1])
                ui, look = ui + gap, [look[0], REACT if ran else look[1] - gap]
            for asked in (b for b in blocks if b.get("type") == "tool_use"):
                if not _naps(asked.get("name"), asked.get("input") or {}):
                    slept = 0  # the hook does not see every tool, an edit for one
                if looks(root, asked.get("name"), asked.get("input") or {}, str(row.get("cwd") or "")) == "look":
                    look = [message.get("id"), REACT]
                elif look and look[0] != message.get("id"):
                    look = None
            if row.get("type") == "assistant" and message.get("id") not in ids:
                tokens += used_tokens(message["usage"])
                ids = ids[-49:] + [message.get("id")]  # a message is logged once per block, close together
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    os.makedirs(os.path.dirname(mine), exist_ok=True)
    write_atomic(mine, json.dumps({"stage": old.get("stage", ""), "at": at + len(new), "tokens": tokens, "seconds": seconds, "last": last, "ids": ids,
                                   "ui": ui, "look": look, "naps": slept}))


def spent(root, slug, *names):
    """(tokens, seconds worked) of all the card's agents, or the named sums."""
    folder = _folder(root, slug)
    files = [_read_json(os.path.join(folder, n)) or {} for n in (os.listdir(folder) if os.path.isdir(folder) else []) if n.endswith(".json")]
    return tuple(sum(f.get(k, 0) for f in files) for k in names or ("tokens", "seconds"))


def _limits(root, *names):
    """The named `limits` of kanban.json, minutes in seconds; a value that is no whole number is the default, and 0 is no limit."""
    mine = load_config(root).get("limits")
    mine = mine if isinstance(mine, dict) else {}
    return tuple((v if type(v) is int and v >= 0 else DEFAULTS["limits"][k]) * (1 if k == "tokens" else 60)
                 for k in names or ("tokens", "minutes") for v in (mine.get(k),))


def _stop_file(root, slug):
    return os.path.join(_folder(root, slug), ".limit")


def at_limit(root, slug):
    """What the card used, when that is its limit or more (each direction of the Lead added half a limit), else ""."""
    used, limits = spent(root, slug), _limits(root)
    if not any(m and u >= m for u, m in zip(used, limits)):
        return ""
    more = (_read_json(_stop_file(root, slug)) or {}).get("allowed") or (0, 0)
    allowed = [m and max(m, a) for m, a in zip(limits, more)]
    if not any(m and u >= m for u, m in zip(used, allowed)):
        return ""
    return "%.1fM of %sM tokens, %d of %s minutes worked" % (used[0] / 1e6, "%.3g" % (allowed[0] / 1e6) if allowed[0] else "any",
                                                             used[1] // 60, "%d" % (allowed[1] // 60) if allowed[1] else "any")


def _shipping(root, slug):
    """True when the card ships, or is not in flight at all: neither is cut off."""
    card, _ = _find(Board(root), slug)
    return not card or card.field("Phase").lower() == "ship" or shipping_title(common_file(root, "kanban-shipping")) == card.title


def _taken_out(board, slug):
    """The column a card left flight for, "Backlog" or "Blocked"; "" when it is in flight, shipped, gone, or was never worked on (no scratchpad)."""
    if _find(board, slug)[0]:
        return ""
    return next((sec for sec in ("Backlog", "Blocked") for c in board.cards(sec) if c.scratchpad and card_slug(c, set()) == slug), "")


def _only_saves(call):
    asked = call.get("tool_input") or {}
    return call.get("tool_name") in ("Edit", "Write") or str(asked.get("file_path")).endswith(".md") or saves(str(asked.get("command") or ""))


def limit_reason(root, call):
    """Counts this call's agent; why it must stop here, or "". Saving, a ship and the reviewer go on, but not once the card left flight."""
    who = str(call.get("agent_id") or "")
    found = _agent(root, call, who) if who else None
    if not found:
        return ""
    log, slug, kind = found
    _count(root, slug, who, log + ".jsonl")
    where = _taken_out(Board(root), slug)
    if where:
        return "" if _only_saves(call) and not release_match(root, str((call.get("tool_input") or {}).get("command") or "")) else (
            "Your card is no longer in flight: it is in %s now, where the user or a block put it. Stop here and do not move it back. Nothing is lost, so delete nothing: its branch, worktree and files stay, "
            "and git (not push or merge), `board.py` (not selftest), Edit, Write and reading a .md file still pass, not chained with other commands. Save the card as card.md § Save for a pause says, "
            'and end with "Out of flight: <what is done>; <what is not>".' % where)
    if kind.endswith(":reviewer"):
        return ""
    over = at_limit(root, slug)
    if not over or _shipping(root, slug):
        return _ui_reason(root, slug, call) or _nap_reason(root, slug, who, call)
    now, stop = time.time(), _read_json(_stop_file(root, slug)) or {}
    asked = call.get("tool_input") or {}
    ships = re.search(r"board\.py\W* ship\b", _plain(str(asked.get("command") or "")))  # its five minutes start again: it may wait for another card's ship
    write_atomic(_stop_file(root, slug), json.dumps(dict(stop, first=now if ships else stop.get("first") or now, last=now)))
    if _only_saves(call):
        return ""  # recorded above, so the watch sees an agent that only says it saves
    return ('This card is at its limit (%s), so stop here. Nothing is lost: git, `board.py` (not selftest), Edit, Write and reading a .md file still pass, not chained with other commands. If only `board.py ship` is left, run it. '
            'Else save the card as card.md § Save for a pause says, and end with "Stopped at the limit: <what is proven>; <what is not>". The Lead decides how it goes on.' % over)


def _ui_reason(root, slug, call):
    """Why this call may not look at the running app: the card's UI minutes are used up. Only looks are refused, so the work goes on."""
    limit, = _limits(root, "ui_minutes")
    if not limit or not looks(root, call.get("tool_name"), call.get("tool_input") or {}, str(call.get("cwd") or "")):
        return ""
    used, = spent(root, slug, "ui")
    if used < limit or not _find(Board(root), slug)[0]:
        return ""
    return ("The UI checks of this card are over: %.1f of %d minutes used (`limits.ui_minutes`, all agents, pictures and repeats together). Do not look another way, ask nobody, and go on with the card; "
            "tests and builds still run (a build in its own command). Name what you did not get to see in `board.py evidence` as \"Not proven: <what>\" and in `## Release`. "
            "What you saw broken is not unproven: fix it and show that with a test, or take it out of this card and add it as a new one with `board.py add`." % (used / 60, limit // 60))


def _nap_reason(root, slug, who, call):
    """Why this short sleep may not run: the call before it was one too, and each reads the agent's whole context again."""
    mine = os.path.join(_folder(root, slug), who + ".json")
    state = _read_json(mine) or {}
    nap = _naps(call.get("tool_name"), call.get("tool_input") or {})
    if state and bool(state.get("naps")) != nap:
        write_atomic(mine, json.dumps(dict(state, naps=int(nap))))
    if not nap or not state.get("naps"):
        return ""
    return ("A second short sleep in a row: each one reads your whole context again. Wait in one call that ends when the work does, with the Bash `timeout` at up to 600000: "
            "`until <it is done or failed>; do sleep 5; done; tail -5 <log>`.")


def redispatch_reason(root, call):
    """Why no agent may start for the card a dispatch names: it left flight."""
    named = CARD_PREFIX.match(str((call.get("tool_input") or {}).get("description") or ""))
    where = _taken_out(Board(root), named.group(1)) if named else ""
    return "%s is in %s, not in flight, so no agent starts for it: run `board.py pick`, which names the next card. It comes back by itself once the user releases or unblocks it." % (named.group(1), where) if where else ""


def dispatch_reason(root, slug, pad):
    """Why no new agent may start for a card at its limit: the Lead writes its direction first (then half a limit more), and after the last stop none starts."""
    over = at_limit(root, slug)
    if not over or _shipping(root, slug):
        return ""
    stop = _read_json(_stop_file(root, slug)) or {}
    n = stop.get("stops", 0) + 1
    if n >= STOPS:
        tree = os.path.join(root, ".claude", "worktrees", slug)
        dirty = os.path.isdir(tree) and git(tree, "status", "--porcelain").stdout.strip()
        first = "First commit the uncommitted files in %s as `wip(kanban): limit \u2014 <title>`, maybe-secret ones put in `.git/info/exclude` instead, or the smaller card does not get them. " % tree if dirty else ""
        return ('"%s" stopped at its limit %d times (%s): no more agents for it. Ask nobody. %sMove it to the Backlog with `HOLD: stopped at its limit %d times.`, '
                "add what is left as smaller cards with `board.py add`, the first one's words naming this card's branch to build on and the finished work there, which ships with it, point every `After:` that names this card to that first one, commit, put that first one at the top of the Backlog with `board.py move \"<its title>\" top`, and run `board.py pick`, which gives a `--cards` run this card's slot back. If this card is itself a smaller card stopped for the same cause, do not split it again: leave it on HOLD, name the cause in the run's report and run `board.py pick`." % (slug, n, over, first, n))
    if not any(line.startswith("my call (limit %d):" % n) and line not in stop.get("old", ()) for line in _directions(pad)):
        return ('"%s" is at its limit (%s), stop %d of %d. Decide the direction yourself, ask nobody: %sa smaller slice with the rest as a new card, or ship with the unproven part named. '
                'Write it in its scratchpad\'s Next action, and under Decisions as "my call (limit %d): <direction> — why: <reason>", commit, then dispatch again.'
                % (slug, over, n, STOPS, "a narrower next action, " if n == 1 else "", n))
    write_atomic(_stop_file(root, slug), json.dumps({"old": stop.get("old", []), "stops": n, "allowed": [u + m // 2 for u, m in zip(spent(root, slug), _limits(root))]}))
    return ""


def ignored(root, slug, since):
    """True when an agent still tried to work 5 minutes after it was told to stop, or (no `since`) when the card is at its limit."""
    if not at_limit(root, slug) or _shipping(root, slug):
        return False
    stop = _read_json(_stop_file(root, slug)) or {}
    return since is None or stop.get("last", 0) > since and stop["last"] - stop.get("first", 0) >= 300


def reuse_reason(root, call):
    """Why this SendMessage may not go to a card agent: its stage or its card is over, and a fresh agent starts without the old context. A nudge passes."""
    asked = call.get("tool_input") or {}
    who = str(asked.get("to") or asked.get("recipient") or "").strip()  # only the id reaches an agent (no name, type or description does), and it is trimmed
    found = _agent(root, call, who)
    if not found or not _is_card_agent(found[2]):
        return ""
    slug = found[1]
    card, column = _find(Board(root), slug)
    named = [m.group(1) for m in (CARD_PREFIX.match(str(asked.get(k) or "")) for k in ("message", "summary")) if m]
    other = next((n for n in named if n != slug and _find(Board(root), n)[0]), "")
    began = (_read_json(os.path.join(_folder(root, slug), who + ".json")) or {}).get("stage")
    if not card:
        why = "its card %s is no longer in flight" % slug
    elif other:
        why = "it works on %s, not %s" % (slug, other)
    elif began in STAGES and STAGES.index(_stage(card, column)) > STAGES.index(began):
        why = 'its stage, "%s", is over' % began
    else:
        return ""
    return ("Do not reuse this card agent: %s, and every call would read its old context again. Dispatch a fresh one with the brief `board.py brief %s` prints."
            % (why, other or (slug if card else "<slug>")))
