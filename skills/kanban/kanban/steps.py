"""kanban.steps: part of the split of board.py."""

import contextlib
import os
import re
from datetime import datetime

from .base import BoardError, INFLIGHT, asked, git, read_text, write_atomic
from .config import DONE_ITEMS, READY_ITEMS, load_config, uses_board
from .lessons import lessons_data
from .model import Board, _order_check
from .scratchpad import scratchpad_sections, worktree_of


_BOTH, _SMALL, _PROJECT = ("small", "project"), ("small",), ("project",)


def _s(name, sizes=_BOTH, proof="none", planning=False, alt_small=False, group=None):
    """One step. group: steps that share a group id may be logged in either order (the review/tests pair)."""
    return {"name": name, "sizes": sizes, "alt_small": alt_small, "proof": proof, "planning": planning, "group": group}


# Each framework's required steps in order. proof: none | note (non-empty) | spec | plan | branch | tests | specs-file | bmad | plan-text
STEPS = {
    "superpowers": [
        _s("brainstorming", _PROJECT, "spec", True), _s("builder-check", _PROJECT, "none", True),
        _s("writing-plans", _PROJECT, "plan", True), _s("using-git-worktrees", _BOTH, "branch"),
        _s("test-driven-development", _SMALL, "none", alt_small=True), _s("subagent-driven-development", _PROJECT),
        _s("tests", _BOTH, "tests", group="review"), _s("requesting-code-review", group="review"), _s("receiving-code-review"), _s("tests", _BOTH, "tests"),
        _s("verification-before-completion", _BOTH, "tests"), _s("finishing-a-development-branch")],
    "speckit": [
        _s("using-git-worktrees", _BOTH, "branch"), _s("specify", _PROJECT, "specs-file", True), _s("clarify", _PROJECT, "note", True),
        _s("plan", _PROJECT, "specs-file", True), _s("tasks", _PROJECT, "specs-file", True), _s("analyze", _PROJECT, "note", True),
        _s("implement", _BOTH, "note"), _s("tests", _BOTH, "tests", group="review"), _s("analyze-final", _PROJECT, "note", group="review"),
        _s("final-review", _BOTH, "note"), _s("verification", _BOTH, "tests")],
    "bmad": [
        _s("analyst", _PROJECT, "bmad", True), _s("pm", _PROJECT, "bmad", True), _s("architect", _PROJECT, "bmad", True),
        _s("po", _PROJECT, "bmad", True), _s("using-git-worktrees", _BOTH, "branch"), _s("dev", _BOTH, "note"),
        _s("tests", _BOTH, "tests", group="review"), _s("code-review", _BOTH, "note", group="review"), _s("verification", _BOTH, "tests")],
    "none": [
        _s("plan", _PROJECT, "plan-text", True), _s("using-git-worktrees", _BOTH, "branch"), _s("implement", _BOTH, "note"),
        _s("tests", _BOTH, "tests", group="review"), _s("final-review", _BOTH, "note", group="review"), _s("verification", _BOTH, "tests")],
}
# Board stage (SKILL.md) -> the first step that stage needs; the first candidate the card's size lists counts.
STAGE_FIRST = {
    "superpowers": {4: ("brainstorming",), 5: ("using-git-worktrees",), 6: ("subagent-driven-development", "test-driven-development"),
                    7: ("tests",), 8: ("verification-before-completion",)},
    "speckit": {4: ("specify",), 5: ("using-git-worktrees",), 6: ("implement",), 7: ("tests",), 8: ("verification",)},
    "bmad": {4: ("analyst",), 5: ("using-git-worktrees",), 6: ("dev",), 7: ("tests",), 8: ("verification",)},
    "none": {4: ("plan",), 5: ("using-git-worktrees",), 6: ("implement",), 7: ("tests",), 8: ("verification",)},
}
NO_SKIP = ("tests", "verification", "verification-before-completion", "finishing-a-development-branch")
STEP_EXTRAS = {"superpowers": ["systematic-debugging"]}  # allowed any time, never required
STEPS_NONE = "~nosteps"
STEPS_ENFORCED_AFTER = "2026-11-28"  # a card asked strictly later must keep a Steps record; earlier ones only warn


