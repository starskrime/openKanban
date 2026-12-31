"""kanban.flow: part of the split of board.py."""

import json
import os
import re
import shutil
import tempfile
import textwrap
from datetime import date

from .base import BoardError, COLUMN, LEGACY, asked, card_slug, read_text
from .config import GATES, load_config
from .hooks import drop_lead
from .model import board_lock, card_slugs, open_version, save_board
from .moves import COLUMN_ARGS, _move_block
from .scratchpad import gaps, scratchpad_sections, worktree_of
from .state import tasks as listed_tasks
from .steps import read_steps, steps_expected, steps_framework, steps_groups, steps_next


def status(board, width=None):
    width = width or shutil.get_terminal_size((120, 24)).columns
    col = max(10, min(COLUMN, (width - 15) // 6))  # six columns and five " | " joints

    def cell(card, detail=True):
        lines = textwrap.wrap(card.title + (" HOLD" if card.hold else ""), col, subsequent_indent="  ")
        facts = " · ".join(x for x in (card.field("Size"), card.field("Phase")) if x)
        if detail and facts:
            lines += textwrap.wrap(facts, col, initial_indent="  ", subsequent_indent="  ")
        return lines + (["  +%d carried" % card.carried] if card.carried else [])

    flight = board.inflight_all()
    doing, review, qa, backlog, blocked = (board.cards(s) for s in ("Doing", "Ready for review", "QA", "Backlog", "Blocked"))
    first = board.sections.get("Shipped", "")
    columns = [
        ("DOING %d" % len(doing), [l for c in doing for l in cell(c)]),
        ("REVIEW %d" % len(review), [l for c in review for l in cell(c)]),
        ("QA %d" % len(qa), [l for c in qa for l in cell(c)]),
        ("BACKLOG %d" % len(backlog), [l for c in backlog for l in cell(c)]),
        ("BLOCKED %d" % len(blocked), [l for c in blocked for l in cell(c, detail=False)]),
        ("SHIPPED", [l for v in shipped_versions(first)[:4]
                     for l in textwrap.wrap(re.split(r"[:;,—]", v.replace(" (", " ", 1)[:-1])[0], col, subsequent_indent="  ")]),
    ]
    try:
        state = {"running": "RUNNING", "paused": "PAUSED since " + board.since,
                 "pausing": 'PAUSING after "%s"' % board.last_card}[board.state]
    except BoardError:
        state = "NO BOARD LINE"
    rule = "-+-".join("-" * col for _ in columns)
    rows = [[name for name, _ in columns]]
    for i in range(max(len(lines) for _, lines in columns)):
        rows.append([lines[i] if i < len(lines) else "" for _, lines in columns])
    out = [" | ".join(c.ljust(col) for c in row).rstrip() for row in rows]
    out = ["Board: " + state] + ["%s: %s" % kv for kv in (("Goal", board.goal), ("Run goal", board.run_goal)) if kv[1]] + ["", out[0], rule] + out[1:]
    out += ["", "In flight: %d/%d%s" % (len(flight), board.limit, " (%s)" % ", ".join(sec for _, sec in flight) if flight else "")]
    if len(flight) > board.limit:
        out.append("WARNING: more than one card in flight")
    for c, sec in (flight if board.limit > 1 or len(flight) > 1 else []):
        secs = scratchpad_sections(read_text(os.path.join(board.root, c.scratchpad))) if c.scratchpad else {}
        facts = [(k, (secs.get(h) or "").split("\n")[0].strip()) for k, h in (("worktree", "Worktree"), ("last", "Step"))]
        out += textwrap.wrap("%s [%s]%s" % (c.title, sec, "".join("  %s: %s" % (k, v) for k, v in facts if v and v != "none")),
                             width, initial_indent="  ", subsequent_indent="    ")
    card = board.doing
    if card and card.scratchpad:
        out += ["", "Scratchpad: " + card.scratchpad]
        steps = read_steps(read_text(os.path.join(board.root, card.scratchpad)))
        skipped = sum(e["state"] == "skipped" for e in steps)
        if skipped:
            out.append("skipped steps: %d" % skipped)
        adopted = sum(e["state"] == "adopted" for e in steps)
        if adopted:
            out.append("adopted steps: %d" % adopted)
    if open_version(board.root):
        out += ["", "Merged, not released yet: v%s (board.py release)" % open_version(board.root)]
    if state.startswith("PAUS"):
        out += ["", "/kanban resume to continue"]
    print("\n".join(out))


def pause(board, now):
    with board_lock(board.root):
        board.__init__(board.root)
        return _pause(board, now)


def _pause(board, now):
    today = date.today().isoformat()
    flight = board.doing_all
    held = board.paused_cards
    everything = board.line and board.state == "paused" and (not held or all(c.title in held for c in flight))
    if everything or (board.line and board.state == "paused" and not now):
        print("Already paused since %s." % board.since + (' Still paused: "%s".' % '", "'.join(held) if held else ""))
    elif now or not board.doing:
        board.set("paused (%s)" % today, "board paused")
        drop_lead(board.root)
        print("Paused." + ("".join(' "%s" is in %s: follow "Pause now" in SKILL.md.' % (c.title, col) for c, col in board.inflight_all())
                           if board.doing else ""))
    elif board.state == "pausing":
        print('Already pausing after "%s".' % board.last_card)
    else:
        names = [c.title for c in flight]
        _pausing(board, names)
        print('Pausing after "%s". No new card starts.' % '", "'.join(names))


def _pausing(board, names):
    """Writes `pausing (today) \u2014 after "A"` (or `after in-flight cards: "A", "B"`)."""
    form = 'after "%s"' % names[0] if len(names) == 1 else 'after in-flight cards: "%s"' % '", "'.join(names)
    board.set("pausing (%s) \u2014 %s" % (date.today().isoformat(), form), "board pausing")


def _budget(board, cards):
    """Lets `cards` cards run in all, those in flight included; returns the sentence for the user."""
    names = [c.title for c, _ in board.inflight_all()]
    left = max(cards - len(names), 0)
    board.set("running (%s) \u2014 cards left: %d" % (date.today().isoformat(), left), "board runs %d cards" % cards)
    if left:
        return " Runs %d more card%s, then pauses." % (left, "" if left == 1 else "s")
    return " Pauses after the cards in flight."


def resume(board, repaired, slug=None, cards=None, goal=None):
    with board_lock(board.root):
        board.__init__(board.root)
        return _resume(board, repaired, slug, cards, goal)


def _resume(board, repaired, slug=None, cards=None, goal=None):
    flight = card_slugs(board)
    if slug is not None and slug not in [sl for _, _, sl in flight]:
        print("no card in flight with the slug %s (in flight: %s)" % (slug, ", ".join(sl for _, _, sl in flight) or "none"))
        return 1
    drop_lead(board.root, slug)
    running = board.state == "running" and board.cards_left != 0  # a spent budget is not a run: resume lifts it
    if running and not cards:
        print("Already running.")
        return 0
    found = [] if running else gaps(board, slug)
    if found and not repaired:
        print("Not resumed. Reconcile each gap with git, correct the scratchpad, then `resume --repaired`:")
        print("\n".join("- " + g for g in found))
        return 1
    targets = [] if running else [c for c, _, sl in flight if slug is None or sl == slug]
    done = [c.title for c in targets]
    if board.state == "paused" and not board.paused_cards:
        left = [c.title for c, _, _ in flight if c.title not in done]
    else:
        left = [t for t in board.paused_cards if t not in done]
    if slug is not None and left:
        kind = "paused" if board.state == "paused" else "pausing"
        text = ('paused (%s) \u2014 cards: "%s"' % (board.since, '", "'.join(left)) if kind == "paused"
                else 'pausing (%s) \u2014 after %s' % (board.since, ('"%s"' % left[0]) if len(left) == 1
                                                       else 'in-flight cards: "%s"' % '", "'.join(left)))
        board.set(text, "board resumed for " + slug)
        print("Running." + "".join(' Resume "%s"%s.' % (c.title, " from " + c.scratchpad if c.scratchpad else "") for c in targets)
              + ' Still %s: "%s".' % (kind, '", "'.join(left)))
        return 0
    if not running and not cards:  # with a budget, _budget's one commit starts the run
        board.set("running", "board running")
    said = "Running." + "".join(' Resume "%s"%s.' % (c.title, " from " + c.scratchpad if c.scratchpad else "") for c in targets) \
        + (_budget(board, cards) if cards else "")
    if goal is not None:  # the CLI's --cards N starts a new run: its goal, or "" to clear; the web's per-card Start keeps it
        board.set_run_goal(goal)
    print(said + (" Run goal: %s." % goal if goal else ""))
    return 0


def _stale_pausing(board):
    return board.state == "pausing" and board.pausing_over()


def waits_on(board, card):
    """The `After:` card that has not shipped yet, or ""."""
    dep = card.field("After")
    shipped = shipped_entries(board.sections.get("Shipped", ""))
    return dep if dep and not any(dep == e["slug"] or dep.lower() == e["title"].lower() for e in shipped) else ""


def pad_blocked(board, card):
    """True when the card's scratchpad `## Step` line starts with "blocked". An approved card (an `Approved (you,` line) is never skipped."""
    if not card.scratchpad or "Approved (you," in card.text:
        return False
    text = read_text(os.path.join(board.root, card.scratchpad))
    return bool(re.search(r"^## Step[ \t]*\n+[ \t]*blocked", text, re.M | re.I))


def pick(board):
    with board_lock(board.root):
        board.__init__(board.root)  # decide on the file as it is now, not as it was read
        return _pick(board)


def _unreleased(board):
    """What a stopped board must not hide: cards merged for a release that has not run."""
    v = open_version(board.root)
    return " Merged and not released: v%s; `board.py release` puts it out." % v if v else ""


def _release_next(board):
    print("Release: every card of the run is merged and none is in flight. Run `board.py release` (v%s), then pick again." % open_version(board.root))
    return 0


def _pick(board):
    from .limits import forget, gave_up  # lazy: limits imports flow
    for c in board.cards("Backlog"):
        if c.hold and hold_reason(c) != "taken out by the user":  # that one keeps its agents, so they stay stopped; the release forgets them
            if board.cards_left is not None and gave_up(board.root, c):  # its slot goes to the smaller card that finishes it; forget makes this once
                board.set("running (%s) \u2014 cards left: %d" % (date.today().isoformat(), board.cards_left + 1), "a slot back from a card that was taken out")
            forget(board.root, c)  # here, as the HOLD may be taken off by hand later
    if _stale_pausing(board):
        last = board.last_card
        board.set("paused (%s)" % date.today().isoformat(), "board paused")
        if board.doing:
            print('Paused: "%s" is now in %s (the card "%s" was renamed or replaced). Stop here; /kanban pause now or resume to go on.' % (board.doing.title, board.inflight()[1], last) + _unreleased(board))
        else:
            print('Paused: "%s" is done. Stop here.' % last + _unreleased(board))
        return 1
    if board.state == "running" and board.cards_left == 0 and not board.doing_all:
        if open_version(board.root):
            return _release_next(board)
        board.set("paused (%s)" % date.today().isoformat(), "board paused")
        print("Paused: the run's cards are done. Stop here.")
        return 1
    reason = board.stop_reason()
    if reason:
        print(reason + " Stop here." + _unreleased(board))
        return 1
    picked, skipped = 0, []
    while board.state == "running" and board.cards_left != 0 and len(board.inflight_all()) < board.limit:
        backlog = board.cards("Backlog")
        k = -1
        for i, c in enumerate(backlog):
            if c.hold:
                continue
            if pad_blocked(board, c):
                why = '"%s": its scratchpad says blocked' % c.title
                if why not in skipped:
                    skipped.append(why)
                continue
            dep = waits_on(board, c)
            if dep:
                why = '"%s": waits on "%s" to ship' % (c.title, dep)
                if why not in skipped:
                    skipped.append(why)
                continue
            k = i
            break
        if k < 0:
            break
        first = backlog[k]
        phase = first.field("Phase")
        with open(board.path, "rb") as f:
            original = f.read()
        try:
            text = _move_block(board, "Backlog", k, "Doing")
            if board.cards_left is not None:  # a run budget: each card started takes one off, in the same commit; at 0 the board stays running until its cards leave flight, then pick pauses it
                text = text.replace("Board: " + board.line, "Board: running (%s) \u2014 cards left: %d" % (date.today().isoformat(), board.cards_left - 1), 1)
            save_board(board.root, text, 'board: "%s" to Doing' % first.title)
        except BaseException:
            fd, temp = tempfile.mkstemp(dir=board.root, prefix=".backlog-")
            with os.fdopen(fd, "wb") as f:
                f.write(original)
            os.chmod(temp, os.stat(board.path).st_mode & 0o777)
            os.replace(temp, board.path)
            raise
        board.__init__(board.root)
        picked += 1
        if not first.scratchpad:  # a new card; one back from Blocked or an approval keeps its count
            forget(board.root, first)
        if first.field("Branch") or phase not in ("", "intake"):
            print('Resume: "%s" (Phase: %s)' % (first.title, phase or "?"))
        else:
            print('Next: "%s"' % first.title)
    for why in skipped:
        print("skipped " + why)
    if picked:
        return 0
    flight = board.inflight_all()
    if flight:
        for card, column in flight:
            print('%s: "%s"' % (column, card.title))
        return 0
    if open_version(board.root):
        return _release_next(board)
    print("Nothing to pick: Backlog is empty or on HOLD.")
    return 1


def recall(board):
    """Puts every in-flight card back in front of a lead whose context was compacted: one line each; the scratchpad is read when its card is acted on."""
    rows = []
    for card, column, slug in card_slugs(board):
        pad = read_text(os.path.join(board.root, card.scratchpad)) if card.scratchpad else ""
        nxt = " ".join(scratchpad_sections(pad).get("Next action", "").split())[:200]
        rows.append('- "%s" (slug %s, %s, Phase: %s). %s' % (card.title, slug, column, card.field("Phase") or "?",
                    "Next: %s Scratchpad: %s" % (nxt or "see it.", card.scratchpad) if pad else "It has no scratchpad yet."))
    if not rows:
        return
    context = ("The Kanban board is %s. In flight now; read a card's scratchpad before you act on that card, and trust it over your own recollection:\n%s"
               % (board.state, "\n".join(rows)))
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context,
                                             "sessionTitle": session_title(board)}}))


