"""kanban.cards: part of the split of board.py."""

import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import time
from datetime import date

from .base import BoardError, INFLIGHT, card_block, card_slug, common_file, git, warn, write_atomic
from .config import GATES, load_config
from .flow import shipped_all
from .model import Board, Card, board_locked, card_slugs, save_board, shipping_title
from .moves import COLUMN_ARGS, _pad_branch
from .ship import default_branch
from .state import read_state
from .steps import _steps_card, _steps_pad, done_message, done_missing, steps_ship_check
from .story import inside_docs


def events_path(root):
    return os.path.join(root, ".claude", "kanban-events.jsonl")


def add_event(root, text):
    os.makedirs(os.path.join(root, ".claude"), exist_ok=True)
    with open(events_path(root), "a", encoding="utf-8") as f:
        f.write(json.dumps({"at": date.today().isoformat(), "text": text, "read": False}) + "\n")


LISTENER_FRESH = 15  # seconds: the band mod beats every 5


def _beat(root):
    """The band mod's heartbeat (kanban-session.json) when it beat in the last LISTENER_FRESH seconds, else None."""
    try:
        with open(common_file(root, "kanban-session.json"), encoding="utf-8") as f:
            beat = json.load(f)
        return beat if abs(time.time() - float(beat["ts"]) / 1000) < LISTENER_FRESH else None
    except Exception:
        return None


def listener_alive(root):
    """True when a Claude Code session with the band mod beat in the last LISTENER_FRESH seconds."""
    return _beat(root) is not None


def lead_working(root):
    """True when that session's main loop is mid-turn (the beat's busy flag): the board is at work, not idle."""
    return bool((_beat(root) or {}).get("busy"))


def add_start(root):
    """Mark a web Start for the band mod: a fresh id in kanban-start.json. Returns the id."""
    sid = secrets.token_hex(16)
    with open(common_file(root, "kanban-start.json"), "w", encoding="utf-8") as f:
        json.dump({"id": sid, "ts": int(time.time() * 1000)}, f)
    return sid


def unread_events(root):
    """"Changed on the web board: a; b" once. The file is claimed by a rename first, so an event added meanwhile is kept for next time; read rows are deleted. Empty when none; never raises."""
    path, mine = events_path(root), events_path(root) + ".reading"
    try:
        if os.path.exists(mine + ".new"):  # crash between replace and remove: fold it in
            with open(mine, "a", encoding="utf-8") as f, open(mine + ".new", encoding="utf-8") as g:
                f.write(g.read())
            os.remove(mine + ".new")
        if os.path.exists(path):
            if os.path.exists(mine):  # left by a crash: read it too, first
                fresh = mine + ".new"
                os.replace(path, fresh)  # claimed: an add_event from now on starts a new file
                with open(mine, "a", encoding="utf-8") as f, open(fresh, encoding="utf-8") as g:
                    f.write(g.read())
                os.remove(fresh)
            else:
                os.replace(path, mine)
        if not os.path.exists(mine):
            return ""
        with open(mine, encoding="utf-8") as f:
            rows = [json.loads(l) for l in f if l.strip()]
        os.remove(mine)
        new = [r["text"] for r in rows if not r.get("read")]
        return "Changed on the web board: " + "; ".join(new) if new else ""
    except Exception:
        return ""


def require_clean(root):
    if git(root, "diff", "--quiet", "HEAD", "--", "backlog.md").returncode:
        raise BoardError("backlog.md has uncommitted changes (yours or Claude's). Commit or wait, then try again.", 409)