def steps_framework(config):
    fw = config.get("framework")
    return fw if fw in STEPS else "none"


def steps_size(size):
    return "small" if size == "small" else "project"


def steps_expected(framework, size):
    """The required step names in order for this framework and size ("tests" twice for superpowers); unknown means plain and project."""
    size = steps_size(size)
    return [e["name"] for e in STEPS.get(framework, STEPS["none"]) if size in e["sizes"]]


def steps_groups(framework, size):
    """The group id (or None) of each step steps_expected lists, in the same order."""
    size = steps_size(size)
    return [e["group"] for e in STEPS.get(framework, STEPS["none"]) if size in e["sizes"]]


def read_steps(text):
    """The `## Steps` lines as {n, name, when, note, state} (state done|skipped|adopted), in log order."""
    out = []
    for line in scratchpad_sections(text).get("Steps", "").split("\n"):
        found = re.match(r"- (\d+) (\S+) — (.*?)(?: — (.*))?$", line.strip())
        if found:
            when = found.group(3)
            out.append({"n": int(found.group(1)), "name": found.group(2), "when": when, "note": found.group(4) or "",
                        "state": {"SKIPPED": "skipped", "ADOPTED": "adopted"}.get(when, "done")})
    return out


def _steps_satisfied(expected, entries, groups=None):
    """Per expected step: logged (latest line counts); a repeated name needs a line after the previous step's latest line.
    groups (parallel to expected): steps sharing a group id (a contiguous run) may be logged in either order; the step after
    the run needs a line after the latest member and every member logged."""
    last = {}
    for i, e in enumerate(entries):
        last[e["name"]] = i
    groups = groups or [None] * len(expected)
    out, prev, prev_ok, i = [], -1, True, 0
    while i < len(expected):
        end = i + 1
        while groups[i] is not None and end < len(expected) and groups[end] == groups[i]:
            end += 1
        run = []
        for k in range(i, end):
            pos = last.get(expected[k], -1)
            if groups[i] is not None and pos >= 0:
                # this slot's line is the latest one before the step after the run
                after = last.get(expected[end], len(entries)) if end < len(expected) else len(entries)
                pos = max([p for p, e in enumerate(entries) if e["name"] == expected[k] and p < after] or [-1])
            ok = pos >= 0 and (expected[k] not in expected[:k] or (pos > prev and prev_ok))
            run.append((pos, ok))
        out += [ok for _, ok in run]
        prev, prev_ok = max(p for p, _ in run), all(ok for _, ok in run)
        if end < len(expected) and groups[i] is not None:
            # the step after a group needs a line after the latest member
            pos = last.get(expected[end], -1)
            ok = pos > prev and prev_ok
            out.append(ok)
            prev, prev_ok = pos, ok
            end += 1
        i = end
    return out


def steps_next(expected, groups, entries):
    """The earliest unmet step ("" when all are met)."""
    sat = _steps_satisfied(expected, entries, groups)
    return next((n for n, ok in zip(expected, sat) if not ok), "")


def _steps_pad(root, slug):
    if not re.fullmatch(r"[A-Za-z0-9][\w-]*", slug):
        raise BoardError("not a card slug: %s" % slug)
    path = os.path.join(root, "docs/superpowers/scratchpads/%s.md" % slug)
    try:
        with open(path, encoding="utf-8") as f:
            return path, f.read()
    except OSError:
        raise BoardError("no scratchpad docs/superpowers/scratchpads/%s.md" % slug)


def _steps_card(root, slug):
    """The card whose Scratchpad link is <slug>.md, or None."""
    try:
        board = Board(root)
        for section in INFLIGHT + ("Backlog", "Blocked"):
            for card in board.cards(section):
                if os.path.basename(card.scratchpad) == slug + ".md":
                    return card
    except BoardError:
        pass
    return None


def steps_missing(root, slug, upto=None):
    """The first required step not logged (stopping before `upto`), None when none is, STEPS_NONE when not enforced."""
    return _steps_missing_in(root, slug, _steps_pad(root, slug)[1], upto)


