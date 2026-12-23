"""kanban.metrics: part of the split of board.py."""

import json
import os
import re
import time
from datetime import datetime, timezone

from .base import INFLIGHT, git, write_atomic
from .lessons import FIX_WAVE
from .model import Board, older_shipped


METRICS_FEW = 5
LIVE_COLS = {"Backlog", "Blocked"} | set(INFLIGHT)  # any column a card sits in before it ships
METRICS_COLS = ("Backlog", "Doing", "Ready for review", "QA", "Blocked", "Shipped")


def metrics_cache_path(root):
    """Inside the git dir (shared by worktrees), so no file lands in a working tree."""
    common = git(root, "rev-parse", "--git-common-dir").stdout.strip() or ".git"
    return os.path.join(os.path.abspath(os.path.join(root, common)), "kanban-metrics.json")


def backlog_events(root):
    """Every card's column over time, from ONE `git log -p` pass over backlog.md (first-parent, oldest first):
    {title: [[unix time, [columns it is in, sorted; empty when gone]], ...]}; a title can sit in Shipped and Backlog at once. The file is replayed hunk by hunk, so no git call per card."""
    done = git(root, "log", "--first-parent", "--reverse", "-p", "-U0", "--no-color", "--format=@@@%H %ct", "--", "backlog.md")
    if done.returncode:
        return {}
    lines, events, last, ts = [], {}, {}, 0
    hunks, hunk = [], None

    def finish():
        for a, b, added, _o, _n in reversed(hunks):
            at = a - 1 if b else a
            lines[at:at + b] = added
        hunks.clear()
        col, seen = None, {}
        for line in lines:
            if line.startswith("## "):
                col = line[3:].strip()
            m = re.match(r"- (?:~~)?\*\*(.+?)\*\*", line)
            if m and col in METRICS_COLS:
                seen.setdefault(m.group(1), set()).add(col)
        for title in set(seen) | set(last):
            now = sorted(seen.get(title, ()))
            if last.get(title, []) != now:
                events.setdefault(title, []).append([ts, now])
                last[title] = now

    started = False
    for line in done.stdout.split("\n"):
        if hunk and (hunk[3] > 0 or hunk[4] > 0) and line[:1] in ("+", "-", "\\"):
            if line[0] == "+":
                hunk[2].append(line[1:])
                hunk[4] -= 1
            elif line[0] == "-":
                hunk[3] -= 1
            continue
        if line.startswith("@@@"):
            if started:
                finish()
            started, hunk = True, None
            try:
                ts = int(line.split()[1])
            except (IndexError, ValueError):
                ts = 0
            continue
        m = re.match(r"@@ -(\d+)(?:,(\d+))? \+\d+(?:,(\d+))? @@", line)
        if m:
            b = int(m.group(2) if m.group(2) is not None else 1)
            d = int(m.group(3) if m.group(3) is not None else 1)
            hunk = [int(m.group(1)), b, [], b, d]
            hunks.append(hunk)
    if started:
        finish()
    return events


