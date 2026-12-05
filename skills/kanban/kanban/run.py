"""kanban.run: the end-of-run review and retro. Both only print: they propose, the user decides."""

import os
import re
from datetime import datetime, timezone

from .base import git, read_text
from .flow import shipped_entries, waits_on
from .lessons import lessons_data
from .metrics import _span, flow_metrics, metrics_events
from .model import Board
from .scratchpad import scratchpad_sections


def run_start(root):
    """When this run began: the newest `board running` or `board runs N cards` commit of backlog.md (0: none yet)."""
    out = git(root, "log", "-1", "-E", "--grep=^backlog.md: board (running|runs [0-9]+ cards)$", "--format=%ct", "--", "backlog.md").stdout.strip()
    return int(out) if out.isdigit() else 0


def _run(root, now):
    """(board, run start as text, flow metrics, [(ship record, Shipped entry or None)] for the cards shipped this run, newest first)."""
    board, start, data = Board(root), run_start(root), flow_metrics(root, now=now)
    entries = {e["title"]: e for e in shipped_entries(board.sections.get("Shipped", ""))}
    latest = {c["title"]: c for c in data["cards"] if c["ship"] >= start}
    shipped = sorted(((c, entries.get(c["title"])) for c in latest.values()), key=lambda x: -x[0]["ship"])
    since = datetime.fromtimestamp(start, timezone.utc).strftime("%Y-%m-%d %H:%M UTC") if start else "the board began"
    return board, since, data, shipped


def _words(text):
    return set(re.findall(r"[a-z]{4,}", text.lower()))


def _blocked_since(seq):
    """When a card last entered Blocked, from its backlog_events [[time, columns], ...]; no committed entry: now (this run)."""
    since, was = float("inf"), False
    for t, cols in seq:
        if "Blocked" in cols and not was:
            since = t
        was = "Blocked" in cols
    return since if was else float("inf")


def run_review(root, now=None):
    board, since, data, shipped = _run(root, now)
    start = run_start(root)
    out = ["Run review (since %s)" % since,
           "Product Goal: " + (board.goal or "none (write a Goal: line under the Board: line in backlog.md)"),
           "Run goal: " + (board.run_goal or "none"),
           "Shipped this run (%d):" % len(shipped)]
    out += ["- %s — v%s: %s" % (c["title"], e["version"], e["clause"]) if e else "- " + c["title"] for c, e in shipped]
    out.append("Not shipped:")
    nots = ["- %s: in %s, Phase: %s" % (c.title, col, c.field("Phase") or "?") for c, col in board.inflight_all()]
    events, olds = metrics_events(root)[1], []
    for c in board.cards("Blocked"):
        why = re.search(r"\bWaits ((?:on|for) .+?)(?:\. [A-Z]|\.$|\n)", c.fields)
        line = "- %s: Blocked, %s" % (c.title, "waits " + why.group(1) if why else "no reason on the card")
        (olds if _blocked_since(events.get(c.title, [])) < start else nots).append(line)
    out += nots or ["- none"]
    if olds:
        out += ["Still blocked from before this run (%d):" % len(olds)] + olds
    out.append("Age alerts:")
    out += ["- %s: %s in flight, past the SLE (%s)" % (a["title"], _span(a["seconds"]), _span(data["sle"]["seconds"]))
            for a in data["age"] if a["over"]] or ["- none"]
    goal = _words(board.goal + " " + board.run_goal)
    backlog = board.cards("Backlog")

    def rank(c):  # goal cards first, cards that cannot start last, the rest where they are
        if c.hold or waits_on(board, c):
            return 2
        return 0 if goal & _words(" ".join((c.title, c.quote, c.prompt))) else 1
    order = sorted(backlog, key=rank)
    if [c.title for c in order] != [c.title for c in backlog]:
        out.append("Proposed Backlog order (changes nothing; reorder backlog.md yourself or tell /kanban):")
        out += ["%d. %s" % (i + 1, c.title) for i, c in enumerate(order)]
    else:
        out.append("Backlog order stands: no change proposed.")
    print("\n".join(out))
    return 0


def run_retro(root, now=None):
    _board, since, _data, shipped = _run(root, now)
    out = ["Run retro (since %s)" % since, "Cards shipped this run: %d" % len(shipped)]
    if not shipped:
        print("\n".join(out + ["Nothing to add up."]))
        return 0
    fixes = fixed = waits = 0
    slugs = []
    for _c, e in shipped:
        if not e:
            continue
        slugs.append(e["slug"])
        retro = scratchpad_sections(read_text(os.path.join(root, "docs", "superpowers", "cards", e["slug"] + ".md"))).get("Retro", "")
        n = int((re.search(r"^- Fix waves: (\d+)", retro, re.M) or [0, "0"])[1])
        fixes, fixed = fixes + n, fixed + (n > 0)
        waits += int((re.search(r"^- Blocked waits: (\d+)", retro, re.M) or [0, "0"])[1])
    blocked = sum(c["blocked"] for c, _ in shipped)
    repeated = [c for c in lessons_data(root)["candidates"] if c["count"] >= 2 and set(c["cards"]) & set(slugs)]
    out += ["Fix waves: %d (in %d of %d cards)" % (fixes, fixed, len(shipped)),
            "Blocked waits: %d (%s blocked in flight)" % (waits, _span(blocked)),
            "Repeated lesson candidates: " + ("; ".join('"%s" (%s, %d cards)' % (c["text"], c["id"], c["count"]) for c in repeated) or "none")]
    ideas = ['accept the lesson candidate "%s" (%s, in %d cards): the Lessons panel on the web board, or `board.py lessons accept %s` in your terminal'
             % (c["text"], c["id"], c["count"], c["id"]) for c in repeated]
    if fixed and fixed * 2 >= len(shipped):
        ideas.append('fewer fix rounds (%d of %d cards needed one): `board.py add "Cut fix rounds: %d of %d cards of the run since %s needed one"`'
                     % (fixed, len(shipped), fixed, len(shipped), since))
    if waits or blocked:
        ideas.append('shorter blocked waits (%d waits, %s blocked): `board.py add "Shorten blocked waits: %d in the run since %s"`'
                     % (waits, _span(blocked), waits, since))
    out.append("Improvements (proposals only; nothing changes until you act):")
    out += ["Improvement %d: %s" % (i + 1, x) for i, x in enumerate(ideas[:2])] or ["- none"]
    print("\n".join(out))
    return 0