def _steps_missing_in(root, slug, text, upto=None):
    config = load_config(root)
    card = _steps_card(root, slug)
    if config.get("steps") is False:
        return STEPS_NONE
    if "Steps" not in scratchpad_sections(text) and not (card and asked(card) > STEPS_ENFORCED_AFTER):
        return STEPS_NONE
    fw, size = steps_framework(config), card.field("Size") if card else ""
    expected = steps_expected(fw, size)
    for name, ok in zip(expected, _steps_satisfied(expected, read_steps(text), steps_groups(fw, size))):
        if name == upto:
            return None
        if not ok:
            return name
    return None


def _steps_label(root, slug):
    card = _steps_card(root, slug)
    return "%s, %s" % (steps_framework(load_config(root)), steps_size(card.field("Size") if card else ""))


def _steps_warning(root, slug):
    """The one-line back-compat warning for a scratchpad with no Steps record; empty when steps are off."""
    return "" if load_config(root).get("steps") is False else "WARNING: %s has no Steps record" % slug


RED_WORDS = re.compile(r"\b(?:red|fail\w*)\b", re.I)


def _is_red(text):
    return bool(RED_WORDS.search(re.sub(r"\b0+\s+fail\w*", "", text or "", flags=re.I)))


def red_unresolved(steps, tests_text):
    """True when a red result (`RED`, `FAIL`, `failed`, `N failed` N>0) has no systematic-debugging line after it before the next
    tests step; a red `## Tests` text counts as resolved by any systematic-debugging line."""
    names = [s["name"] for s in steps]
    for i, s in enumerate(steps):
        if s["name"] == "tests" and _is_red(s.get("note", "")):
            nxt = next((j for j in range(i + 1, len(steps)) if names[j] == "tests"), len(steps))
            if "systematic-debugging" not in names[i + 1:nxt]:
                return True
    return _is_red(tests_text) and "systematic-debugging" not in names


def steps_gate_message(root, slug, board=None):
    """For `gate`: "Missing step ..." (refuse), "next: <name>" (mid-way), a WARNING (old scratchpad), or "" (all logged)."""
    try:
        path, text = _steps_pad(root, slug)
    except BoardError:
        return ""
    missing = _steps_missing_in(root, slug, text)
    if missing == STEPS_NONE:
        return "" if load_config(root).get("steps") is False else _steps_warning(root, slug)
    if missing is None:
        return ""
    config = load_config(root)
    fw = steps_framework(config)
    card = _steps_card(root, slug)
    expected = steps_expected(fw, card.field("Size") if card else "")
    groups = steps_groups(fw, card.field("Size") if card else "")
    logged = {e["name"] for e in read_steps(text)}
    i = expected.index(missing)
    refuse = [n for k, n in enumerate(expected) if k > i and n in logged and n not in expected[:i + 1] and (groups[i] is None or groups[k] != groups[i])]
    stage = re.match(r"\s*(\d+)", scratchpad_sections(text).get("Step", ""))
    if stage:
        first = next((n for n in STAGE_FIRST[fw].get(int(stage.group(1)), ()) if n in expected), None)
        if first and expected.index(first) > i:
            refuse.append(first)
    if refuse:
        return 'Missing step "%s" (%s). Run it, then board.py step %s %s --note ...' % (missing, _steps_label(root, slug), slug, missing)
    return "next: " + missing


def _checklist(root, key, known):
    """The config's checklist, in the built-in order; a list with unknown names falls back to all of them, [] is off."""
    chosen = load_config(root).get(key)
    return [n for n in known if n in chosen] if isinstance(chosen, list) and all(n in known for n in chosen) else list(known)


def ready_missing(board, card):
    """[(item, reason)] of the Definition of Ready items the card does not meet (config `ready`; [] = off)."""
    out = []
    for item in _checklist(board.root, "ready", READY_ITEMS):
        if item == "size" and card.field("Size") not in ("small", "project"):
            out.append((item, "not sized (write Size: small or project at sizing)"))
        elif item == "accept" and (not card.accept or card.accept_invalid):
            out.append((item, "no Accept line (write it at sizing)" if not card.accept else "the Accept line is invalid (1-3 items, no quotes)"))
    return out