def _percentile(values, p):
    """p50 is the true median (mean of the middle two when even); others are nearest-rank."""
    values = sorted(values)
    if p == 50:
        mid = len(values) // 2
        return values[mid] if len(values) % 2 else (values[mid - 1] + values[mid]) / 2
    return values[max(0, -(-len(values) * p // 100) - 1)]


def metrics_events(root):
    """backlog_events, cached in <git common dir>/kanban-metrics.json by the newest commit that touched backlog.md."""
    head = git(root, "log", "-1", "--format=%H", "--", "backlog.md").stdout.strip()
    path = metrics_cache_path(root)
    try:
        with open(path, encoding="utf-8") as f:
            cached = json.load(f)
        if head and cached.get("head") == head and cached.get("v") == 3 and isinstance(cached.get("events"), dict):
            return head, cached["events"]
    except (OSError, ValueError):
        pass
    events = backlog_events(root)
    try:
        write_atomic(path, json.dumps({"v": 3, "head": head, "events": events}))
    except OSError:
        pass
    return head, events


def _span(seconds):
    if seconds < 3600:
        return "%d min" % round(seconds / 60)
    if seconds < 86400 * 2:
        return "%.1f h" % (seconds / 3600)
    return "%.1f days" % (seconds / 86400)


def flow_metrics(root, days=30, now=None):
    """Flow numbers for the last `days` days and for all time, from history already kept (no new fields on cards).
    Each metric carries n, its sample size, and `few` when n is under 5."""
    now = int(now if now is not None else time.time())
    head, events = metrics_events(root)
    text = ""
    try:
        with open(os.path.join(root, "backlog.md"), encoding="utf-8") as f:
            text = f.read() + older_shipped(root)
    except OSError:
        pass
    stories = {}
    for m in re.finditer(r"^- (?:~~)?\*\*(.+?)\*\*(?:~~)? — .*? Story: `docs/superpowers/cards/([^`/]+)\.md`", text, re.M):
        stories[m.group(1)] = m.group(2)
    follow = set()
    fb = Board(root)
    flying = {c.title: col for c, col in fb.inflight_all()}
    started = {}  # an in-flight title: when it entered flight after its last ship (work item age)
    for c in [c for c, _ in fb.inflight_all()] + fb.cards("Blocked") + fb.cards("Backlog"):
        m = re.fullmatch(r"docs/superpowers/cards/([^/]+)\.md", c.field("Follow-up of").strip("` "))
        if m:
            follow.add(m.group(1))

    def followed(title):
        return stories.get(title) in follow
    cards = []
    for title, seq in events.items():
        ships, live = [], True  # a ship: Shipped and nowhere else, after the title was last live in another column
        for t, cols in seq:
            if LIVE_COLS & set(cols):
                live = True
            elif "Shipped" in cols and live:
                ships.append(t)
                live = False
        prev = -1
        mine = []
        for ship in ships:
            start = next((t for t, cols in seq if prev < t <= ship and set(INFLIGHT) & set(cols)), None)
            blocked = 0
            if start is not None:
                for i, (t, cols) in enumerate(seq):
                    if "Blocked" in cols and start <= t < ship:
                        end = seq[i + 1][0] if i + 1 < len(seq) else ship
                        blocked += max(0, min(end, ship) - t)
            again = any(t > ship and LIVE_COLS & set(cols) for t, cols in seq)
            mine.append({"title": title, "ship": ship, "cycle": ship - start if start is not None else None,
                         "blocked": blocked, "reopened": again})
            prev = ship
        if title in flying:
            started[title] = next((t for t, cols in seq if t > prev and set(INFLIGHT) & set(cols)), None)
        if mine and followed(title):
            mine[-1]["reopened"] = True
        cards.extend(mine)
    rev = git(root, "log", "--first-parent", "-i", "--grep=^revert", "--format=%ct").stdout.split()
    revert_times = [int(x) for x in rev if x.isdigit()]
    cl_text = ""
    try:
        with open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8") as f:
            cl_text = f.read()
    except OSError:
        pass
    releases = []  # (date as unix time, rolled back?)
    for part in re.split(r"^## ", cl_text, flags=re.M)[1:]:
        m = re.match(r"\[?[\w.\-]+\]? - (\d{4}-\d\d-\d\d)", part)
        if m:
            when = int(datetime.strptime(m.group(1), "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())
            releases.append((when, bool(re.search(r"^### Reverted", part, re.M))))

    def story_fixed(slug):
        try:
            with open(os.path.join(root, "docs", "superpowers", "cards", slug + ".md"), encoding="utf-8") as f:
                body = f.read()
        except OSError:
            return None
        done = re.search(r"^## Done\n(.*?)(?=^## |\Z)", body, re.M | re.S)
        if not done:
            return None
        return bool(FIX_WAVE.search(done.group(1)))

    first = min([c["ship"] for c in cards] or [now])

    def build(since):
        mine = [c for c in cards if c["ship"] >= since]
        span_days = max(7.0, (now - max(since, first)) / 86400)  # per week is never stated over less than a week
        timed = [c for c in mine if c["cycle"] is not None]
        cyc = [c["cycle"] for c in timed]
        fixes = [f for f in (story_fixed(stories[c["title"]]) for c in mine if c["title"] in stories) if f is not None]
        tot = sum(cyc)
        rel = [r for r in releases if r[0] >= since]
        out = {
            "shipped": {"n": len(mine), "value": len(mine), "per_week": round(len(mine) / (span_days / 7), 2),
                        "text": "%d shipped, %.1f per week" % (len(mine), len(mine) / (span_days / 7))},
            "cycle": {"n": len(cyc), "median": _percentile(cyc, 50) if cyc else None, "p85": _percentile(cyc, 85) if cyc else None},
            "blocked": {"n": len(timed), "seconds": sum(c["blocked"] for c in timed),
                        "share": round(sum(c["blocked"] for c in timed) / tot, 3) if tot else None},
            "fix_rounds": {"n": len(fixes), "with_fix": sum(fixes), "rate": round(sum(fixes) / len(fixes), 3) if fixes else None},
            "reopened": {"n": len(mine), "count": sum(c["reopened"] for c in mine)},
            "rollbacks": {"n": len(rel), "count": sum(1 for r in rel if r[1]) + sum(1 for t in revert_times if t >= since)},
        }
        c = out["cycle"]
        c["text"] = "median %s, p85 %s" % (_span(c["median"]), _span(c["p85"])) if cyc else "no data"
        b = out["blocked"]
        b["text"] = "%s blocked, %d%% of cycle time" % (_span(b["seconds"]), round(b["share"] * 100)) if b["share"] is not None else "no data"
        f = out["fix_rounds"]
        f["text"] = "%d of %d stories mention a fix (approximation)" % (f["with_fix"], f["n"]) if fixes else "no data"
        out["reopened"]["text"] = "%d of %d shipped cards came back" % (out["reopened"]["count"], len(mine))
        out["rollbacks"]["text"] = "%d rollback%s in %d release%s" % (out["rollbacks"]["count"], "" if out["rollbacks"]["count"] == 1 else "s", len(rel), "" if len(rel) == 1 else "s")
        for v in out.values():
            v["few"] = v["n"] < METRICS_FEW
        return out

    out = {"head": head, "days": days, "now": now, "window": build(now - days * 86400), "all": build(0), "cards": cards}
    p85 = out["all"]["cycle"]["p85"]
    out["sle"] = {"n": out["all"]["cycle"]["n"], "seconds": p85, "few": out["all"]["cycle"]["few"],
                  "text": "85%% of cards ship within %s (p85 cycle time, all time)" % _span(p85) if p85 is not None else "no data"}
    # an alert needs an SLE of 5+ cards: a smaller sample is noise
    out["age"] = [{"title": t, "column": flying[t], "seconds": now - started[t],
                   "over": p85 is not None and not out["sle"]["few"] and now - started[t] > p85} for t in flying if started.get(t) is not None]
    return out


METRIC_NAMES = (("shipped", "Shipped"), ("cycle", "Cycle time (in flight to Shipped)"), ("blocked", "Blocked time"),
                ("fix_rounds", "Fix-round rate"), ("reopened", "Reopened"), ("rollbacks", "Rollbacks"))


def metrics_text(data):
    out = []
    for key, label in (("window", "Last %d days" % data["days"]), ("all", "All time")):
        out.append(label)
        for k, name in METRIC_NAMES:
            v = data[key][k]
            out.append("  %-30s %s (n=%d%s)" % (name, v["text"], v["n"], ", too few cards" if v["few"] else ""))
        out.append("")
    sle = data["sle"]
    out.append("  %-30s %s (n=%d%s)" % ("Service level expectation", sle["text"], sle["n"], ", too few cards" if sle["few"] else ""))
    for a in data["age"]:
        out.append("  %-30s %s: %s in %s%s" % ("Work item age", a["title"], _span(a["seconds"]), a["column"], "  ALERT: past the SLE" if a["over"] else ""))
    out.append("")
    out.append("Derived from the git history of backlog.md and the archived stories; not a score, not used for sizing.")
    return "\n".join(out)


def metrics_command(root, args):
    days, as_json, i = 30, False, 0
    while i < len(args):
        if args[i] == "--json":
            as_json = True
        elif args[i] == "--days" and i + 1 < len(args) and args[i + 1].isdigit() and int(args[i + 1]) > 0:
            days, i = int(args[i + 1]), i + 1
        else:
            print("usage: board.py metrics [--json] [--days N]")
            return 1
        i += 1
    data = flow_metrics(root, days)
    print(json.dumps(data) if as_json else metrics_text(data))
    return 0
