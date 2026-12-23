"""kanban.moves: part of the split of board.py."""

import os
import re
import shutil
import tempfile

from .base import BoardError, INFLIGHT, card_block, card_slug, common_file, git, git_retry, read_text, write_atomic
from .model import Board, board_locked, save_board
from .scratchpad import scratchpad_sections
from .state import state_rel, write_state
from .steps import _steps_lock


COLUMN_ARGS = {"doing": "Doing", "review": "Ready for review", "qa": "QA"}
TRANSITIONS = {("Doing", "Ready for review"), ("Ready for review", "QA"), ("Ready for review", "Doing"), ("QA", "Doing"), ("Doing", "QA")}


def move_inflight(board, slug, target):
    """backlog.md text with the in-flight card <slug> moved to the top of the target column. Raises BoardError."""
    target = COLUMN_ARGS.get(target.lower(), target)
    if target not in INFLIGHT:
        raise BoardError('not a column to move to: %s (use doing, review or qa)' % target)
    taken, found = set(), None
    for sec in INFLIGHT + ("Backlog", "Blocked", "Shipped"):
        for k, c in enumerate(board.cards(sec)):
            if card_slug(c, taken) == slug and not found:
                found = (c, sec, k)
    if not found:
        raise BoardError("no card with the slug %s" % slug)
    card, src, k = found
    flight = board.inflight_all()
    if len(flight) > board.limit and card_slug(flight[0][0], set()) != slug:
        raise BoardError("more than one card in flight: fix the board by hand, then move the first one")
    if src not in INFLIGHT:
        raise BoardError('"%s" is in %s, not in flight: only a card in Doing, Ready for review or QA moves' % (card.title, src))
    if (src, target) not in TRANSITIONS:
        raise BoardError('"%s" cannot go from %s to %s' % (card.title, src, target))
    stop = board.stop_reason(slug)
    if stop and target != "Doing":
        raise BoardError("%s A card only moves back to Doing now." % stop)
    return _move_block(board, src, k, target)


def _move_block(board, src, k, target):
    """backlog.md text with the k-th card of column src moved to the top of column target."""
    lines = board.text.split("\n")

    def header(name):
        return next((i for i, l in enumerate(lines) if l.rstrip() == "## " + name), -1)

    def section_end(i):
        return next((j for j in range(i + 1, len(lines)) if lines[j].startswith("## ")), len(lines))

    h = header(src)
    i, n, start = h + 1, -1, -1
    while i < section_end(h):
        if re.match(r"- (~~)?\*\*.+?\*\*", lines[i]):
            n += 1
            if n == k:
                start = i
                break
            i = card_block(lines[:section_end(h)], i)
        else:
            i += 1
    end = card_block(lines[:section_end(h)], start)
    block = lines[start:end]
    del lines[start:end]
    if start < len(lines) and lines[start] == "" and lines[start - 1] == "":
        del lines[start]
    t = header(target)
    if t < 0:
        prev = next((header(p) for p in reversed(INFLIGHT[:INFLIGHT.index(target)]) if header(p) >= 0), -1)
        if prev < 0:
            raise BoardError('backlog.md has no "## Doing" section')
        at = section_end(prev)
        lines[at:at] = ["## " + target, ""] + block + [""]
    else:
        at = t + 2 if lines[t + 1:t + 2] == [""] else t + 1
        lines[at:at] = block + ([""] if at >= len(lines) or lines[at].startswith("## ") else [])
    return "\n".join(lines)


def _pad_branch(root, slug):
    """' Branch: `<b>`.' from the scratchpad's ## Branch when that branch exists in git, else ""."""
    try:
        with open(os.path.join(root, "docs/superpowers/scratchpads/%s.md" % slug), encoding="utf-8") as f:
            b = scratchpad_sections(f.read()).get("Branch", "").strip().strip("`")
    except OSError:
        return ""
    ok = b and b != "none" and git(root, "rev-parse", "-q", "--verify", "refs/heads/" + b).returncode == 0
    return " Branch: `%s`." % b if ok else ""


@board_locked
def move(root, slug, column):
    """Move an in-flight card to another column and commit, with what its scratchpad says now; the file goes back to its old bytes if that fails."""
    board = Board(root)
    column = next((k for k, v in COLUMN_ARGS.items() if v == column), column)
    new = move_inflight(board, slug, column)
    title = phase = None
    taken = set()
    for sec in INFLIGHT:
        for c in board.cards(sec):
            if card_slug(c, taken) == slug:
                title = c.title
                first = c.text.split("\n")[0].rstrip()
                if not c.field("Branch") and first in new:
                    new = new.replace(first, first + _pad_branch(root, slug), 1)
                was = c.field("Phase").lower()
                reviewed = was in ("fix", "qa", "ship")
                if column.lower() == "qa" and c.fields and not reviewed:  # no fields: a card older than Phase, let it through
                    back = "board.py move %s doing, then " % slug if sec == "Ready for review" and was != "review" else ""
                    raise BoardError('"%s" has not been reviewed (Phase: %s): %sboard.py move %s review, then dispatch the agent `board.py brief %s` names' % (title, was or "none", back, slug, slug))
                phase = {"qa": "qa", "review": "fix" if reviewed else "review", "doing": "fix" if reviewed else "build"}.get(column.lower())
                if phase:
                    new = new.replace(c.text.split("\n")[0], c.with_phase(phase), 1)
                if phase == "review":
                    shutil.rmtree(common_file(root, os.path.join("kanban-review", slug)), ignore_errors=True)  # reports of an earlier review
    column = COLUMN_ARGS.get(column.lower(), column)
    with open(board.path, "rb") as f:
        original = f.read()
    try:
        with _steps_lock(root, slug):
            state = os.path.join(root, state_rel(slug))
            was_state = read_text(state)
            try:
                if phase:
                    write_state(root, slug, phase=phase)
                save_board(root, new, 'board: "%s" to %s' % (title, column), also=[state_rel(slug), "docs/superpowers/scratchpads/%s.md" % slug])
            except BaseException:
                git_retry(root, "reset", "-q", "--", state_rel(slug), "docs/superpowers/scratchpads/%s.md" % slug)
                if was_state:
                    write_atomic(state, was_state)
                elif os.path.exists(state):
                    os.remove(state)
                raise
    except BaseException:
        fd, temp = tempfile.mkstemp(dir=root, prefix=".backlog-")
        with os.fdopen(fd, "wb") as f:
            f.write(original)
        os.chmod(temp, os.stat(board.path).st_mode & 0o777)
        os.replace(temp, board.path)
        raise
    print('Moved "%s" to %s.' % (title, column))