def find_editable(root, slug, frm=None, was=None):
    """(board, lines, start, end, card, titles) of a Backlog/Blocked card by slug, found inside its own section; BoardError when Doing, Shipped or gone."""
    board = Board(root)
    stale = BoardError("The board changed; try again.", 409)
    taken, hit, nth, titles = set(), None, 0, []
    for col, name in (("doing", "Doing"), ("review", "Ready for review"), ("qa", "QA"), ("blocked", "Blocked"), ("backlog", "Backlog")):
        seen = []
        for c in board_cards(root, name):
            if card_slug(c, taken) == slug and not hit:
                hit, nth = (c, col, name), seen.count(c.title)
            seen.append(c.title)
            titles.append(c.title)
    if hit and hit[1] in ("doing", "review", "qa"):
        raise BoardError("Claude is working on this card.", 409)
    if not hit:
        if any(e["slug"] == slug for e in shipped_all(board.sections.get("Shipped", ""), None)):
            raise BoardError("Shipped cards are history.")
        raise stale
    if (frm and frm != hit[1]) or (was is not None and was != hit[0].title):
        raise stale
    lines = board.text.split("\n")
    h = next((i for i, l in enumerate(lines) if l.rstrip() == "## " + hit[2]), None)
    if h is None:
        raise stale
    stop = next((i for i in range(h + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    found = [i for i in range(h + 1, stop) if lines[i].startswith(("- **%s**" % hit[0].title, "- ~~**%s**" % hit[0].title))]
    if nth >= len(found):
        raise stale
    return board, lines, found[nth], card_block(lines, found[nth]), hit[0], titles


@board_locked
def edit_card(root, slug, title=None, prompt=None, was=None, accept=None):
    """Rewrites a Backlog/Blocked card's title, Prompt and/or Accept line only; one commit."""
    require_clean(root)
    if accept is not None:
        if not isinstance(accept, list) or not all(isinstance(x, str) for x in accept):
            raise BoardError("Accept must be a list of texts.")
        accept = [" ".join(x.split()) for x in accept]
        accept = [x for x in accept if x]
        if len(accept) > 3:
            raise BoardError("Accept has %d items; the most is 3. Remove %d." % (len(accept), len(accept) - 3), 400)
        for n, x in enumerate(accept, 1):
            for bad, why in ((len(x) > 200, "is %d characters; the most is 200" % len(x)), ('"' in x, "has a double quote"), (";" in x, "has a semicolon")):
                if bad:
                    raise BoardError("Accept item %d %s." % (n, why), 400)
    if title is not None:
        title = title.strip()
        if (not title or "\n" in title or "\r" in title or "**" in title or '"' in title or len(title) > 120
                or title[0] == "*" or title[-1] == "*" or "(asked " in title):
            raise BoardError("The title must be one line of 1 to 120 characters, without ** or quotes, a leading or trailing *, or (asked.")
    if prompt is not None:
        prompt = " ".join(prompt.replace('"', "").split())
        if len(prompt) > 1000:
            raise BoardError("The prompt is limited to 1000 characters.")
    board, lines, start, end, card, others = find_editable(root, slug, None, was)
    old = card.title
    if title is not None and title != old:
        if title in others:
            raise BoardError("Another card already has that title.")
        new_slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
        if any(not e.get("legacy") and (e["title"] == title or e["slug"] == new_slug) for e in shipped_all(board.sections.get("Shipped", ""), None)):
            raise BoardError("A shipped card already has that title.")
    if title is not None:
        lines[start] = lines[start].replace("**%s**" % old, "**%s**" % title, 1)
    if prompt is not None:
        at = next((i for i in range(start + 1, end) if lines[i].startswith("  Prompt:")), None)
        if at is not None:
            lines[at:at + 1] = ["  Prompt: " + prompt] if prompt else []
        elif prompt:
            lines.insert(start + 1, "  Prompt: " + prompt)
    if accept is not None:
        at = next((i for i in range(start + 1, end) if lines[i].startswith("  Accept:")), None)
        if at is not None:
            lines[at:at + 1] = ["  Accept: " + "; ".join(accept)] if accept else []
        elif accept:
            pa = next((i for i in range(start + 1, end + 1) if lines[i].startswith("  Prompt:")), start)
            lines.insert(pa + 1, "  Accept: " + "; ".join(accept))
    if "\n".join(lines) == board.text:
        return "Nothing changed."
    save_board(root, "\n".join(lines), "backlog.md: %s edited (web)" % (title or old))
    add_event(root, '"%s" edited%s' % (old, " (now \"%s\")" % title if title and title != old else ""))


@board_locked
def add_card(root, title, words, extra="", event=None, after=""):
    """Adds a Backlog card at the bottom, in the /kanban backlog add format; one commit. `extra` is server-written fields after Phase; `after` (a card's title or slug, on the board or in Shipped) adds `After:` so pick waits on it. Returns its title."""
    words = " ".join(str(words).split())
    if not words:
        raise BoardError("Write your words first.", 400)
    if len(words) > 4000:
        raise BoardError("Your words are limited to 4000 characters.", 400)
    if re.search(r'"\.?\s+Size:', words):
        words = words.replace('"', "'")  # a quote must not end the user: field early
    title = " ".join(str(title or "").replace("**", "").split())
    if not title:
        title = " ".join(words.replace("**", "").replace('"', "").split()[:8]).strip("* ")
        title = title[:120].strip("* ") or "New card"
    if len(title) > 120 or '"' in title or title[0] == "*" or title[-1] == "*" or "(asked " in title:
        raise BoardError("The title must be one line of 1 to 120 characters, without quotes, a leading or trailing *, or (asked.", 400)
    require_clean(root)
    board = Board(root)
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    taken = [c.title for n in INFLIGHT + ("Blocked", "Backlog") for c in board.cards(n)]
    def same(t):  # slugs when there is one; a title with no a-z0-9 compares as lowercase text
        return (re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-") == slug) if slug else t.lower() == title.lower()
    if title in taken or any(same(t) for t in taken) \
            or any(not e.get("legacy") and (e["title"] == title or (e["slug"] == slug if slug else e["title"].lower() == title.lower())) for e in shipped_all(board.sections.get("Shipped", ""), None)):
        raise BoardError("Another card already has that title.", 409)
    if after:
        named = [(c.title, card_slug(c, set())) for n in INFLIGHT + ("Blocked", "Backlog") for c in board.cards(n)]
        named += [(e["title"], e["slug"]) for e in shipped_all(board.sections.get("Shipped", ""), None) if not e.get("legacy")]
        dep = next((t for t, s in named if after == s or after.lower() == t.lower()), None)
        if dep is None:  # a typo would wait forever
            raise BoardError('--after names no card on the board or in Shipped: "%s".' % after, 404)
        extra = " After: `%s`." % dep + extra
    lines = board.text.split("\n")
    h = next((i for i, l in enumerate(lines) if l.rstrip() == "## Backlog"), None)
    if h is None:
        raise BoardError("backlog.md has no ## Backlog section.", 409)
    stop = next((i for i in range(h + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    at = stop
    while at > h + 1 and not lines[at - 1].strip():
        at -= 1
    line = '- **%s** (asked %s) \u2014 user: "%s". Size: ?. Phase: intake.' % (title, date.today().isoformat(), words) + extra
    if at == h + 1:
        lines[at:at] = ["", line]
        if lines[at + 2:at + 3] != [""]:
            lines.insert(at + 2, "")
    else:
        lines.insert(at, line)
    save_board(root, "\n".join(lines), "backlog.md: card \u2014 %s (web)" % title)
    add_event(root, event or 'added "%s"' % title)
    return title


def followup_card(root, slug, kind, words):
    """A Backlog card asking for a bug fix or feature on top of an archived Shipped story; the story stays as it is. Returns its title."""
    kind = str(kind or "feature")
    if kind not in ("bug", "feature"):
        raise BoardError("Kind must be bug or feature.", 400)
    board = Board(root)
    entry = next((e for e in shipped_all(board.sections.get("Shipped", ""), None) if not e.get("legacy") and e["slug"] == str(slug)), None)
    path = "docs/superpowers/cards/%s.md" % slug
    real = inside_docs(root, path) if entry else ""
    if not real or not os.path.isfile(real):
        raise BoardError("Only a shipped card with a story can take a follow-up.", 404)
    extra = " Follow-up of: `%s` (v%s). Kind: %s." % (path, entry["version"], kind)
    base = ("Follow-up: " + entry["title"])[:120].strip("* ")
    for n in range(1, 60):
        title = base if n == 1 else "%s (%d)" % (base[:110].strip("* "), n)
        try:
            return add_card(root, title, words, extra, 'added follow-up "%s" of "%s"' % (title, entry["title"]))
        except BoardError as e:
            if e.code != 409 or "title" not in str(e):
                raise
    raise BoardError("Too many follow-ups with this title.", 409)


@board_locked
def hold_card(root, slug, note="", release=False, was=None):
    """Saves a dated Note line under a held Backlog/Blocked card and/or removes its HOLD clause; one commit."""
    require_clean(root)
    note = " ".join(note.replace('"', "").split())
    if len(note) > 1000:
        raise BoardError("The note is limited to 1000 characters.")
    board, lines, start, end, card, _ = find_editable(root, slug, None, was)
    if not card.hold:
        raise BoardError("This card has no HOLD." if release else "Only held cards take a note here.")
    if not (note or release):
        raise BoardError("Write a note first.")
    if release:
        first = lines[start]
        found = re.search(r'"\.?\s+(Size:.*)', first)
        cut = found.start(1) if found else len(first)
        tail = re.sub(r" ?\bHOLD:.*?(?:\.(?=\s|$)|$)", "", first[cut:], count=1)
        lines[start] = first[:cut] + tail
        if Card(lines[start]).hold or first[:cut] != lines[start][:cut]:
            raise BoardError("Could not release this card safely; edit backlog.md by hand.")
        own = [i for i in range(start + 1, end) if re.match(r"\s+HOLD:", lines[i])]
        for i in reversed(own):
            del lines[i]
        end -= len(own)
    if note:
        mine = [i for i in range(start + 1, end) if lines[i].startswith("  Note (you, ")]
        at = mine[-1] if mine else next((i for i in range(start + 1, end) if lines[i].startswith("  Prompt:")), start)
        lines.insert(at + 1, "  Note (you, %s): %s" % (date.today().isoformat(), note))
    save_board(root, "\n".join(lines), "backlog.md: %s %s (web)" % (card.title, "released" if release else "noted"))
    if release:
        from .limits import forget  # lazy: limits imports this module's users
        forget(root, card)
    add_event(root, '"%s" %s%s' % (card.title, "released" if release else "noted", ": " + note if note else ""))


def board_cards(root, name):
    board = Board(root)
    return board.cards(name)


@board_locked
def remove_card(root, slug, frm, title=None):
    """Deletes a Backlog/Blocked card's whole block; one commit."""
    if not frm:
        raise BoardError("from is required.")
    require_clean(root)
    board, lines, start, end, card, _ = find_editable(root, slug, frm, title)
    del lines[start:end]
    if lines[start - 1] == "" and start < len(lines) and lines[start] == "":
        del lines[start]  # the section lost its only card: one blank line, not two
    save_board(root, "\n".join(lines), "backlog.md: %s removed (web)" % card.title)
    add_event(root, '"%s" removed' % card.title)


def move_card(root, title, to, frm=None, *args, **kw):
    """_move_card, but no card leaves flight while one ships: the ship holds the board lock for minutes, so the answer comes at once."""
    ships = shipping_title(common_file(root, "kanban-shipping")) if frm in COLUMN_ARGS else ""
    if ships:
        raise BoardError('"%s" is shipping; take this card out when that is done.' % ships, 409)
    return _move_card(root, title, to, frm, *args, **kw)


@board_locked
def _move_card(root, title, to, frm=None, reason=None, before=None, approved=None, via="web"):
    """Moves a card (with its indented lines) to Backlog or Blocked in backlog.md and commits that file alone. A card in flight leaves only when `frm`
    names its column: the user took it out on the web board. It then waits for the user, and its branch, worktree and files stay."""
    board = Board(root)
    if to not in ("backlog", "blocked", "backlog-top"):
        raise BoardError("unknown column")
    reason = " ".join((reason or "").replace('"', "").split())[:200].strip()
    if to == "blocked" and not reason:
        raise BoardError("Say what the card waits for.")
    if before and to != "backlog":
        raise BoardError("before only works within the Backlog.")
    require_clean(root)
    if frm:
        src = dict(COLUMN_ARGS, backlog="Backlog", blocked="Blocked").get(frm)
        if not src or not any(c.title == title for c in board.cards(src)):
            raise BoardError("The board changed; try again.", 409)
    else:
        src = next((n for n in ("Backlog", "Blocked") if any(c.title == title for c in board.cards(n))), None)
        if not src:
            if any(c.title == title for sec in INFLIGHT for c in board.cards(sec)):
                raise BoardError("Claude is working on this card.", 409)
            raise BoardError("only a card in Backlog or Blocked can move (Doing, Ready for review, QA and Shipped are read-only)")
    dest = "Blocked" if to == "blocked" else "Backlog"
    if before and not any(c.title == before for c in board.cards("Backlog")):
        raise BoardError("The board changed; try again.", 409)

    def section_end(lines, h):
        return next((i for i in range(h + 1, len(lines)) if lines[i].startswith("## ")), len(lines))

    def card_title(line):
        found = re.match(r"- (?:~~)?\*\*(.+?)\*\*", line)
        return found.group(1) if found else None

    slug = next((sl for c, _, sl in card_slugs(board) if c.title == title), None) if src in INFLIGHT else None
    lines = board.text.split("\n")
    def heading(name):
        return next(i for i, l in enumerate(lines) if l.rstrip() == "## " + name)

    h = heading(src)
    start = next(i for i in range(h + 1, section_end(lines, h)) if card_title(lines[i]) == title)
    end = card_block(lines, start)
    block = lines[start:end]
    if before and src == "Backlog":
        nxt = next((i for i in range(end, section_end(lines, h)) if lines[i].strip()), None)
        if before == title or (nxt is not None and card_title(lines[nxt]) == before):
            return "Already there."
    block[0] = re.sub(r"\s+Waits on (?:user|you): [^\n]*\.\s*$", "", block[0])
    if approved:
        block.append("  Approved (you, %s): %s" % (date.today().isoformat(), approved))
    if slug:
        block[0] = block[0].rstrip() + ("" if Card(block[0]).field("Branch") else _pad_branch(root, slug))
        branch, main = Card(block[0]).field("Branch"), default_branch(root)
        if src == "QA" and branch and main and git(root, "merge-base", "--is-ancestor", "refs/heads/" + branch, "refs/heads/" + main).returncode == 0:
            raise BoardError("%s is already merged into %s, so this card cannot be taken out: finish the ship (`board.py ship %s`)." % (branch, main, slug), 409)
        block[0] += " HOLD: taken out by the user." if dest == "Backlog" else ""
        if dest == "Backlog" and not Card(block[0]).hold:
            raise BoardError("This card has no Size: to put the HOLD after; edit backlog.md by hand.")
    if to == "blocked":
        block[0] += " Waits on user: %s." % reason
    del lines[start:end]
    if lines[start - 1] == "" and start < len(lines) and lines[start] == "":
        del lines[start]  # the section just lost its only card: one blank line, not two
    h = heading(dest)
    body_end = section_end(lines, h)
    filled = [i for i in range(h + 1, body_end) if lines[i].strip()]
    if before:
        at = next(i for i in filled if card_title(lines[i]) == before)
        lines[at:at] = block
    elif not filled:
        lines[h + 1:h + 1] = [""] + block
    else:
        at = filled[0] if to == "backlog-top" else filled[-1] + 1
        lines[at:at] = block
    if "\n".join(lines) == board.text:
        return "Already there."
    label = "top of Backlog" if to == "backlog-top" else "Backlog, before " + before if before else dest
    try:
        save_board(root, "\n".join(lines), "backlog.md: %s %s (%s)" % (title, "approved " + approved if approved else "moved to " + label, via))
    except BoardError as e:
        raise BoardError("moved in backlog.md, but " + str(e))
    if slug:
        from .hooks import drop_lead  # lazy, as in hold_card
        drop_lead(root, slug)
        add_event(root, '"%s" taken out of %s by the user, now in %s: its agent saves and stops by itself; do not dispatch it again, pick the next card' % (title, src, dest))
        return
    add_event(root, "approved %s on %s" % (approved, title) if approved else '"%s" moved to %s' % (title, label))


@board_locked
def approve_card(root, slug, gate, via="web"):
    """The user approves the gate a Blocked card waits on: Approved line, card to the top of Backlog; one commit."""
    if gate not in GATES:
        raise BoardError("gate must be one of " + ", ".join(GATES))
    require_clean(root)
    card = find_editable(root, slug, "blocked")[4]
    if not re.search(r"Waits on you: approve %s\b" % gate, card.fields):
        raise BoardError("The board changed; try again.", 409)
    move_card(root, card.title, "backlog-top", "blocked", approved=gate, via=via)


NOTIFY_EVENTS = ("shipped", "blocked", "gate")
NOTIFY_CAP = 200


def notify_log(root):
    """kanban-notify.jsonl in the git common dir: shared by every worktree, never committed."""
    out = git(root, "rev-parse", "--git-common-dir")
    if out.returncode:
        raise BoardError("not in a git repository")
    return os.path.join(os.path.realpath(os.path.join(root, out.stdout.strip())), "kanban-notify.jsonl")


def _bell():
    try:
        with open("/dev/tty", "w") as tty:
            tty.write("\a")
    except OSError:
        pass


def _desktop(title, text):
    if sys.platform == "darwin" and shutil.which("osascript"):
        argv = ["osascript", "-e", "on run argv", "-e", "display notification (item 2 of argv) with title (item 1 of argv)",
                "-e", "end run", title, text]
    elif shutil.which("notify-send"):
        argv = ["notify-send", title, text]
    else:
        return
    subprocess.run(argv, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)


def notify(root, event, title, detail="", timeout=10, slug=""):
    """Log one event, then bell / desktop message / the user's command as kanban.json "notify" says. Delivery failures warn, never raise."""
    if event not in NOTIFY_EVENTS:
        raise BoardError("usage: board.py notify <%s> \"<title>\" [--detail \"<text>\"] [--slug <slug>]" % "|".join(NOTIFY_EVENTS))
    clean = lambda t, n: "".join(c if c.isprintable() else " " for c in str(t or ""))[:n].strip()
    title, detail = clean(title, 200), clean(detail, 500)
    slug = clean(slug, 80) or re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-") or "card"
    path = notify_log(root)
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"ts": round(time.time(), 3), "event": event, "slug": slug, "title": title, "detail": detail}) + "\n")
        with open(path, encoding="utf-8") as f:
            kept = f.read().splitlines()
        if len(kept) > 2 * NOTIFY_CAP:
            write_atomic(path, "\n".join(kept[-NOTIFY_CAP:]) + "\n")
    except OSError as e:
        warn("notify log not written: %s" % e)
    cfg = load_config(root).get("notify") or {}
    try:
        if cfg.get("bell") is True:
            _bell()
        if cfg.get("desktop") is True:
            _desktop("Kanban: " + event, (title + (": " + detail if detail else ""))[:240])
        command = cfg.get("command")
        if isinstance(command, str) and command.strip():
            env = dict(os.environ, KANBAN_EVENT=event, KANBAN_TITLE=title, KANBAN_DETAIL=detail)
            subprocess.run(command, shell=True, env=env, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as e:
        warn("notify delivery failed: %s" % e)


def digest(root, since):
    """The logged events after `since` (epoch seconds), newest last, and the clock to store as the next `since`."""
    try:
        since = float(since)
    except (TypeError, ValueError):
        since = 0.0
    events = []
    try:
        with open(notify_log(root), encoding="utf-8") as f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if isinstance(e, dict) and isinstance(e.get("ts"), (int, float)) and e["ts"] > since:
                    events.append({k: e.get(k, "") for k in ("ts", "event", "slug", "title", "detail")})
    except OSError:
        pass
    return {"events": events[-50:], "now": round(time.time(), 3)}


DEPENDENCY_FILES = re.compile(r"(package(-lock)?\.json|pnpm-lock\.yaml|yarn\.lock|requirements[^/]*\.txt|pyproject\.toml|poetry\.lock|"
                              r"Pipfile(\.lock)?|go\.(mod|sum)|Cargo\.(toml|lock)|Gemfile(\.lock)?|composer\.(json|lock))")


def approval(root, slug, gate, why=""):
    """Exit 0 when the in-flight card may pass the gate; else moves it to Blocked with "Waits on you: approve <gate>" and returns 1."""
    if not re.fullmatch(r"[A-Za-z0-9][\w-]*", slug) or gate not in GATES:
        raise BoardError("usage: board.py approval <slug> <%s> [--why \"<reason>\"]" % "|".join(GATES))
    warning = ""
    if gate == "ship":
        error, warning = steps_ship_check(root, slug)
        if error:
            raise BoardError(error)
        card = _steps_card(root, slug)
        try:
            pad = _steps_pad(root, slug)[1]
        except BoardError:
            pad = None  # no scratchpad: ship itself refuses that
        unmet = done_missing(root, card, pad, read_state(root, slug)) if card and pad is not None else []
        if unmet:
            raise BoardError(done_message(unmet))
    code, said = _approval(root, slug, gate, why)
    return code, "\n".join(x for x in (warning, said) if x)


def remove_card_any(board, slug):
    """(backlog.md text without the card, the Card, the card's raw block lines): the in-flight card <slug>, taken out of whichever of Doing, Ready for review or QA holds it. BoardError when none does."""
    taken = set()
    for card, sec in board.inflight_all():
        if card_slug(card, taken) != slug:
            continue
        lines = board.text.split("\n")
        h = next(i for i, l in enumerate(lines) if l.rstrip() == "## " + sec)
        stop = next((i for i in range(h + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        start = next(i for i in range(h + 1, stop) if lines[i].startswith(("- **%s**" % card.title, "- ~~**%s**" % card.title)))
        block = lines[start:card_block(lines, start)]
        del lines[start:start + len(block)]
        if lines[start - 1] == "" and start < len(lines) and lines[start] == "":
            del lines[start]  # the section lost its only card: one blank line, not two
        return "\n".join(lines), card, block
    raise BoardError("%s is not the card in flight (Doing, Ready for review or QA)" % slug)


@board_locked
def _approval(root, slug, gate, why):
    if gate not in (load_config(root).get("gates") or []):
        return 0, ""
    board = Board(root)
    text, doing, block = remove_card_any(board, slug)
    if re.search(r"^  Approved \(you, [^)]*\): %s\s*$" % gate, doing.text, re.M):
        return 0, ""
    if gate in ("dependency", "migration"):
        branch, default = doing.field("Branch"), default_branch(root)
        base = git(root, "merge-base", "refs/heads/" + default, "refs/heads/" + branch, timeout=5) if default and re.fullmatch(r"[\w./-]+", branch) and not branch.startswith("-") else None
        if not base or base.returncode:
            raise BoardError("cannot compare the card's branch with the default branch")
        names = git(root, "diff", "--name-only", base.stdout.strip(), "refs/heads/" + branch, timeout=30).stdout.split("\n")
        parts = lambda n: n.split("/")
        hit = [n for n in names if n and (DEPENDENCY_FILES.fullmatch(parts(n)[-1]) if gate == "dependency"
                                         else n.endswith(".sql") or {"migrations", "migrate"} & set(parts(n)))]
        if not hit:
            return 0, ""
    why = " ".join((why or "").replace('"', "").split())[:200].strip()
    waits = "approve %s%s" % (gate, " \u2014 " + why if why else "")
    lines = text.split("\n")
    block[0] = re.sub(r"\s+Waits on (?:user|you): [^\n]*\.\s*$", "", block[0]) + " Waits on you: %s." % waits
    h = next(i for i, l in enumerate(lines) if l.rstrip() == "## Blocked")
    stop = next((i for i in range(h + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    filled = [i for i in range(h + 1, stop) if lines[i].strip()]
    at = filled[-1] + 1 if filled else h + 1
    lines[at:at] = block if filled else [""] + block
    save_board(root, "\n".join(lines), "backlog.md: %s blocked, waits on you: approve %s" % (doing.title, gate))
    notify(root, "gate", doing.title, waits)
    return 1, "Blocked: %s. Waits on you: %s. Pick the next card." % (doing.title, waits)