def compact_instructions(board):
    """PreCompact's plain stdout: what a compaction must keep for each in-flight card."""
    cards = card_slugs(board)
    if not cards:
        return
    print("Keep for each in-flight Kanban card its title, slug, column, Phase and scratchpad path; the scratchpad is the memory of the card, "
          "so re-read it after the compaction:")
    for card, column, slug in cards:
        print("- %s (slug %s, %s, Phase: %s), scratchpad %s" % (card.title, slug, column, card.field("Phase") or "?", card.scratchpad or "none"))


def card_stage(phase):
    """(stage, where it ends) for a card's Phase: three agents work a card. Each start costs about 39k tokens, so size and build share one,
    and fixes, QA and ship another; review is the read-only openkanban:reviewer, which judges the diff without memory of writing it."""
    phase = phase.strip().lower()
    if phase == "review":
        return "review", "with your report"
    if phase in ("fix", "qa", "ship"):
        return "fixes, QA and ship", "after ship"
    return "size and build", "when the card is in Ready for review (`Phase: review`)"


def card_brief(board, slug, restart=False, skills=()):
    """The brief for one openkanban:card agent, or openkanban:card-ui (the same with browser tools) on a card marked `UI: yes.` (reference.md § Card lead)."""
    found, column = next(((c, sec) for c, sec, sl in card_slugs(board) if sl == slug), (None, None))
    if not found:
        raise BoardError("no in-flight card with the slug %s" % slug)
    stage, end = card_stage("qa" if column == "QA" else found.field("Phase"))
    if stage == "review":
        from .review import review_brief  # lazy: review imports flow
        return review_brief(board, found, slug)
    from .skills import skills_block  # lazy, as above
    bp = 'python3 "%s"' % os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "board.py")
    return ('Agent: openkanban:%s\nYou are the card agent for "%s" (slug `%s`, scratchpad `%s`). Run the `openkanban:card-lead` loop for this card only, '
            "for one stage, %s, from its scratchpad's Step (Phase: %s), reading the skill files named below, with the same gates, scratchpad and checkpoints; `board.py` means `%s`. "
            "Work this card only: no `board.py pick`, no other card, no question to the user. Stop %s, "
            "once the scratchpad's Step, Done and Next action name the next phase and the card and scratchpad are committed on main, replying "
            "\"Phase done: <next phase>\"; stop also after Blocked, or when a gate or hook says the board is paused (first save the card as "
            "card.md, Save for a pause, says). Reply in <=10 lines: column and Phase, version if shipped, what it waits on if Blocked, open findings."
            % ("card-ui" if found.field("UI").lower() == "yes" or re.search(r"^\s+UI: ?yes\b", found.text, re.M | re.I) else "card", found.title, slug, found.scratchpad or "docs/superpowers/scratchpads/%s.md" % slug, stage, found.field("Phase") or "?", bp, end)
            + "".join(' The board\'s %s: "%s"; judge the card against it.' % kv for kv in (("Product Goal", board.goal), ("run goal", board.run_goal)) if kv[1])
            + "".join(" Tasks: %d of %d done, next: %s." % (sum(bool(t.get("done")) for t in ts), len(ts), next((t["name"] for t in ts if not t.get("done")), "none left")) for ts in [listed_tasks(board.root, slug)] if ts)
            + skills_block(board.root, found, stage != "size and build", skills)
            + ("\nRestart: the last card agent failed with `Autocompact is thrashing`; resume from the scratchpad, read files only by line range "
               "(offset/limit, `graphify explain` first), pipe long Bash output through `| tail -20` or into a file, and never read a whole large file." if restart else ""))