def unproven(accept, state):
    """The Accept items the card's state has no proof for, matched by their words: a proof for an item that was reworded since does not count."""
    have = {" ".join(str(a.get("item", "")).lower().split()) for a in state.get("accept") or [] if isinstance(a, dict)}
    return [a for a in accept if " ".join(a.lower().split()) not in have]


def done_missing(root, card, pad, state=None):
    """[(item, reason)] of the Definition of Done items the scratchpad text `pad` does not show (config `done`; [] = off)."""
    parts = scratchpad_sections(pad or "")
    evidence = parts.get("Evidence", "")
    out = []
    for item in _checklist(root, "done", DONE_ITEMS):
        if item == "tests":
            ran = re.search(r"^- Tests: .*? -> (.*)$", evidence, re.M)
            if not ran:
                out.append((item, "no tests evidence (run board.py evidence <slug> --tests ... --result ...)"))
            elif _is_red(ran.group(1)):
                out.append((item, "the tests evidence is red: %s" % ran.group(1).strip()[:80]))
        elif item == "checks" and card and (state or {}).get("accept") is not None:
            left = unproven(card.accept, state)
            if left:
                out.append((item, "no evidence --check for: %s" % "; ".join(left)))
        elif item == "checks":
            want, got = len(card.accept) if card else 0, len(re.findall(r"^- \[x\] ", evidence, re.M | re.I))
            if got < want:
                out.append((item, "%d of %d Accept items have an evidence --check" % (got, want)))
        elif item == "release":
            note = parts.get("Release", "").strip().lower().rstrip(".")
            if not note or note in ("none", "none yet"):
                out.append((item, "the scratchpad Release section is empty (write the release notes)"))
    return out


def done_message(missing):
    return "cannot ship: not done: " + "; ".join("%s: %s" % m for m in missing)


def steps_ship_check(root, slug):
    """Before a merge: (error, warning). error is the `cannot ship` text for the first missing step except finishing."""
    try:
        path, text = _steps_pad(root, slug)
    except BoardError:
        return "", ""
    missing = _steps_missing_in(root, slug, text, upto="finishing-a-development-branch")
    if missing == STEPS_NONE:
        return "", _steps_warning(root, slug)
    if missing:
        return ('cannot ship: missing step "%s" (%s). Run it, or board.py step %s %s --skip "<why>".'
                % (missing, _steps_label(root, slug), slug, missing)), ""
    return "", ""


LEAD = "lead only: the card lead reads it itself, never a subagent"
INVOKE = {
    "superpowers": {
        "brainstorming": "superpowers:brainstorming", "builder-check": "the openkanban:reviewer skill, reading the spec cold (builder-check-prompt.md)",
        "writing-plans": "superpowers:writing-plans", "using-git-worktrees": "superpowers:using-git-worktrees",
        "test-driven-development": "superpowers:test-driven-development", "subagent-driven-development": "superpowers:executing-plans (inline, through the openkanban:implementer skill)",
        "tests": "superpowers:test-driven-development (only to write tests); superpowers:systematic-debugging when red",
        "requesting-code-review": "the read-only openkanban:reviewer agent (the Lead dispatches it)", "receiving-code-review": LEAD + " (superpowers:receiving-code-review)",
        "verification-before-completion": LEAD + " (superpowers:verification-before-completion)",
        "finishing-a-development-branch": LEAD + " (superpowers:finishing-a-development-branch)",
        "systematic-debugging": "superpowers:systematic-debugging"},
    "speckit": {
        "using-git-worktrees": "superpowers:using-git-worktrees (or git worktree add)", "specify": "/speckit.specify", "clarify": "/speckit.clarify",
        "plan": "/speckit.plan", "tasks": "/speckit.tasks", "analyze": "/speckit.analyze", "implement": "/speckit.implement",
        "tests": "the project's tests; superpowers:test-driven-development only to write tests", "analyze-final": "/speckit.analyze",
        "final-review": "the read-only openkanban:reviewer agent (the Lead dispatches it)", "verification": LEAD + " (run the checks the card promised)"},
    "bmad": {
        "analyst": "the BMAD analyst agent", "pm": "the BMAD pm agent", "architect": "the BMAD architect agent", "po": "the BMAD po agent",
        "using-git-worktrees": "superpowers:using-git-worktrees (or git worktree add)", "dev": "the BMAD dev agent",
        "tests": "the project's tests; superpowers:test-driven-development only to write tests", "code-review": "the read-only openkanban:reviewer agent (the Lead dispatches it)",
        "verification": LEAD + " (run the checks the card promised)"},
    "none": {
        "plan": "write the plan in the scratchpad's ## Plan", "using-git-worktrees": "git worktree add", "implement": "the plan's tasks, tests first",
        "tests": "the project's tests", "final-review": "the read-only openkanban:reviewer agent (the Lead dispatches it)", "verification": LEAD + " (run the checks the card promised)"},
}
ROLE_OF = {"tests": "tests", "requesting-code-review": "final_review", "code-review": "review", "final-review": "final_review",
           "brainstorming": "research", "specify": "research", "clarify": "research", "analyze": "research", "analyze-final": "research",
           "analyst": "research", "pm": "research", "architect": "research", "po": "research", "plan": "research", "builder-check": "research"}
