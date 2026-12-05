"""kanban.retro: part of the split of board.py."""

import os
import re
from datetime import datetime

from .base import BoardError, write_atomic
from .lessons import FIX_WAVE, check_lesson_text
from .metrics import metrics_events
from .scratchpad import scratchpad_sections
from .steps import _steps_lock, read_steps
from .story import card_timeline


def retro(root, slug, line, candidates):
    """Write the scratchpad's `## Retro` block (before ## Release, replacing an older one); prints it."""
    if not re.fullmatch(r"[A-Za-z0-9][\w-]*", slug):
        raise BoardError("not a card slug: %s" % slug)
    if len(candidates) > 2:
        raise BoardError("at most 2 lesson candidates per card (got %d)" % len(candidates))
    line = " ".join(str(line).split())
    if not line:
        raise BoardError("--line says what slowed us (\"Nothing slowed us.\" is allowed)")
    candidates = [check_lesson_text(c) for c in candidates]
    with _steps_lock(root, slug):
        _retro(root, slug, line, candidates)


def _retro(root, slug, line, candidates):
    rel = "docs/superpowers/scratchpads/%s.md" % slug
    path = os.path.join(root, rel)
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        raise BoardError("no scratchpad " + rel)
    parts = scratchpad_sections(text)
    for e in read_steps(text):
        if e["state"] in ("skipped", "adopted") and not re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(e["name"]), line, re.I):
            print('WARNING: %s step "%s" is not named in the retro line' % (e["state"], e["name"]))
    fixes = len(FIX_WAVE.findall(parts.get("Done", "")))
    found = " ".join(parts.get("Open findings", "").split())
    title = re.match(r"# Scratchpad: (.+)", text)
    waits = 0
    if title:
        name = title.group(1).strip()
        commits = card_timeline(root, name, rel)
        if commits:  # entries into the Blocked column since the card's oldest timeline commit
            since = datetime.fromisoformat(commits[-1]["date"].replace("Z", "+00:00")).timestamp()
            seq = metrics_events(root)[1].get(name, [])
            waits = sum(1 for i, (ts, cols) in enumerate(seq)
                        if ts >= since and "Blocked" in cols and (i == 0 or "Blocked" not in seq[i - 1][1]))
    block = "## Retro\n\n- Slowed us: %s\n- Fix waves: %d\n- Open findings at ship: %s\n" % (
        line, fixes, "none" if not found or found.lower().rstrip(".") == "none" else found)
    if waits:
        block += "- Blocked waits: %d\n" % waits
    for c in candidates:
        block += "Lesson candidate: %s\n" % c
    head, sep, ledger = text.partition("\n## Ledger\n")
    head = re.sub(r"^## Retro[ \t]*\n.*?(?=^## |\Z)", "", head + "\n", flags=re.M | re.S).rstrip("\n") + "\n"
    m = re.search(r"^## Release[ \t]*$", head, re.M)
    head = head[:m.start()] + block + "\n" + head[m.start():] if m else head + "\n" + block
    write_atomic(path, head + (sep + ledger if sep else ""))
    print(block, end="")