def session_title(board):
    card = board.doing
    if card:
        return "Kanban · %s · %s" % (card.title, card.field("Phase") or "?")
    return "Kanban · " + ("paused" if board.state == "paused" else "idle")


def plan_progress(board, card):
    """(done, total) of the `### Task` sections fully ticked in the card's plan file (boxes when it has none); the card's worktree may hold a newer copy."""
    plan = card.field("Plan").strip("`")
    branch = card.field("Branch")
    for base in (worktree_of(board.root, branch) if branch else "", board.root):
        if plan and base and os.path.isfile(os.path.join(base, plan)):
            with open(os.path.join(base, plan), encoding="utf-8") as f:
                text = f.read()
            tasks = re.split(r"^### Task", text, flags=re.M)[1:]
            if tasks:
                ticks = [re.findall(r"^\s*- \[([ xX])\]", t, re.M) for t in tasks]
                return sum(bool(b) and " " not in b for b in ticks), len(tasks)
            boxes = re.findall(r"^\s*- \[([ xX])\]", text, re.M)
            return sum(b != " " for b in boxes), len(boxes)
    return 0, 0


def hold_reason(card):
    clause = r"HOLD: ?(.*?)(?:\.(?:\s|$)|$)"
    found = re.search(r"\b" + clause, card.fields) or re.search(r"^\s+" + clause, card.text, re.M)
    return (found.group(1).strip() or "Held") if found else ""


