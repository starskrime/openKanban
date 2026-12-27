"""kanban.watch: the stuck check. The hook records a heartbeat per in-flight card; board.py watch gives each card a verdict."""

import hashlib
import json
import os
import re
import time
from datetime import datetime

from .base import _read_json, common_file, git, read_text, write_atomic
from .config import load_config
from .hooks import CARD_PREFIX
from .limits import ignored, spent
from .metrics import flow_metrics
from .model import Board, card_slugs
from .scratchpad import scratchpad_sections

KEEP = 10  # hashes kept per card


def _slug(root, call):
    """The card a call belongs to, without parsing the board: its cwd under .claude/worktrees/<slug>, a card:<slug> prefix, or a worktree path in the command."""
    asked = call.get("tool_input") or {}
    base = os.path.join(os.path.realpath(root), ".claude", "worktrees")
    found = []
    if call.get("cwd"):
        rel = os.path.relpath(os.path.realpath(str(call["cwd"])), base)
        if not rel.startswith(".."):
            found.append(rel.split(os.sep)[0])
    for key in ("description", "message", "summary"):
        m = CARD_PREFIX.match(str(asked.get(key) or ""))
        if m:
            found.append(m.group(1))
    where = " ".join(str(asked.get(k) or "") for k in ("command", "file_path", "path"))
    found += re.findall(r"\.claude/worktrees/([\w.-]+)", where) + re.findall(r"kanban-review/([\w-]+)\.diff", where)
    return next((s for s in found if s not in (".", "..") and os.path.isdir(os.path.join(base, s))), None)


def heartbeat(root, call, now=None):
    """Records the time, the time a running command may end, and a hash of the call for the card it belongs to. Never raises."""
    try:
        slug = _slug(root, call)
        if not slug:
            return
        now = time.time() if now is None else now
        asked = call.get("tool_input") or {}
        what = "%s\n%s" % (call.get("tool_name") or "", json.dumps(asked, sort_keys=True) if str(call.get("tool_name")).startswith("mcp__") else asked.get("command") or asked.get("description") or asked.get("prompt")
                          or [asked.get(k) for k in ("file_path", "path", "pattern", "glob", "offset")])  # reading other files, or on in one, is no loop
        # shortcut: "same failing test" counts only as the same command repeated, upgrade when the PostToolUse result is recorded
        # shortcut: a background command is not counted as running, so a long one reads idle; upgrade when its end is recorded
        until = now if asked.get("run_in_background") else now + (asked.get("timeout") or 120000) / 1000.0
        path = common_file(root, os.path.join("kanban-heartbeat", slug + ".json"))
        old = _read_json(path) or {}
        hashes = (old.get("hashes") or [])[-(KEEP - 1):] + [hashlib.sha1(what.encode("utf-8")).hexdigest()]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp%d" % os.getpid()
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"t": now, "until": until, "hashes": hashes}, f)
        os.replace(tmp, path)
    except Exception:
        pass


def _over(root, slug, since):
    try:
        return ignored(root, slug, since)
    except Exception:
        return False


