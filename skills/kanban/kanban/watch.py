"""kanban.watch: the stuck check. The hook records a heartbeat per in-flight card; board.py watch gives each card a verdict."""

import hashlib
import json
import os
import re
import time

from .base import _read_json, common_file, git
from .config import load_config
from .hooks import CARD_PREFIX
from .metrics import flow_metrics
from .model import Board, card_slugs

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
    found += re.findall(r"\.claude/worktrees/([\w.-]+)", str(asked.get("command") or ""))
    return next((s for s in found if s not in (".", "..") and os.path.isdir(os.path.join(base, s))), None)


def heartbeat(root, call, now=None):
    """Records the time, the time a running command may end, and a hash of the call for the card it belongs to. Never raises."""
    try:
        slug = _slug(root, call)
        if not slug:
            return
        now = time.time() if now is None else now
        asked = call.get("tool_input") or {}
        what = "%s\n%s" % (call.get("tool_name") or "", asked.get("command") or asked.get("description") or asked.get("prompt") or "")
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


def _ago(now, t):
    return int((now - t) // 60) if t else None


def watch_rows(root, now=None, sle=True):
    """One row per in-flight card: title, slug, column, phase, minutes since its last tool call, last commit and scratchpad change, and a verdict."""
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
        if t and now - max(t, beat.get("until") or t) >= idle * 60:
            verdict = "idle"
        elif len(hashes) >= loops and len(set(hashes[-loops:])) == 1:
            verdict = "looping"
        elif card.title in over:
            verdict = "over SLE"
        else:
            verdict = "ok"
        rows.append({"title": card.title, "slug": slug, "column": column, "phase": card.field("Phase"), "minutes": _ago(now, t),
                     "commit_minutes": _ago(now, int(commit)) if commit.isdigit() else None,
                     "scratchpad_minutes": _ago(now, os.path.getmtime(pad)) if pad and os.path.isfile(pad) else None,
                     "verdict": verdict})
    return rows


def watch_text(rows):
    def m(v):
        return "-" if v is None else "%d min" % v
    return "\n".join("%s (%s, Phase: %s): last call %s, commit %s, scratchpad %s: %s" % (
        r["title"], r["column"], r["phase"] or "-", m(r["minutes"]), m(r["commit_minutes"]), m(r["scratchpad_minutes"]), r["verdict"])
        for r in rows) or "No card in flight."


def watch_command(root, args):
    rows = watch_rows(root)
    print(json.dumps(rows) if "--json" in args else watch_text(rows))
    return 0
