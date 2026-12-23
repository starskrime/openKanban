"""kanban.review: the read-only reviewer's brief, and its report on the way back."""

import os
import re
import shutil

from .base import BoardError, committable, common_file, git, git_retry, read_text, write_atomic
from .cards import require_clean
from .model import Board, board_locked, card_slugs
from .scratchpad import scratchpad_sections, worktree_of
from .ship import default_branch
from .state import state_rel, write_state
from .steps import _section_add, _steps_lock
from .watch import is_report, reports_dir


def _words(card):
    """The user's own words in full, with the notes they added later."""
    found = re.search(r'user: (".*")\.?\s+Size:', card.text.split("\n")[0])
    return " ".join([found.group(1) if found else card.title] + ['Note: "%s"' % n for n in card.notes])


def _risk(card):
    """Why the card needs two reviewers: its `Risk: <why>.` field, or a `Risk:` line of its own like `Accept:`; never the user's words."""
    found = re.search(r"\bRisk: ?([^.\n]+)", card.fields) or re.search(r"^\s+Risk: ?([^.\n]+)", card.text, re.M)
    risk = found.group(1).strip() if found else ""
    return "" if risk.lower() in ("none", "no", "low") else risk


def review_brief(board, card, slug):
    """The brief for the read-only openkanban:reviewer agent. It has no Bash, so the branch diff is written to a file in the git dir."""
    root, branch = board.root, card.field("Branch") or "feat/" + slug
    done = git(root, "diff", "%s...%s" % (default_branch(root) or "main", branch))
    if done.returncode or not done.stdout.strip():
        raise BoardError("no diff to review for %s: %s" % (branch, (done.stderr or "the branch has no change").strip()))
    path = common_file(root, os.path.join("kanban-review", slug + ".diff"))
    write_atomic(path, done.stdout)
    pad = scratchpad_sections(read_text(os.path.join(root, card.scratchpad)))
    risk = _risk(card)
    twice = " (two of them at once, each with this brief, because of Risk: %s)" % risk if risk else ""
    return ('Agent: openkanban:reviewer%s\nReview the branch of the card "%s" (slug `%s`), which you did not write. Its diff is in `%s` (%d lines: Read it by line range when it is long). '
            "The code is in `%s`.\nThe user's words: %s\n%sAccept: %s\n%sTests the builder ran: %s\nReply with the findings and a verdict, <=15 lines."
            % (twice, card.title, slug, path, done.stdout.count("\n"), worktree_of(root, branch) or root, _words(card),
               "Prompt: %s\n" % card.prompt if card.prompt else "", "; ".join(card.accept) or "none written",
               "".join("%s: %s\n" % kv for kv in (("Spec", card.field("Spec").strip("` ")), ("Plan", card.field("Plan").strip("` ")), ("Product Goal", board.goal), ("Run goal", board.run_goal)) if kv[1]),
               " ".join(pad.get("Tests", "").split())[:600] or "none recorded"))


@board_locked
def reviewed(root, slug):
    """The reviewer's saved report becomes the scratchpad's Open findings and the card goes on to its fixes. One commit, or nothing changes."""
    require_clean(root)
    board = Board(root)
    card = next((c for c, _, sl in card_slugs(board) if sl == slug), None)
    if not card or card.field("Phase").lower() != "review":
        raise BoardError("%s is not an in-flight card in Phase: review" % slug)
    path, first = os.path.join(root, card.scratchpad or "none"), card.text.split("\n")[0]
    old = read_text(path)
    if not old or first not in board.text:
        raise BoardError("%s has no scratchpad to write the report to" % slug)
    folder = reports_dir(root, slug)
    reports = [read_text(os.path.join(folder, n)) for n in sorted(os.listdir(folder))] if os.path.isdir(folder) else []
    reports = [r for r in reports if is_report(r)]
    lines = [l.strip().lstrip("#").strip() for r in reports for l in r.split("\n") if l.strip()]
    if lines and _risk(card) and len(reports) < 2:
        raise BoardError("%s has a Risk: and one report; dispatch a second reviewer with the same brief, or write its report to %s with the Write tool" % (slug, os.path.join(folder, "second.md")))
    if not lines:
        raise BoardError("no report is saved for %s: dispatch the agent `board.py brief %s` names, or write its report, verdict line included, to %s with the Write tool" % (slug, slug, os.path.join(folder, "report.md")))
    text = _section_add(old, "Open findings", ["- " + l.lstrip("-* ") for l in lines])
    for name, body in (("Step", "7 Review: report in"), ("Next action", "Fix the findings that are real, in one round; then QA and ship.")):
        text = re.sub(r"(^## %s[ \t]*\n).*?(?=^## |\Z)" % name, lambda m: m.group(1) + "\n" + body + "\n\n", text, count=1, flags=re.M | re.S)
    was, kept = board.text, read_text(os.path.join(root, state_rel(slug)))
    write_atomic(path, text)
    with _steps_lock(root, slug):
        write_state(root, slug, phase="fix")
    write_atomic(board.path, was.replace(first, card.with_phase("fix"), 1))
    files = ["backlog.md"] + committable(root, [card.scratchpad, state_rel(slug)])
    if files[1:]:
        git_retry(root, "add", "--", *files[1:])
    done = git_retry(root, "commit", "-q", "-m", "review: %s" % slug, "--", *files)
    if done.returncode:
        if files[1:]:
            git_retry(root, "reset", "-q", "--", *files[1:])
        if kept:
            write_atomic(os.path.join(root, state_rel(slug)), kept)
        elif os.path.exists(os.path.join(root, state_rel(slug))):
            os.remove(os.path.join(root, state_rel(slug)))
        write_atomic(path, old)
        write_atomic(board.path, was)
        raise BoardError("nothing recorded, the commit failed: %s" % (done.stderr or done.stdout).strip())
    shutil.rmtree(folder, ignore_errors=True)
    print("Recorded. Next: board.py brief %s names the agent that fixes and ships." % slug)