BRIEF_ROLES = ("implement", "tests", "review", "final_review", "research")
ROLE_ALIASES = {"implementer": "implement", "reviewer": "review", "researcher": "research"}  # the role skills' names


def step_brief(root, slug, step_name, role=None):
    """The filled header of a subagent brief (spec 6.1): framework, step, role, skill file to read, the card's words, the step command."""
    config = load_config(root)
    fw = steps_framework(config)
    known = list(dict.fromkeys([e["name"] for e in STEPS[fw]] + STEP_EXTRAS.get(fw, [])))
    if step_name not in known:
        raise BoardError("%s is not a step of %s; allowed: %s" % (step_name, fw, ", ".join(known)))
    card = _steps_card(root, slug)
    if not card:
        raise BoardError("no card with the scratchpad %s.md" % slug)
    role = ROLE_ALIASES.get(role, role) or ROLE_OF.get(step_name, "implement")
    if role not in BRIEF_ROLES:
        raise BoardError("role must be one of: %s (or %s)" % (", ".join(BRIEF_ROLES), ", ".join(ROLE_ALIASES)))
    from .skills import with_files  # lazy: skills imports steps
    invoke = INVOKE[fw].get(step_name, "")
    lines = ["Framework: %s   Step: %s   Role: %s" % ("plain" if fw == "none" else fw, step_name, role),
             "Card slug: %s   Worktree: %s   Branch: %s" % (slug, os.path.join(root, ".claude", "worktrees", slug), card.field("Branch") or "<set when the worktree is made>"),
             "Read first: " + with_files(root, invoke)]
    if invoke.startswith("lead only"):
        lines.append("(%s: the card lead runs it itself, not a role skill.)" % step_name)
    lines += ["Card: %s   Task: <plan task n of m, files with line ranges>" % (card.quote or card.title),
              "Rules: <paste the CLAUDE.md rules that apply to this task here>"]
    accepted = lessons_data(root)["accepted"]
    lines.append("Lessons: " + ("\n".join("- " + a["text"] for a in accepted) if accepted else "none accepted yet"))
    if config.get("graphify"):
        lines.append("Code map: `graphify explain \"<Symbol>\"` / `graphify query \"<question>\"` first, then read the lines it names.")
    lines.append("With 2 or more cards in flight `KANBAN_CARD=<slug>` is set; test ports must come from the OS (port 0), never a fixed port.")
    lines.append('Autonomous: where the skill asks the user, decide, and write "my call: <decision> — why: <reason>".')
    if role == "tests" and step_name == "tests":
        lines.append('When done run: board.py step %s tests --note "%s -> <result> on <sha>"' % (slug, config.get("tests") or "<test command>"))
    lines.append("Reply in <=10 lines: what changed (files), test result, open issues.")
    return "\n".join(lines)


BOARD_ROLE = re.compile(r"(implement|tests?|review|final[ _-]?review|research)\b", re.I)


