"""kanban.hooks: part of the split of board.py."""

import json
import os
import re
import shlex
import sys

from .base import _read_json, read_text
from .config import GATES, release_match, uses_board
from .model import Board, card_slugs, main_checkout
from .steps import steps_reminder


def _lead_dir(root):
    return os.path.join(root, ".claude", "kanban-lead.d")


def _legacy_path(root):
    return os.path.join(root, ".claude", "kanban-lead")


def _legacy_slug(board, legacy):
    """The slug of the in-flight card the legacy claim's `card` names, or None."""
    return next((slug for c, _, slug in card_slugs(board) if c.title == legacy.get("card")), None)


def read_leads(root):
    """{slug: {card, session}} from .claude/kanban-lead.d/. A legacy .claude/kanban-lead counts as the claim of the in-flight card its `card` names."""
    out = {}
    try:
        names = sorted(os.listdir(_lead_dir(root)))
    except OSError:
        names = []
    for name in names:
        lead = ".tmp" not in name and _read_json(os.path.join(_lead_dir(root), name))
        if lead:
            out[name] = lead
    legacy = _read_json(_legacy_path(root))
    if legacy:
        slug = _legacy_slug(Board(root), legacy)
        if slug:
            out.setdefault(slug, legacy)
    return out


def lead_reason(root, board, call, slug=None):
    """One session owns each in-flight card: .claude/kanban-lead.d/<card_slug> names it. Returns a deny reason when another session holds the card (default: the first in-flight one)."""
    sid = call.get("session_id")
    found = card_slugs(board)
    if slug is not None:
        found = [f for f in found if f[2] == slug]
    if not sid or not found or not uses_board(root):
        return None
    card, column, slug = found[0]
    lead = read_leads(root).get(slug) or {}
    if lead.get("card") == card.title:
        if lead.get("session") == sid:
            return None
        return ('Another session owns the in-flight card "%s" (%s). To take it over, run /kanban resume in this session; '
                'for work outside the board, start the description with `other:`.' % (card.title, column))
    return None


def _drop_legacy_if(root, title=None, slug=None):
    """Deletes the legacy claim file only when it names this card (by title, or by the card_slug of an in-flight card)."""
    legacy = _read_json(_legacy_path(root))
    if not legacy:
        return
    if title is None and slug is not None:
        title = next((c.title for c, _, sl in card_slugs(Board(root)) if sl == slug), None)
    if legacy.get("card") == title:
        try:
            os.remove(_legacy_path(root))
        except OSError:
            pass


def write_lead(root, card, sid):
    """Atomically record that session sid owns the in-flight card titled `card` (and remove a legacy file that names it). Never raises."""
    try:
        slug = next((sl for c, _, sl in card_slugs(Board(root)) if c.title == card), None)
        if not slug:
            return
        path = os.path.join(_lead_dir(root), slug)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp%d" % os.getpid()
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"card": card, "session": sid}, f)
        os.replace(tmp, path)
    except OSError:
        return
    _drop_legacy_if(root, title=card)


def drop_lead(root, slug=None):
    """Drops one card's claim (by card_slug), or (no slug) every claim including a legacy file."""
    if slug is not None:
        _drop_legacy_if(root, slug=slug)
        try:
            os.remove(os.path.join(_lead_dir(root), slug))
        except OSError:
            pass
        return
    try:
        names = os.listdir(_lead_dir(root))
    except OSError:
        names = []
    for name in names:
        try:
            os.remove(os.path.join(_lead_dir(root), name))
        except OSError:
            pass
    try:
        os.remove(_legacy_path(root))
    except OSError:
        pass


LESSONS_DENY = ("Only the user accepts or rejects lessons: the Lessons panel on the web board, or their own terminal. "
                "Do not run `board.py lessons accept|reject`, write the lessons files, or call /api/lessons.")


def lessons_guard(command):
    """True when a Bash command would decide or edit lessons: lessons accept|reject, a write to a lessons file, or /api/lessons."""
    if re.search(r"board\.py\b.*\blessons\s+(accept|reject)\b", command, re.S):
        return True
    if "/api/lessons" in command and re.search(r"\b(curl|wget|http|python3?|node|nc|fetch)\b", command):
        return True
    if re.search(r"kanban-lessons", command):
        if re.search(r">\s*['\"]?[^\s'\"]*kanban-lessons|\btee\b|\bsed\b[^|;&]*\s-\w*i|\b(mv|cp|rm|truncate|install|dd|ed|ex)\b|\b(python3?|node|perl|ruby|php)\b", command):
            return True
    return False


APPROVE_DENY = ("Only the user approves a gate. Leave the card in Blocked and tell them: press Approve on the web board (/kanban web), "
                "or type this at the prompt, with the ! in front: ! python3 \"%s\" approve <slug> <gate>")


