"""kanban.state: what the board itself must be able to trust about a card (phase, tasks, checked Accept items, the last test run), as JSON beside its scratchpad.

Only board.py writes it, so no agent can lose a field while rewriting its notes; the Markdown scratchpad keeps the notes. A card without the
file (in flight before it existed) works from the scratchpad as before."""

import json
import os
import re

from .base import BoardError, _read_json, committable, git_retry, write_atomic
from .model import board_locked
from .steps import _steps_lock

PADS = "docs/superpowers/scratchpads/"


def state_rel(slug):
    return PADS + slug + ".json"


def read_state(root, slug):
    """The card's state, {} when it has none or it cannot be read."""
    found = _read_json(os.path.join(root, state_rel(slug)))
    return found if isinstance(found, dict) else {}


def write_state(root, slug, **parts):
    """Sets these parts of the card's state and keeps the rest. The caller holds _steps_lock and commits."""
    if os.path.exists(os.path.join(root, PADS, slug + ".md")):
        write_atomic(os.path.join(root, state_rel(slug)), json.dumps(dict(read_state(root, slug), **parts), indent=1, ensure_ascii=False) + "\n")


def tasks(root, slug):
    return [t for t in read_state(root, slug).get("tasks") or [] if isinstance(t, dict) and t.get("name")]


@board_locked
def task(root, slug, args):
    """`board.py task <slug>` lists, `task <slug> "<name>"` adds one, `task <slug> <n> done [<commit>]` ticks it off. One commit per change."""
    if not os.path.exists(os.path.join(root, PADS, slug + ".md")):
        raise BoardError("no scratchpad %s%s.md" % (PADS, slug))
    with _steps_lock(root, slug):
        have = tasks(root, slug)
        if args:
            if re.fullmatch(r"\d+", args[0]):
                if not 1 <= int(args[0]) <= len(have) or args[1:2] != ["done"] or len(args) > 3:
                    raise BoardError('usage: board.py task %s <n of %d> done [<commit>]' % (slug, len(have)))
                have[int(args[0]) - 1].update(done=True, commit=args[2] if len(args) == 3 else "")
            elif len(args) == 1 and args[0].strip():
                have.append({"name": " ".join(args[0].split()), "done": False, "commit": ""})
            else:
                raise BoardError('usage: board.py task %s "<name>" | <n> done [<commit>]' % slug)
            write_state(root, slug, tasks=have)
            for rel in committable(root, [state_rel(slug)]):
                git_retry(root, "add", "--", rel)
                done = git_retry(root, "commit", "-q", "-m", "tasks: %s" % slug, "--", rel)
                if done.returncode:
                    print("WARNING: written, not committed: %s" % (done.stderr or done.stdout).strip())
    for n, t in enumerate(have, 1):
        print("%s %d %s%s" % ("[x]" if t.get("done") else "[ ]", n, t["name"], " (%s)" % t["commit"] if t.get("commit") else ""))