def steps_reminder(root, call):
    """Advice for the hook (never a deny): a board Agent brief without a framework header (once per card step), or the lead running the test command."""
    asked = call.get("tool_input") or {}
    said = str(asked.get("description") or "").strip()
    command = asked.get("command")
    if command is None and not BOARD_ROLE.match(said):
        return None
    if command is not None and said.lower().startswith("tests-native:"):
        return None
    try:
        config = load_config(root)
        if config.get("steps") is False or call.get("agent_id"):
            return None
        if command is not None and (not str(config.get("tests") or "").strip() or str(command).strip() != str(config.get("tests")).strip()):
            return None
        if not uses_board(root) or not Board(root).doing:
            return None
    except BoardError:
        return None
    if command is None:
        prompt = str(asked.get("prompt") or "")
        if re.search(r"^Framework:", prompt, re.M) and re.search(r"^Read first:", prompt, re.M):
            return None
        mark = _reminded(root, Board(root).doing)
        if mark is None:
            return None
        return "Name the framework skill in this brief: board.py brief <slug> <step> [--role <role>] prints the header (Framework, Step, Role, Read first)."
    tests = str(config.get("tests") or "").strip()
    if tests and str(command).strip() == tests:
        return ('Tests run only through the tests role: dispatch it, or act as it natively (description "tests-native: ...") '
                'and say so in the tests step note.')
    return None


def _reminded(root, card):
    """True the first time for this card at its current step count (remembered in the git dir), None after or with no scratchpad link."""
    slug = os.path.basename(card.scratchpad)[:-3] if card.scratchpad.endswith(".md") else ""
    if not re.fullmatch(r"[A-Za-z0-9][\w-]*", slug):
        return None
    try:
        n = len(read_steps(_steps_pad(root, slug)[1]))
    except BoardError:
        n = 0
    common = git(root, "rev-parse", "--git-common-dir").stdout.strip() or ".git"
    path = os.path.join(root, common, "kanban-reminded-%s" % slug)
    if read_text(path).strip() == str(n):
        return None
    try:
        with open(path, "w") as f:
            f.write(str(n))
    except OSError:
        pass
    return True


def branch_tip_ok(root, branch, sha):
    """sha is the branch tip, or an ancestor of it whose later commits touch only docs/ and backlog.md."""
    tip = git(root, "rev-parse", "--verify", "-q", "refs/heads/" + branch, timeout=5).stdout.strip()
    full = git(root, "rev-parse", "--verify", "-q", sha + "^{commit}", timeout=5).stdout.strip()
    if not tip or not full:
        return False
    if tip == full:
        return True
    if git(root, "merge-base", "--is-ancestor", full, tip, timeout=5).returncode:
        return False
    names = git(root, "diff", "--name-only", full, tip, timeout=10).stdout.split("\n")
    return all(n == "" or n == "backlog.md" or n.startswith("docs/") for n in names)


def _section_add(head, name, lines, before=("Done", "Evidence", "Retro", "Release")):
    """Append lines to `## name` in head (a bare "none" body is replaced); a missing section goes before the first of `before`."""
    found = re.search(r"^## %s[ \t]*$" % re.escape(name), head, re.M)
    if found:
        nxt = re.search(r"^## ", head[found.end():], re.M)
        pos = found.end() + nxt.start() if nxt else len(head)
        body = head[found.end():pos].strip("\n")
        old = [] if body.strip().lower() in ("", "none") else body.split("\n")
        return head[:found.start()] + "## %s\n\n%s\n\n" % (name, "\n".join(old + lines)) + head[pos:]
    block = "## %s\n\n%s\n\n" % (name, "\n".join(lines))
    where = re.search(r"^## (?:%s)[ \t]*$" % "|".join(before), head, re.M)
    if where:
        return head[:where.start()] + block + head[where.start():]
    return head.rstrip("\n") + "\n\n" + block


@contextlib.contextmanager
def _steps_lock(root, slug):
    """One writer at a time per scratchpad (two roles may log at once); the lock file lives in the git dir."""
    if not re.fullmatch(r"[A-Za-z0-9][\w-]*", slug):
        raise BoardError("not a card slug: %s" % slug)
    try:
        import fcntl
    except ImportError:
        yield
        return
    common = git(root, "rev-parse", "--git-common-dir").stdout.strip() or ".git"
    with _order_check("step"):
        fd = os.open(os.path.join(root, common, "kanban-step-%s.lock" % slug), os.O_CREAT | os.O_RDWR, 0o644)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)