def _runs_approve(command):
    """True when the shell words of a command run `board.py approve <slug> <gate>`; the same words inside one quoted text are prose."""
    text = command.replace("\\\n", " ")
    try:
        words = shlex.split(text)
    except ValueError:  # an open quote: the shell would not run it as typed either, so judge the plain words
        words = text.split()
    for i, w in enumerate(words):
        if w == "-c" and i + 1 < len(words) and words[i + 1] != command and _runs_approve(words[i + 1]):
            return True
        if (os.path.basename(w) == "board.py" or re.fullmatch(r"\$\{?\w+\}?", w)) and words[i + 1:i + 2] == ["approve"] \
                and len(words) > i + 3 and words[i + 3].strip(";&|)") in GATES:
            return True
    return False


def approve_guard(command):
    """True when a Bash command would approve a gate for the user: board.py approve, a call to /api/approve, or an Approved line written to backlog.md."""
    if _runs_approve(command) or re.search(r"(?:localhost|127\.0\.0\.1|\$\{?\w+\}?)[^\s\"']*/api/approve", command):
        return True
    return "Approved (you" in command and bool(re.search(
        r">\s*[\"']?[^\s\"'|;&]*backlog\.md|\btee\b[^|;&]*backlog\.md|\bsed\b[^|;&]*\s-\w*i[^|;&]*backlog\.md|\b(?:python3?|node|perl|ruby)\b.*\bwrite", command, re.S))


def approve_edit(asked):
    """True when an Edit or Write would add an Approved line to a backlog.md."""
    if os.path.basename(str(asked.get("file_path") or "")) != "backlog.md":
        return False
    old = asked.get("old_string")
    if old is None:
        old = read_text(asked["file_path"])
    return str(asked.get("new_string") or asked.get("content") or "").count("Approved (you") > str(old).count("Approved (you")


CARD_PREFIX = re.compile(r"\s*card:\s*([\w.-]+?)(?=:|\s|$)", re.I)


def _named(root, call, flight):
    """The in-flight slugs a call names, in order: a `card:<slug>` prefix of description, message or summary (exact match, so a never matches a-2), and, for Bash, a cwd inside .claude/worktrees/<slug>."""
    asked = call.get("tool_input") or {}
    names = {slug for _, _, slug in flight}
    out = []
    for key in ("description", "message", "summary"):
        found = CARD_PREFIX.match(str(asked.get(key) or ""))
        if found and found.group(1) in names and found.group(1) not in out:
            out.append(found.group(1))
    cwd = call.get("cwd")
    if asked.get("command") is not None and cwd:
        try:
            rel = os.path.relpath(os.path.realpath(str(cwd)), os.path.join(os.path.realpath(root), ".claude", "worktrees"))
        except ValueError:
            return out
        first = rel.split(os.sep)[0]
        if first in names and not rel.startswith("..") and first not in out:
            out.append(first)
    return out


def card_identity(root, board, call):
    """Which in-flight card a call belongs to: its slug, None when no card is in flight, "?" when several are and the call names none."""
    flight = card_slugs(board)
    named = _named(root, call, flight)
    if len(named) == 1 or not flight:
        return named[0] if named else None
    return flight[0][2] if len(flight) == 1 else "?"


def _advise(root, call):
    note = steps_reminder(root, call)
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": note}} if note else None


READ_LINES, READ_BYTES = 2000, 200 * 1024
READ_DENY = ("%s is too big to Read whole (over 2000 lines or 200 KB); one such read can make autocompact thrash. "
             "Find the lines first (`graphify explain`/`graphify query`, or grep -n), then Read with offset and limit, "
             "and pipe long Bash output through `| tail -20` or into a file.")


def read_guard(asked):
    """The deny reason for an unranged Read of a large text file, else None."""
    path = asked.get("file_path")
    if not path or any(asked.get(k) is not None for k in ("offset", "limit", "pages")):
        return None
    if str(path).lower().endswith((".ipynb", ".pdf")):
        return None  # Read renders these by cell or page; offset/limit do not apply
    try:
        with open(path, "rb") as f:
            head = f.read(READ_BYTES + 1)
    except OSError:
        return None  # the Read tool reports a missing file itself
    if b"\0" in head[:8192]:
        return None  # binary: images and PDFs have their own Read handling
    if len(head) > READ_BYTES or head.count(b"\n") > READ_LINES:
        return READ_DENY % path
    return None