def brief(card, taken):
    out = {"title": card.title, "slug": card_slug(card, taken), "asked": asked(card), "phase": card.field("Phase"), "size": card.field("Size"),
           "hold": hold_reason(card), "quote": card.quote, "prompt": card.prompt, "accept": card.accept, "accept_invalid": card.accept_invalid}
    gate = re.search(r"Waits on you: approve (\w+)", card.fields)
    if gate and gate.group(1) in GATES:
        out["gate"] = gate.group(1)
    return out


def shipped_entries(text):
    """Structured Shipped lines: - **Title** — vX.Y.Z (date): clause. Story: `docs/superpowers/cards/<slug>.md`."""
    return [{"title": t, "version": v, "date": d, "clause": c, "slug": s} for t, v, d, c, s in re.findall(
        r"^- \*\*(.+?)\*\* — v?(\d+\.\d+\.\d+) \((\d{4}-\d\d-\d\d)\): (.*?)\.? Story: `docs/superpowers/cards/([^`/]+)\.md`\.?\s*$", text, re.M)]


def shipped_all(text, cap=200):
    """Structured entries plus a legacy entry per prose version they do not cover, newest first."""
    out = shipped_entries(text)
    seen = {e["version"] for e in out}
    prose = "\n".join(l for l in text.split("\n") if not l.startswith("- **"))
    for m in LEGACY.finditer(prose):
        v, d, c = m.groups()
        if v not in seen:
            seen.add(v)
            d = d if re.fullmatch(r"\d{4}-\d\d-\d\d", d) else ""
            out.append({"title": "v" + v, "version": v, "date": d, "clause": c.strip(), "slug": "v" + v.replace(".", "-"), "legacy": True})
    return sorted(out, key=lambda e: tuple(map(int, e["version"].split("."))), reverse=True)[:cap]


