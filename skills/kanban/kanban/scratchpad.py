"""kanban.scratchpad: part of the split of board.py."""

import glob
import os
import re

from .base import HEADINGS, git
from .model import card_slugs


def scratchpad_sections(text):
    """Heading → body. The ledger is a verbatim copy with headings of its own, so it comes last and is not split."""
    head, _, ledger = text.partition("\n## Ledger\n")
    found = {"Ledger": ledger.strip()}
    for part in re.split(r"^## ", head, flags=re.M)[1:]:
        name, _, body = part.partition("\n")
        found[name.strip()] = body.strip()
    return found


def worktree_of(root, branch):
    path = ""
    for line in git(root, "worktree", "list", "--porcelain").stdout.split("\n"):
        if line.startswith("worktree "):
            path = line[len("worktree "):]
        elif line == "branch refs/heads/" + branch:
            return path
    return ""


def gaps(board, slug=None):
    """What a resume would lose or get wrong, for every paused card (only the card with that slug when given). Several cards: each line starts with its slug."""
    if board.state != "paused":
        return []
    held = board.paused_cards
    chosen = [(c, sl) for c, _, sl in card_slugs(board) if (slug is None or sl == slug) and (not held or c.title in held)]
    out = []
    for c, sl in chosen:
        out += [("%s: " % sl if len(chosen) > 1 else "") + g for g in _card_gaps(board, c)]
    return out


def _card_gaps(board, card):
    """What resuming this one card would lose. A paused board with nothing in flight has nothing to lose."""
    if not card.scratchpad:
        return ['"%s" has no "Scratchpad:" link on its card' % card.title]
    path = os.path.join(board.root, card.scratchpad)
    if not os.path.isfile(path):
        return ["%s does not exist" % card.scratchpad]
    with open(path, encoding="utf-8") as f:
        parts = scratchpad_sections(f.read())
    found = ['"## %s" is missing or empty (write "none")' % h for h in HEADINGS if not parts.get(h)]
    if len([l for l in parts.get("Next action", "").split("\n") if l.strip()]) > 1:
        found.append('"## Next action" must be exactly one line')
    if git(board.root, "status", "--porcelain", "--", card.scratchpad).stdout.strip():
        found.append("%s is not committed" % card.scratchpad)
    if git(board.root, "status", "--porcelain", "--", "backlog.md").stdout.strip():
        found.append("backlog.md is not committed")
    if card.scratchpad not in git(board.root, "show", "HEAD:backlog.md").stdout:
        found.append("the card's Scratchpad link is not committed")

    branch = (parts.get("Branch") or "none").split()[0].strip("`")
    if card.field("Branch") and card.field("Branch") != branch:
        found.append("the card's Branch is %s, the scratchpad's is %s" % (card.field("Branch"), branch))
    if branch == "none":
        if git(board.root, "status", "--porcelain", "--", "docs/superpowers").stdout.strip():
            found.append("docs/superpowers has uncommitted drafts")
        return found
    tip = git(board.root, "rev-parse", "--verify", "-q", "refs/heads/" + branch).stdout.strip()
    if not tip:
        return found + ["branch %s does not exist" % branch]
    head = (parts.get("Head") or "none").split()[0].strip("`")
    if len(head) < 7 or not tip.startswith(head):
        found.append("Head is %s, but %s is at %s" % (head, branch, tip[:10]))
    tree = worktree_of(board.root, branch)
    # A worktree that is gone loses nothing: everything in it was committed, and resume makes it again.
    if tree and os.path.isdir(tree) and git(tree, "status", "--porcelain").stdout.strip():
        found.append("the worktree %s has uncommitted work" % tree)
    ledgers = glob.glob(os.path.join(glob.escape(tree), ".superpowers", "sdd", "**", "progress.md"),
                        recursive=True) if tree else []
    for ledger in ledgers:
        with open(ledger, encoding="utf-8") as f:
            if f.read().strip() not in parts["Ledger"]:
                found.append("the ledger %s is not in the scratchpad word for word" % ledger)
    return found