def _ago(now, t):
    return int((now - t) // 60) if t else None


def watch_rows(root, now=None, sle=True, since=None):
    """One row per in-flight card: title, slug, column, phase, minutes since its last tool call, last commit and scratchpad change, and a verdict.
    With `since` only what happened after that time counts, so a card that was just nudged starts a fresh period."""
    now = time.time() if now is None else now
    cfg = load_config(root).get("watch")
    cfg = cfg if isinstance(cfg, dict) else {}
    idle, loops = [v if type(v) is int and v > 0 else d for v, d in ((cfg.get("idle_minutes"), 10), (cfg.get("loop_count"), 3))]
    over = set()
    if sle:
        over = {a["title"] for a in flow_metrics(root, now=now).get("age", []) if a.get("over")}
    rows = []
    for card, column, slug in card_slugs(Board(root)):
        try:
            beat = _read_json(common_file(root, os.path.join("kanban-heartbeat", slug + ".json"))) or {}
        except Exception:
            beat = {}
        wt = os.path.join(root, ".claude", "worktrees", slug)
        commit = git(wt, "log", "-1", "--format=%ct").stdout.strip() if os.path.isdir(wt) else ""
        pad = os.path.join(root, card.scratchpad) if card.scratchpad else ""
        t, hashes = beat.get("t"), beat.get("hashes") or []
        last = max(t or 0, beat.get("until") or 0, since or 0)
        if last and now - last >= idle * 60:
            verdict = "idle"
        elif (since is None or (t or 0) > since) and len(hashes) >= loops and len(set(hashes[-loops:])) == 1:
            verdict = "looping"
        elif _over(root, slug, since):
            verdict = "over limit"
        elif card.title in over:
            verdict = "over SLE"
        else:
            verdict = "ok"
        try:
            tokens, seconds = spent(root, slug)
        except Exception:
            tokens = seconds = 0
        rows.append({"tokens": tokens, "worked_minutes": int(seconds // 60), "title": card.title, "slug": slug, "column": column, "phase": card.field("Phase"), "minutes": _ago(now, t),
                     "commit_minutes": _ago(now, int(commit)) if commit.isdigit() else None,
                     "scratchpad_minutes": _ago(now, os.path.getmtime(pad)) if pad and os.path.isfile(pad) else None,
                     "verdict": verdict})
    return rows


def watch_text(rows):
    def m(v):
        return "-" if v is None else "%d min" % v
    return "\n".join("%s (%s, Phase: %s): last call %s, commit %s, scratchpad %s, used %.1fM tokens in %d min: %s" % (
        r["title"], r["column"], r["phase"] or "-", m(r["minutes"]), m(r["commit_minutes"]), m(r["scratchpad_minutes"]), r["tokens"] / 1e6, r["worked_minutes"], r["verdict"])
        for r in rows) or "No card in flight."


def watch_until_stuck(root, now=time.time, sleep=time.sleep):
    """Waits, silent, until a card is idle, looping or worked on past its limit, and returns those lines; also ends when no card is in flight or the board is paused.
    Run in the background it costs the lead nothing until there is something to do."""
    since = now()
    while True:
        if Board(root).state == "paused":
            return "The board is paused."
        rows = watch_rows(root, now=now(), sle=False, since=since)
        stuck = [r for r in rows if r["verdict"] in ("idle", "looping", "over limit")]
        if stuck or not rows:
            return watch_text(stuck)
        sleep(30)


def watch_command(root, args):
    if args == ["--until-stuck"]:
        print(watch_until_stuck(root))
        return 0
    rows = watch_rows(root)
    print(json.dumps(rows) if "--json" in args else watch_text(rows))
    return 0


def _dispatches(root):
    return common_file(root, "kanban-dispatch.json")


def note_dispatch(root, slug):
    """The hook let a card agent start for this card: agent_start hands it the card's scratchpad. Never raises."""
    try:
        path = _dispatches(root)
        write_atomic(path, json.dumps(dict(_read_json(path) or {}, **{slug: time.time()})))
    except OSError:
        pass


def agent_start(root, now=None):
    """SubagentStart for a card agent: its scratchpad as context. The event does not say which card, so it answers only when exactly one
    dispatch from the last 30 s waits; with several, or a scratchpad over the hook's 10,000 character limit, the agent reads the file itself."""
    now = time.time() if now is None else now
    path = _dispatches(root)
    waiting = [s for s, ts in (_read_json(path) or {}).items() if 0 <= now - ts < 30]
    if len(waiting) != 1:
        return None
    os.remove(path)
    card = next((c for c, _, sl in card_slugs(Board(root)) if sl == waiting[0]), None)
    pad = read_text(os.path.join(root, card.scratchpad)).partition("\n## Ledger\n")[0].strip() if card and card.scratchpad else ""
    if not pad or len(pad) > 9000:
        return None
    return {"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": "Your card's scratchpad (%s), as it is now; no need to read it again:\n\n%s" % (card.scratchpad, pad)}}


def is_report(text):
    """A finished review says its verdict; "I was stopped" or closing words do not."""
    return bool(re.search(r"\bverdict\b", str(text or ""), re.I))


def reports_dir(root, slug):
    """Where the hook saves each reviewer's report (watch.agent_stop), word for word: no shell quoting, and nothing for the Lead to copy."""
    return common_file(root, os.path.join("kanban-review", slug))


def _save_report(root, slug, who, report):
    """Keeps a reviewer's report for `board.py reviewed`. The first text wins: after a hand-back the stop event carries only closing words."""
    path = os.path.join(reports_dir(root, slug), who + ".md")
    if is_report(report) and any(sl == slug and c.field("Phase").lower() == "review" for c, _, sl in card_slugs(Board(root))) and not os.path.exists(path):
        write_atomic(path, str(report))


def agent_stop(root, call):
    """A card agent is about to report (PreToolUse on SubagentHandback, which ends its run in auto mode) or to stop (SubagentStop): one refusal
    per agent while the scratchpad the next agent starts from is behind; after that it always passes."""
    who = str(call.get("agent_id") or "")
    log = os.path.join(str(call.get("transcript_path") or "")[:-len(".jsonl")], "subagents", "agent-%s" % who)
    meta = _read_json(log + ".meta.json") or {}
    named = CARD_PREFIX.match(str(meta.get("description") or ""))
    if named and str(meta.get("agentType")).endswith(":reviewer"):
        _save_report(root, named.group(1), who, (call.get("tool_input") or {}).get("message") or call.get("last_assistant_message"))
        return None
    if not str(meta.get("agentType")).endswith((":card", ":card-ui")):
        return None
    card = next((c for c, _, sl in card_slugs(Board(root)) if named and sl == named.group(1)), None)
    told = common_file(root, "kanban-sent-back.json")
    sent = _read_json(told) or {}
    if not card or not card.scratchpad or call.get("stop_hook_active") or who in sent:
        return None  # shipped, blocked, not a board agent, or sent back already
    path = os.path.join(root, card.scratchpad)
    parts = scratchpad_sections(read_text(path))
    behind = ['"## %s" is empty' % h for h in ("Step", "Done", "Next action") if not parts.get(h)]
    try:
        with open(log + ".jsonl", encoding="utf-8") as f:
            began = re.search(r'"timestamp":\s*"([^"]+)"', f.readline())
        if began and os.path.getmtime(path) < datetime.fromisoformat(began.group(1).replace("Z", "+00:00")).timestamp():
            behind.append("it was not updated since you began")
    except (OSError, ValueError):
        pass
    if git(root, "status", "--porcelain", "--", card.scratchpad, "backlog.md").stdout.strip():
        behind.append("it or backlog.md is not committed on main")
    if not behind:
        return None
    write_atomic(told, json.dumps(dict([(a, ts) for a, ts in sent.items() if time.time() - ts < 86400], **{who: time.time()})))
    why = ("The next card agent starts from %s, and it is behind: %s. Update Step, Done and Next action, commit it with backlog.md on main, then give your report again."
           % (card.scratchpad, "; ".join(behind)))
    if call.get("hook_event_name") == "PreToolUse":
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": why}}
    return {"decision": "block", "reason": why}
