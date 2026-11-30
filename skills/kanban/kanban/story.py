"""kanban.story: part of the split of board.py."""

import json
import os
import re
from datetime import datetime, timezone

from .base import BoardError, card_slug, git, read_text
from .config import load_config
from .flow import hold_reason, shipped_all
from .model import Board, Card
from .moves import COLUMN_ARGS
from .scratchpad import scratchpad_sections
from .steps import steps_expected, steps_framework, steps_groups


CARD_CAP = 64 * 1024
STORY_KEYS = {"steps": "Steps", "done": "Done", "decisions": "Decisions", "open_findings": "Open findings", "tests": "Tests", "notes": "Notes", "evidence": "Evidence", "retro": "Retro", "release": "Release"}


def inside_docs(root, rel):
    """The real path of rel when it stays under docs/superpowers/, else ""."""
    base = os.path.realpath(os.path.join(root, "docs/superpowers"))
    path = os.path.realpath(os.path.join(root, rel))
    return path if rel and not os.path.isabs(rel) and path.startswith(base + os.sep) else ""


def changelog_section(root, version):
    text = read_text(os.path.join(root, "CHANGELOG.md"))
    for part in re.split(r"^## ", text, flags=re.M)[1:]:
        if re.match(r"\[?v?%s\]?(\s|$)" % re.escape(version), part):
            return part.partition("\n")[2].strip()
    return ""


def card_timeline(root, title, path):
    seen, out = set(), []
    for args in (["log", "-n", "200", "--format=%h%x09%aI%x09%s", "--", "backlog.md"],
                 ["log", "-n", "200", "--format=%h%x09%aI%x09%s", "-F", "-i", "--grep=backlog.md: " + title],
                 ["log", "-n", "200", "--follow", "--format=%h%x09%aI%x09%s", "--", path] if path else None):
        done = git(root, *args, timeout=5) if args else None
        if not done or done.returncode:
            continue
        for l in done.stdout.split("\n"):
            sha, _, rest = l.partition("\t")
            when, _, subject = rest.partition("\t")
            if sha and sha not in seen and (args[-1] not in ("backlog.md", "--grep=backlog.md: " + title) or title.lower() in subject.lower()):
                seen.add(sha)
                out.append({"sha": sha, "date": when, "subject": subject})
    def when(t):
        try:
            d = datetime.fromisoformat(t["date"].replace("Z", "+00:00"))
            return d if d.tzinfo else d.replace(tzinfo=timezone.utc)
        except ValueError:
            return datetime.min.replace(tzinfo=timezone.utc)
    return sorted(out, key=when, reverse=True)[:50]


def flight_columns(board):
    """(("doing", cards), ("review", cards), ("qa", cards)): the in-flight columns under their short names."""
    return tuple((arg, board.cards(sec)) for arg, sec in COLUMN_ARGS.items())


def followups_of(board, slug):
    """Cards whose Follow-up of points at this shipped story: [{title, column}], in-flight columns, Blocked, Backlog order."""
    out = []
    for col, cards in flight_columns(board) + (("blocked", board.cards("Blocked")), ("backlog", board.cards("Backlog"))):
        out += [{"title": c.title, "column": col} for c in cards if c.field("Follow-up of") == "docs/superpowers/cards/%s.md" % slug]
    return out


def card_story(root, slug):
    """A card's whole story for the details panel; BoardError 404 for a slug that is not on the board."""
    board = Board(root)
    taken, found, column = set(), None, ""
    for col, cards in flight_columns(board) + (("blocked", board.cards("Blocked")), ("backlog", board.cards("Backlog"))):
        for c in cards:
            if card_slug(c, taken) == slug and not found:
                found, column = c, col
    entry = None
    if not found:
        entry = next((e for e in shipped_all(board.sections.get("Shipped", ""), None) if e["slug"] == slug), None)
        if not entry:
            raise BoardError("not found", 404)
        column = "shipped"
    path, text, card, version = "", "", found, ""
    if found and found.scratchpad:
        path = found.scratchpad
    elif entry and not entry.get("legacy"):
        path = "docs/superpowers/cards/%s.md" % slug
    if path:
        real = inside_docs(root, path)
        text = read_text(real) if real else ""
        path = os.path.relpath(real, os.path.realpath(root)) if real else ""
    if entry:
        version = entry["version"]
        card = None
        line = scratchpad_sections(text).get("Card line", "") if text else ""
        if re.search(r"\*\*(.+?)\*\*", line.split("\n")[0]):
            card = Card(line)
    secs = {k: "" for k in STORY_KEYS}
    if text:
        found_secs = scratchpad_sections(text)
        for k, name in STORY_KEYS.items():
            secs[k] = found_secs.get(name, "")
    fields = {"size": "", "phase": "", "branch": "", "spec": "", "plan": "", "hold": "", "waits": "", "framework": "", "steps_expected": [], "steps_groups": []}
    quote = prompt = ""
    accept, accept_invalid = [], False
    if card:
        w = re.search(r"\bWaits (?:on|for) (.+?)(?:\. [A-Z]|\.$|\n)", card.fields or card.text.split('"')[-1])
        fields = {"size": card.field("Size"), "phase": card.field("Phase"), "branch": card.field("Branch"), "spec": card.field("Spec"),
                  "plan": card.field("Plan").strip("`"), "hold": hold_reason(card), "waits": w.group(1) if w else ""}
        quote, prompt, accept, accept_invalid = card.quote, card.prompt, card.accept, card.accept_invalid
    try:
        cfg = load_config(root)
        fields["framework"] = steps_framework(cfg)
        if cfg.get("steps") is not False:
            fields["steps_expected"] = steps_expected(fields["framework"], card.field("Size") if card else "")
            fields["steps_groups"] = steps_groups(fields["framework"], card.field("Size") if card else "")
    except BoardError:
        pass
    plan_tasks = []
    real = inside_docs(root, fields["plan"]) if fields["plan"] else ""
    if real:
        plan_tasks = [{"n": int(n), "title": t.strip()} for n, t in re.findall(r"^### Task (\d+): (.+)$", read_text(real), re.M)]
    reply = {"title": card.title if card else (entry["title"] if entry else slug), "column": column, "quote": quote, "prompt": prompt, "accept": accept, "accept_invalid": accept_invalid,
             "fields": fields, "plan_tasks": plan_tasks, "sections": secs, "notes": card.notes if card else [],
             "timeline": card_timeline(root, card.title if card else entry["title"], path) if card or entry and not entry.get("legacy") else [],
             "followups": followups_of(board, slug) if entry and not entry.get("legacy") else [],
             "changelog": changelog_section(root, version) if version else "", "legacy": bool(entry and entry.get("legacy")), "truncated": False,
             "can_follow_up": bool(entry and not entry.get("legacy") and path and os.path.isfile(inside_docs(root, path)))}
    while len(json.dumps(reply).encode("utf-8")) > CARD_CAP:
        texts = {("s", k): v for k, v in reply["sections"].items()}
        texts.update({("r", k): reply[k] for k in ("changelog", "quote", "prompt")})
        big = max(texts, key=lambda k: len(texts[k]))
        if texts[big]:
            cut = texts[big][:len(texts[big]) // 2]
            if big[0] == "s":
                reply["sections"][big[1]] = cut
            else:
                reply[big[1]] = cut
        elif reply["plan_tasks"]:
            reply["plan_tasks"].pop()
        elif reply["timeline"]:
            reply["timeline"].pop()
        else:
            break
        reply["truncated"] = True
    return reply