def shipped_versions(text):
    """Versions named in the Shipped prose, newest first, max 8: ["1.2.0 (Faster sync)"]."""
    found = {tuple(map(int, v.split("."))): "%s (%s)" % (v, w) for v, w in re.findall(r"v?(\d+\.\d+\.\d+) \(([^()]*)\)", text)}
    return [found[k] for k in sorted(found, reverse=True)[:8]]


def pane_data(board):
    taken = set()
    cfg = load_config(board.root)

    def fields(card):
        done, total = plan_progress(board, card)
        pad = os.path.join(board.root, card.scratchpad) if card.scratchpad else ""
        nxt = step = nstep = ""
        ticked = listed = 0
        if os.path.isfile(pad):
            with open(pad, encoding="utf-8") as f:
                text = f.read()
            secs = scratchpad_sections(text)
            nxt, step = secs.get("Next action", ""), secs.get("Step", "")
            boxes = re.findall(r"^\s*- \[([ xX])\]", secs.get("Done", ""), re.M)
            ticked, listed = sum(b != " " for b in boxes), len(boxes)
            # plan tasks in the live checklist ("- [x] Task 3 ...") are the one task count the tile shows three times
            tasks = re.findall(r"^\s*- \[([ xX])\] Task \d+", secs.get("Done", ""), re.M)
            if tasks:
                done = ticked = sum(b != " " for b in tasks)
                total = listed = len(tasks)
                step = re.sub(r"(?i)\btask \d+ of \d+", "task %d of %d" % (min(done + 1, total), total), step)
            mine = listed_tasks(board.root, card_slug(card, set(taken)))
            if mine:  # board.py task keeps them: the state file wins over the notes
                done = ticked = sum(bool(t.get("done")) for t in mine)
                total = listed = len(mine)
            if "Steps" in secs and cfg.get("steps") is not False:
                expected = steps_expected(steps_framework(cfg), card.field("Size"))
                nstep = steps_next(expected, steps_groups(steps_framework(cfg), card.field("Size")), read_steps(text))
        return {"title": card.title, "phase": card.field("Phase"), "size": card.field("Size"), "plan_done": done, "plan_total": total,
                "done_checked": ticked, "done_total": listed, "asked": asked(card), "slug": card_slug(card, taken), "quote": card.quote, "prompt": card.prompt, "accept": card.accept, "accept_invalid": card.accept_invalid, "step": step.split("\n")[0].strip(), "next_action": nxt.split("\n")[0].strip(), "next_step": nstep}

    cards = [dict(fields(c), column=sec) for c, sec in board.inflight_all()]
    try:
        from .watch import watch_rows
        seen = {r["slug"]: r for r in watch_rows(board.root, sle=False)}
    except Exception:
        seen = {}
    for c in cards:
        r = seen.get(c["slug"], {})
        c.update(last_activity=r.get("minutes"), stuck=r.get("verdict") if r.get("verdict") in ("idle", "looping") else "")
    doing = {k: v for k, v in cards[0].items() if k != "column"} if cards else None
    return {"state": board.state, "doing": doing, "cards": cards, "limit": board.limit, "column": board.inflight()[1],
            "col": next((k for k, v in COLUMN_ARGS.items() if v == board.inflight()[1]), ""),
            "blocked": [brief(c, taken) for c in board.cards("Blocked")],
            "backlog": [brief(c, taken) for c in board.cards("Backlog")],
            "blocked_waits": [(re.search(r"\bWaits (?:on|for) (.+?)(?:\. [A-Z]|\.$|\n)", c.fields or c.text.split('"')[-1]) or [0, ""])[1] for c in board.cards("Blocked")],
            "goal": board.goal, "run_goal": board.run_goal,
            "shipped": shipped_all(board.sections.get("Shipped", "")),
            "shipped_versions": shipped_versions(board.sections.get("Shipped", "").strip().split("\n\n")[0])}