def hook(root, call):
    """Stops board subagents and release commands while paused. Work outside the board says so: `other:` first."""
    try:
        from .watch import heartbeat  # lazy: watch imports hooks
        heartbeat(root, call)
    except Exception:
        pass
    asked = call.get("tool_input") or {}
    try:
        from .limits import dispatch_reason, limit_reason, redispatch_reason, reuse_reason  # lazy, as above
        why = limit_reason(root, call) or (reuse_reason(root, call) if call.get("tool_name") == "SendMessage" else redispatch_reason(root, call) if call.get("tool_name") in ("Agent", "Task") else "")
    except Exception:
        why = ""  # a transcript that cannot be read never blocks work
    if why:
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}}
    if call.get("tool_name") in ("Edit", "Write") and not approve_edit(asked):
        return None
    if call.get("tool_name") in ("Grep", "Glob") or str(call.get("tool_name")).startswith("mcp__"):
        return None  # hooked for the heartbeat of a reviewer, which has no Bash, and for the UI minutes of a browser
    if call.get("tool_name") == "Read":
        why = read_guard(asked)
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}} if why else None
    command = asked.get("command")
    if command is not None and lessons_guard(str(command)):
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": LESSONS_DENY}}
    if approve_guard(str(command)) if command is not None else approve_edit(asked):
        why = APPROVE_DENY % os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "board.py")
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}}
    if command is not None and call.get("cwd") and uses_board(root) and "board.py" not in str(command) \
            and not any(str(asked.get(k) or "").strip().lower().startswith("other:") for k in ("description", "message", "summary")):
        board = Board(root)
        flight = card_slugs(board)
        named = _named(root, call, flight) if len(flight) > 1 else []  # at N=1 Bash is never claim-checked
        owned = lead_reason(root, board, call, named[0]) if len(named) == 1 else None
        if owned:
            return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": owned}}
    if command is not None and not release_match(root, str(command)):
        return _advise(root, call)
    said = [str(asked.get(k) or "") for k in ("description", "message", "summary")]
    if any(s.strip().lower().startswith("other:") for s in said):
        return None
    board = Board(root)
    who = card_identity(root, board, call) if uses_board(root) else None
    if command is not None and who == "?":
        who = None  # only dispatches are refused for naming no card
    two = _named(root, call, card_slugs(board)) if who == "?" else []
    if len(two) > 1:
        return {"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": "This call names two cards: %s. Name one: card:<slug> at the start of the description or message." % ", ".join(two)}}
    if who == "?":
        slugs = [sl for _, _, sl in card_slugs(board)]
        return {"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": 'More than one card is in flight (%s): name the card: card:<slug> at the start of the description or message, e.g. "card:%s: implement". '
                                        'Only if this is not board work, start it with `other:`.' % (", ".join(slugs), slugs[0])}}
    owned = lead_reason(root, board, call, who) if command is None else None
    if owned:
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": owned}}
    reason = board.stop_reason(who)
    # While pausing, a shipped card's last push may come after it left Doing.
    if command is not None and board.state != "paused":
        return None
    if reason:
        reason += " Follow \"Pause now\" in the kanban plugin's skills/kanban/SKILL.md (a card agent: \"Save for a pause\" in card.md beside it)."
    elif command is None:
        reason = board.pad_reason(who)
    if not reason:
        mine = next((c for c, _, sl in card_slugs(board) if sl == who), None)
        kind = str(asked.get("subagent_type") or "")
        if command is None and mine and call.get("tool_name") != "SendMessage" and not kind.endswith(":reviewer") \
                and (kind.endswith((":card", ":card-ui")) or who in _named(root, call, card_slugs(board))):  # a helper that names no card is left alone
            try:
                why = dispatch_reason(root, who, os.path.join(root, mine.scratchpad))
            except Exception:
                why = ""
            if why:
                return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}}
        if command is None and call.get("session_id") and mine and uses_board(root):
            write_lead(root, mine.title, call["session_id"])
            if kind.endswith((":card", ":card-ui")):
                from .watch import note_dispatch  # lazy: watch imports hooks
                note_dispatch(root, who)
        return _advise(root, call)
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": reason + " Only if this is not board work, start the description or message with `other:`."}}


def hook_main():
    """`board.py hook`: reads the call from stdin, prints a refusal or advice. board.py runs it before importing anything else, since it runs on every Read and Bash."""
    # Any failure to find a board means no board: allow. Only a real board (backlog.md with a Board: line)
    # that cannot be read fails closed (exit 2 blocks the call).
    try:
        root = main_checkout()
        if not uses_board(root):
            return 0  # a plugin hook fires in every project: only boards are gated
    except Exception:
        return 0  # no git, not a repo, no backlog.md, unreadable file: no board here
    try:
        denied = hook(root, json.load(sys.stdin))
    except Exception as e:
        print("kanban board unreadable, so this is blocked: %s" % e, file=sys.stderr)
        return 2
    if denied:
        print(json.dumps(denied))
    return 0
