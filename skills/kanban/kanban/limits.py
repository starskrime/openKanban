"""kanban.limits: a card agent works one stage of one card, and a card stops at its token or time limit. The hook asks on every call, so each
agent's transcript is read only from where the last call stopped; one small file per agent in the git dir keeps the sums."""

import glob
import json
import os
import re
import shlex
import shutil
import time
from datetime import datetime

from .base import _read_json, common_file, read_text, write_atomic
from .config import DEFAULTS, load_config
from .hooks import CARD_PREFIX
from .model import Board, card_slug, card_slugs, shipping_title
from .tokens import used_tokens

GAP = 600  # seconds: a longer pause between two messages is not work, as no foreground command runs longer
STOPS = 3  # at the last one the card gets no new agent
# Plain text work an agent chains with a save; no program that can start another one.
GLUE = set("cd echo printf cat head tail grep sed awk wc ls cut tr sort tee date pwd mkdir export set true false test [ for".split())
WORDS = set("do then else elif if while until fi done time ! { }".split())
SAVED = re.compile(r"scratchpads/|info/exclude|\.md\b")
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


def _parts(text):
    """Whether these shell commands save something; None when one of them is other work."""
    lex = shlex.shlex(text, posix=True, punctuation_chars="();<>|&\n")
    lex.whitespace, lex.whitespace_split, lex.commenters = " \t\r", True, ""
    parts, saved = [[]], False
    for word in lex:
        if word and not word.strip("();<>|&\n") and ("(" in word or not set(word) & set("<>")):
            parts.append([])
        else:
            parts[-1].append(word)
    for part in parts:
        while part and (part[0] in WORDS or re.match(r"\w+=", part[0])):
            part = part[1:]
        if not part:
            continue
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


def saves(command):
    """True when a Bash command saves the card's work and each part of it is git, board.py or plain text work: a test run chained after git is not."""
    text = re.sub(r"<<-?[ \t]*(['\"]?)([\w.-]+)\1([^\n]*)\n(?:.*?\n)??[ \t]*\2[ \t]*$", r"\3", command, flags=re.S | re.M)  # a here-document is text
    text = re.sub(r"^\s*#.*$", "", text.replace("\\\n", " "), flags=re.M)
    for name, value in re.findall(r"(?:^|[\s;&(])(\w+)=(\"[^\"\n]*\"|'[^'\n]*'|[^\s;&|]+)", text):
        text = re.sub(r"\$(?:%s\b|\{%s\})" % (name, name), lambda m: value.strip("\"'"), text)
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
    with open(path, "rb") as f:
        f.seek(at)
        new = f.read()
    new = new[:new.rfind(b"\n") + 1]  # a line still being written waits for the next call
    for line in new.splitlines():
        try:
            row = json.loads(line)
            message = row.get("message")
            when = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")).timestamp() if row.get("timestamp") else last
            if last:
                seconds += min(max(when - last, 0), GAP)
            last = when
            if row.get("type") == "assistant" and message.get("id") not in ids:
                tokens += used_tokens(message["usage"])
                ids = ids[-49:] + [message.get("id")]  # a message is logged once per block, close together
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    os.makedirs(os.path.dirname(mine), exist_ok=True)
    write_atomic(mine, json.dumps({"stage": old.get("stage", ""), "at": at + len(new), "tokens": tokens, "seconds": seconds, "last": last, "ids": ids}))


def spent(root, slug):
    """(tokens, seconds worked) of all the card's agents."""
    folder = _folder(root, slug)
    files = [_read_json(os.path.join(folder, n)) or {} for n in (os.listdir(folder) if os.path.isdir(folder) else []) if n.endswith(".json")]
    return sum(f.get("tokens", 0) for f in files), sum(f.get("seconds", 0) for f in files)


def _limits(root):
    """(tokens, seconds) from kanban.json `limits`; a value that is no whole number is the default, and 0 is no limit."""
    mine = load_config(root).get("limits")
    mine = mine if isinstance(mine, dict) else {}
    return tuple((v if type(v) is int and v >= 0 else DEFAULTS["limits"][k]) * unit
                 for k, unit in (("tokens", 1), ("minutes", 60)) for v in (mine.get(k),))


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


def limit_reason(root, call):
    """Counts this call's agent; why it must stop here, or "". Saving, a ship and the reviewer go on."""
    who = str(call.get("agent_id") or "")
    found = _agent(root, call, who) if who else None
    if not found:
        return ""
    log, slug, kind = found
    _count(root, slug, who, log + ".jsonl")
    over = "" if kind.endswith(":reviewer") else at_limit(root, slug)
    if not over or _shipping(root, slug):
        return ""
    now, stop = time.time(), _read_json(_stop_file(root, slug)) or {}
    write_atomic(_stop_file(root, slug), json.dumps(dict(stop, first=stop.get("first") or now, last=now)))
    asked = call.get("tool_input") or {}
    if call.get("tool_name") in ("Edit", "Write") or str(asked.get("file_path")).endswith(".md") or saves(str(asked.get("command") or "")):
        return ""  # recorded above, so the watch sees an agent that only says it saves
    return ('This card is at its limit (%s), so stop here. Nothing is lost: git, `board.py` (not selftest), Edit, Write and reading a .md file still pass, not chained with other commands. If only `board.py ship` is left, run it. '
            'Else save the card as card.md § Save for a pause says, and end with "Stopped at the limit: <what is proven>; <what is not>". The Lead decides how it goes on.' % over)


def dispatch_reason(root, slug, pad):
    """Why no new agent may start for a card at its limit: the Lead writes its direction first (then half a limit more), and after the last stop none starts."""
    over = at_limit(root, slug)
    if not over or _shipping(root, slug):
        return ""
    stop = _read_json(_stop_file(root, slug)) or {}
    n = stop.get("stops", 0) + 1
    if n >= STOPS:
        return ('"%s" stopped at its limit %d times (%s): no more agents for it. Ask nobody: move it to the Backlog with `HOLD: stopped at its limit %d times.`, '
                "add what is left as smaller cards with `board.py add`, the first one's words naming this card's branch to build on and the finished work there, which ships with it, point every `After:` that names this card to that first one, commit, and pick the next card." % (slug, n, over, n))
    if not any(line.startswith("my call (limit %d):" % n) and line not in stop.get("old", ()) for line in _directions(pad)):
        return ('"%s" is at its limit (%s), stop %d of %d. Decide the direction yourself, ask nobody: %sa smaller slice with the rest as a new card, or ship with the unproven part named. '
                'Write it in its scratchpad\'s Next action, and under Decisions as "my call (limit %d): <direction> — why: <reason>", commit, then dispatch again.'
                % (slug, over, n, STOPS, "a narrower next action, " if n == 1 else "", n))
    write_atomic(_stop_file(root, slug), json.dumps({"old": stop.get("old", []), "stops": n, "allowed": [u + m // 2 for u, m in zip(spent(root, slug), _limits(root))]}))
    return ""


def ignored(root, slug, since):
    """True when an agent still tried to work 5 minutes after it was told to stop, or (no `since`) when the card is at its limit."""
    if not at_limit(root, slug):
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