def _step_proof(root, entry, name, note, parts, card, config):
    proof = entry["proof"]
    if proof == "none":
        return
    if proof in ("spec", "plan"):
        path = card.field("Spec" if proof == "spec" else "Plan") if card else ""
        if not path:
            if not note:
                raise BoardError('step "%s" needs --note naming the %s file (the card has no %s: link)' % (name, proof, proof.title()))
            return
        if not re.fullmatch(r"[\w./-]+", path) or path.startswith("-") or ".." in path:
            raise BoardError("not a readable %s path: %s" % (proof, path))
        if not git(root, "log", "--all", "--oneline", "-1", "--", path).stdout.strip():
            raise BoardError('step "%s" needs the %s file %s committed first' % (name, proof, path))
    elif proof == "specs-file":
        want = {"specify": "spec.md", "plan": "plan.md", "tasks": "tasks.md"}[name]
        spec = card.field("Spec").strip("`") if card else ""
        folder = re.match(r"(specs/[\w.-]+)/", spec)
        where = (folder.group(1) if folder else "specs/*") + "/" + want
        if not git(root, "log", "--all", "--oneline", "-1", "--", where).stdout.strip():
            raise BoardError('step "%s" needs a committed %s first' % (name, where.replace("specs/*", "specs/NNN-*")))
    elif proof == "plan-text":
        if not parts.get("Plan", "").strip():
            raise BoardError('step "plan" needs a ## Plan in the scratchpad first')
    elif proof == "bmad":
        base = os.path.join(root, "_bmad-output")
        started = 0
        with contextlib.suppress(ValueError, TypeError):
            started = datetime.strptime(asked(card), "%Y-%m-%d").timestamp() if card else 0
        fresh = any(os.path.getmtime(os.path.join(dp, f)) > started for dp, _, fs in os.walk(base) for f in fs)
        if not fresh and not note:
            raise BoardError('step "%s" needs a newer file under _bmad-output/ or --note naming the skill used' % name)
    elif proof == "note":
        if not note:
            raise BoardError('step "%s" needs --note (what ran, what came of it)' % name)
    elif proof == "branch":
        branch = _steps_branch(parts, card)
        if not git(root, "rev-parse", "--verify", "-q", "refs/heads/" + branch).stdout.strip():
            raise BoardError('step "%s": branch %s does not exist' % (name, branch))
        wt = worktree_of(root, branch)
        if not wt or not os.path.isdir(wt):
            raise BoardError('step "%s": branch %s has no worktree' % (name, branch))
    elif proof == "tests":
        cmd = str(config.get("tests", "")).strip()
        if not note or (cmd and cmd not in note):
            raise BoardError('step "%s" needs --note "%s -> <result> on <sha>"' % (name, cmd or "<command> -> <result> on <sha>"))
        found = re.findall(r"\bon ([0-9a-f]{7,40})\b", note)
        if not found:
            raise BoardError('step "%s": the note must end "on <sha>" (the branch tip it ran on)' % name)
        if not branch_tip_ok(root, _steps_branch(parts, card), found[-1]):
            raise BoardError('step "%s": %s is not the branch tip (or an ancestor with only docs/ changes after it)' % (name, found[-1]))


def _steps_branch(parts, card):
    branch = (card.field("Branch") if card else "").strip("` ") or parts.get("Branch", "").strip().split("\n")[0].strip()
    if not branch or branch.startswith("-") or not re.fullmatch(r"[\w./-]+", branch):
        raise BoardError("the scratchpad has no readable ## Branch")
    return branch


def step(root, slug, name="", note="", skip="", adopt="", skip_planning="", red=False):
    """Log one framework step in the scratchpad's `## Steps` (see STEPS); refuses unknown, out-of-order and unproven steps."""
    config = load_config(root)
    fw = steps_framework(config)
    note = re.sub(r"^(?:-\s+)+", "", " ".join(str(note).split()))
    skip, skip_planning = " ".join(str(skip).split()), " ".join(str(skip_planning).split())
    if red and name != "tests":
        raise BoardError("--red belongs to the tests step")
    if red:
        note = ("RED " + note).strip()
    with _steps_lock(root, slug):
        path, text = _steps_pad(root, slug)
        head, sep, ledger = text.partition("\n## Ledger\n")
        parts = scratchpad_sections(text)
        card = _steps_card(root, slug)
        size = steps_size(card.field("Size") if card else "")
        table = [e for e in STEPS[fw] if size in e["sizes"]]
        expected = [e["name"] for e in table]
        allowed = list(dict.fromkeys(expected + STEP_EXTRAS.get(fw, [])))
        entries = read_steps(text)
        new, decisions = [], []
        stamp = datetime.now().isoformat(timespec="seconds")

        def add(step_name, when, text_):
            new.append("- %d %s — %s%s" % (len(entries) + 1, step_name, when, " — " + text_ if text_ else ""))
            entries.append({"name": step_name, "state": {"SKIPPED": "skipped", "ADOPTED": "adopted"}.get(when, "done")})

        def skipped(step_name, why):
            if len(why) < 15:
                raise BoardError("--skip needs a reason of at least 15 characters")
            add(step_name, "SKIPPED", why)
            decisions.append("my call: skipped %s — why: %s" % (step_name, why))

        if skip_planning:
            if not card or card.field("Kind") != "bug" or "Hot fix:" not in parts.get("Notes", "") + card.text:
                raise BoardError("--skip-planning is for a Kind: bug card with Hot fix: in its Notes")
            plan_names = [e["name"] for e in table if e["planning"]]
            if not plan_names:
                raise BoardError("small cards have no planning steps to skip")
            for n in plan_names:
                if not any(x["name"] == n for x in entries):
                    skipped(n, skip_planning)
            if not new:
                raise BoardError("the planning steps are already logged")
        else:
            if name not in allowed:
                raise BoardError("%s is not a step of %s; allowed: %s" % (name, fw, ", ".join(allowed)))
            if skip and name in NO_SKIP:
                raise BoardError("%s cannot be skipped: it is evidence, not process" % name)
            if adopt:
                if "Steps" in parts or entries:
                    raise BoardError("--adopt is only for a card in flight whose scratchpad has no ## Steps (old template)")
                before = expected[:expected.index(name)] if name in expected else []
                adopted = [x.strip() for x in adopt.split(",") if x.strip()]
                for n in adopted:
                    if n in NO_SKIP:
                        raise BoardError("cannot adopt %s: it is evidence, not process; run it and log it" % n)
                    if n not in before:
                        raise BoardError("cannot adopt %s: not an earlier step of %s before %s" % (n, fw, name))
                for n in adopted:
                    add(n, "ADOPTED", "started before framework steps")
                if adopted:
                    decisions.append("my call: adopted %s — why: card started before step logging" % ", ".join(adopted))
            if name in expected:
                groups = [e["group"] for e in table]
                sat = _steps_satisfied(expected, entries, groups)
                idxs = [i for i, n in enumerate(expected) if n == name]
                target = next((i for i in idxs if not sat[i]), None)  # None: a redo (every slot of this name is logged)
                upto = idxs[-1] if target is None else target
                missing = next((expected[i] for i in range(upto) if not sat[i] and (groups[upto] is None or groups[i] != groups[upto])), None)
                if missing and target is not None and any(sat[i] for i in idxs if i < target):
                    missing = None  # a redo of an earlier slot of the same name (a fix wave)
                if missing:
                    raise BoardError('step "%s" needs "%s" first' % (name, missing))
            if skip:
                skipped(name, skip)
            else:
                if name in STEP_EXTRAS.get(fw, []):
                    if not note:
                        raise BoardError('step "%s" needs --note with the root cause' % name)
                else:
                    _step_proof(root, table[expected.index(name)], name, note, parts, card, config)
                add(name, stamp, note)
        head = _section_add(head.rstrip("\n") + "\n", "Steps", new, ("Done", "Evidence", "Retro", "Release"))
        if decisions:
            head = _section_add(head, "Decisions", decisions, ("Steps", "Done"))
        write_atomic(path, head.rstrip("\n") + "\n" + (sep + ledger if sep else ""))
    return "\n".join(new)
