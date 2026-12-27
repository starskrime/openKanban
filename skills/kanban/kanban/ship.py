"""kanban.ship: part of the split of board.py."""

import contextlib
import json
import os
import re
import subprocess
import tempfile
from datetime import date

from .base import BoardError, LEGACY, SHIPPED_FILE, SHIPPED_KEPT, card_slug, git, read_text, write_atomic
from .config import load_config
from .flow import shipped_entries
from .hooks import drop_lead
from .model import Board, board_lock, board_locked, card_slugs, older_shipped, open_version, run_version, ship_lock
from .moves import move
from .scratchpad import scratchpad_sections, worktree_of
from .state import read_state, state_rel, write_state
from .steps import STEPS_NONE, _section_add, _steps_branch, _steps_card, _steps_label, _steps_lock, _steps_missing_in, _steps_warning, branch_tip_ok, done_message, done_missing, read_steps, red_unresolved, steps_ship_check, unproven


KEEP = ["Card", "Prompt", "Decisions", "Done", "Open findings", "Tests", "External state", "Notes", "Steps", "Evidence", "Retro", "Release"]


def shipped_runs(text):
    """Split a board's Shipped section: (head, sep, lines, runs, sep2, tail); runs are line-index lists of prose between entries."""
    m = re.search(r"\n## Shipped[ \t]*\n", text)
    head, sep, rest = (text[:m.start()], m.group(), text[m.end():]) if m else (text, "", "")
    if not sep:
        raise BoardError('backlog.md has no "## Shipped" section')
    body, sep2, tail = rest.partition("\n## ")
    lines, runs, run = body.split("\n"), [], []
    for i, l in enumerate(lines + ["- **"]):
        if l.startswith("- **"):
            if run:
                runs.append(run)
            run = []
        else:
            run.append(i)
    return head, sep, lines, runs, sep2, tail


@board_locked
def archive(root, slug, frm=None):
    """Move a shipped card's scratchpad to docs/superpowers/cards/<slug>.md, trimmed. Prints; never commits. All or nothing."""
    if not re.fullmatch(r"[A-Za-z0-9][\w-]*", slug):
        raise BoardError("not a card slug: %s" % slug)
    with _steps_lock(root, slug):
        _archive(root, slug, frm)
    drop_lead(root, slug)  # the card has left flight: its claim goes with it


def _archive(root, slug, frm=None):
    if frm and (frm.startswith("-") or not re.fullmatch(r"[0-9a-fA-F]{4,40}|[\w./-]+", frm)):
        raise BoardError("not a commit: %s" % frm)
    rel, dest = "docs/superpowers/scratchpads/%s.md" % slug, "docs/superpowers/cards/%s.md" % slug
    if os.path.exists(os.path.join(root, dest)):
        raise BoardError("%s already exists" % dest)
    shipped_board = ""
    if frm:
        pad = git(root, "show", "%s^:%s" % (frm, rel), timeout=5)
        back = git(root, "show", "%s^:backlog.md" % frm, timeout=5)
        if pad.returncode or back.returncode:
            raise BoardError("%s^ has no %s" % (frm, rel))
        pad, back = pad.stdout, back.stdout
        shipped_board = git(root, "show", "%s:backlog.md" % frm, timeout=5)
        if shipped_board.returncode:
            raise BoardError("%s has no readable backlog.md" % frm)
        shipped_board = shipped_board.stdout
    else:
        try:
            with open(os.path.join(root, rel), encoding="utf-8") as f:
                pad = f.read()
            with open(os.path.join(root, "backlog.md"), encoding="utf-8") as f:
                back = f.read()
        except OSError:
            raise BoardError("no scratchpad %s" % rel)
    old = Board.__new__(Board)
    old.root, old.text = root, back
    old.parse()
    line = ""
    for name in old.sections:
        for c in old.cards(name):
            if c.scratchpad == rel:
                line = c.text.rstrip()
                if not frm and name in ("Doing", "Ready for review"):
                    raise BoardError('"%s" is in %s: move it first: board.py move %s qa' % (c.title, name, slug))
    parts = scratchpad_sections(pad)
    missing = _steps_missing_in(root, slug, pad)
    if missing == STEPS_NONE:
        if load_config(root).get("steps") is not False:
            print(_steps_warning(root, slug))
    elif missing:
        raise BoardError('cannot archive: missing step "%s" (%s)' % (missing, _steps_label(root, slug)))
    title = re.match(r"# Scratchpad: (.+)", pad)
    title = title.group(1).strip() if title else slug
    new_back, release = None, ""
    bpath = os.path.join(root, "backlog.md")
    cur = ""
    if frm:
        if not os.access(bpath, os.W_OK):
            raise BoardError("backlog.md is not writable")
        with open(bpath, encoding="utf-8") as f:
            cur = f.read()
        # the clause that was newest when the card shipped, unless one names the card
        _, _, slines, sruns, _, _ = shipped_runs(shipped_board)
        best = None
        for idx in sruns:
            for m in LEGACY.finditer("\n".join(slines[i] for i in idx)):
                named = title.lower() in m.group(3).lower() or slug.lower() in m.group(3).lower()
                key = (named, tuple(map(int, m.group(1).split("."))))
                if not best or key > best[0]:
                    best = (key, m.group(1))
        if not best:
            raise BoardError("no version clause in the Shipped prose")
        head, sep, lines, runs, sep2, tail = shipped_runs(cur)
        found = None
        for idx in runs:
            text = "\n".join(lines[i] for i in idx)
            for m in LEGACY.finditer(text):
                if m.group(1) == best[1] and not found:
                    found = (idx, text, m)
        if not found:
            raise BoardError("v%s is not in the Shipped prose any more" % best[1])
        idx, text, m = found
        v, d, c = m.groups()
        d = d if re.fullmatch(r"\d{4}-\d\d-\d\d", d) else ""
        text = text[:m.start()] + text[m.end():].lstrip(" .\n")
        lines[idx[0]:idx[-1] + 1] = text.split("\n")
        entry = "- **%s** \u2014 v%s (%s): %s. Story: `%s`." % (title, v, d, c.strip(), dest)
        body = "\n".join(lines)
        body = "\n" + entry + "\n" + (body if body.startswith("\n") else "\n" + body)
        new_back = head + sep + body + sep2 + tail
        release = "v%s (%s)" % (v, d)
    out = "# Scratchpad: %s\n\n## Card line\n\n%s\n\n" % (title, line or "none")
    for name, text in parts.items():
        if name in KEEP:
            out += "## %s\n\n%s\n\n" % (name, text)
    if release and "Release" not in parts:
        out += "## Release\n\n%s\n\n" % release
    temp = ""
    wrote_dir = not os.path.isdir(os.path.join(root, "docs/superpowers/cards"))
    replaced = False
    try:
        if new_back is not None:
            fd, temp = tempfile.mkstemp(dir=root, prefix=".backlog-")
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(new_back)
            os.chmod(temp, os.stat(bpath).st_mode & 0o777)
            os.replace(temp, bpath)
            replaced = True
        os.makedirs(os.path.join(root, "docs/superpowers/cards"), exist_ok=True)
        with open(os.path.join(root, dest), "w", encoding="utf-8") as f:
            f.write(out.rstrip() + "\n")
    except Exception as e:
        with contextlib.suppress(OSError):
            os.remove(os.path.join(root, dest))
        if wrote_dir:
            with contextlib.suppress(OSError):
                os.rmdir(os.path.join(root, "docs/superpowers/cards"))
        if replaced:
            with contextlib.suppress(OSError):
                with open(bpath, "w", encoding="utf-8") as f:
                    f.write(cur)
        if temp and os.path.exists(temp):
            os.remove(temp)
        raise BoardError("archive failed, nothing changed: %s" % e)
    for rel in (rel, state_rel(slug)):
        path = os.path.join(root, rel)
        if os.path.exists(path):
            if git(root, "ls-files", "--error-unmatch", "--", rel).returncode == 0:
                git(root, "rm", "-q", "-f", "--", rel)
            if os.path.exists(path):
                os.remove(path)
    print("Archived: " + dest)


def _flight_card(board, slug):
    """(card, column) of the in-flight card with this slug, else (None, "")."""
    taken = set()
    for card, sec in board.inflight_all():
        if card_slug(card, taken) == slug:
            return card, sec
    return None, ""


def _ver(text):
    return tuple(int(x) for x in text.split("."))


def ship_version(root, slug):
    """The next version for the card: bump(max(latest v* tag, plugin.json version)); patch for a fix/ branch or Kind: bug, else minor.
    One release per run: the open version, or a new minor one."""
    per_run = load_config(root).get("release_per") == "run"
    if per_run and open_version(root):
        return open_version(root)
    card, _ = _flight_card(Board(root), slug)
    branch = (card.field("Branch") if card else "") or slug
    patch = (card.field("Kind").lower() == "bug") if card else False
    patch = patch or branch.startswith("fix/") or (not card and branch.startswith("fix-"))
    patch = patch and not per_run  # later cards of the run may be features
    tags = [t[1:] for t in git(root, "tag", "--list", "v*", "--sort=-v:refname").stdout.split() if re.fullmatch(r"v\d+\.\d+\.\d+", t)]
    base = tags[0] if tags else "0.0.0"
    try:
        with open(os.path.join(root, ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
            mine = json.load(f).get("version")
        if isinstance(mine, str) and re.fullmatch(r"\d+\.\d+\.\d+", mine) and _ver(mine) > _ver(base):
            base = mine
    except (OSError, ValueError, AttributeError):
        pass
    major, minor, fix = _ver(base)
    return "%d.%d.%d" % ((major, minor, fix + 1) if patch else (major, minor + 1, 0))


def _tail(text, n=300):
    lines = [l for l in text.strip().split("\n") if l.strip()]
    return lines[-1][:n] if lines else "no output"


def _ship_back(root, slug, title, wt, reason):
    """A ship that cannot land: the card goes back to Doing with the reason in its scratchpad, nothing else is touched."""
    pad = os.path.join(wt, "docs/superpowers/scratchpads/%s.md" % slug)
    if os.path.exists(pad):
        with contextlib.suppress(OSError):
            text = read_text(pad)
            with open(pad, "w", encoding="utf-8") as f:
                f.write(_section_add(text, "Findings", ["- ship: " + reason]))
    try:
        move(root, slug, "doing")
    except BoardError as e:
        raise BoardError("ship stopped: %s; the card could not go back to Doing: %s" % (reason, e))
    raise BoardError("ship stopped, \"%s\" is back in Doing as a finding: %s" % (title, reason))


def _released_version(root, slug):
    """The version this card already shipped as, or is merged for (its changelog commit is on HEAD; the tag exists, or the version is open), else ""."""
    out = git(root, "log", "--format=%s", "--fixed-strings", "--grep=(%s)" % slug).stdout.split("\n")
    for line in out:
        m = re.fullmatch(r"(changelog|unreleased) v(\d+\.\d+\.\d+) \(%s\)" % re.escape(slug), line.strip())
        if m and (m.group(1) == "unreleased" or git(root, "rev-parse", "-q", "--verify", "refs/tags/v" + m.group(2)).returncode == 0):
            return m.group(2)
    return ""


def _ship_archive(root, slug, version, released=True):
    """Archive after a release, move the card from QA to a Shipped entry, commit those paths and push main to origin."""
    try:
        archive(root, slug)
    except BoardError as e:
        raise BoardError("%s v%s; archive failed: %s; run board.py %s %s" % (("released", version, e, "archive", slug) if released else ("merged for", version, e, "ship", slug)))
    _shipped_entry(root, slug, version)
    for rel in ("backlog.md", SHIPPED_FILE, "docs/superpowers/cards/%s.md" % slug, "docs/superpowers/scratchpads/%s.md" % slug, state_rel(slug)):
        git(root, "add", "-A", "--", rel)
    if git(root, "diff", "--cached", "--name-only").stdout.strip():
        git(root, "commit", "-q", "-m", "ship: archive %s" % slug)
    if not released:
        print("Merged %s for v%s; `board.py release` puts it out when the run's cards are done" % (slug, version))
        return
    if git(root, "remote", "get-url", "origin").returncode == 0:
        main = git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
        pushed = git(root, "push", "-q", "origin", main)
        if pushed.returncode:
            print("WARNING: the archive commit was not pushed (%s); run git push origin %s" % (_tail(pushed.stdout + (pushed.stderr or "")), main))
    print("Shipped %s as v%s" % (slug, version))


def _shipped_entry(root, slug, version):
    """Take the card's block out of QA and put its Shipped entry, summed up by the story's ## Release, at the top of ## Shipped."""
    story = "docs/superpowers/cards/%s.md" % slug
    rel = "docs/superpowers/scratchpads/%s.md" % slug
    board = Board(root)
    card = next((c for c in board.cards("QA") if c.scratchpad == rel), None)
    if card is None:
        return  # already moved (a rerun) or never on the board
    summary = next((l.strip().lstrip("-* ").rstrip(".") for l in scratchpad_sections(read_text(os.path.join(root, story))).get("Release", "").split("\n")
                    if l.strip() and l.strip().lower() != "none"), "") or "Shipped"
    text = board.text.replace(card.text.rstrip("\n") + "\n", "", 1)
    head, sep, lines, runs, sep2, tail = shipped_runs(text)
    body = "\n".join(lines)
    entry = "- **%s** \u2014 v%s (%s): %s. Story: `%s`." % (card.title, version, date.today().isoformat(), summary, story)
    kept, moved, n, full = [entry], [], 1, False
    for line in body.lstrip("\n").split("\n"):
        if shipped_entries(line):
            full, n = n >= SHIPPED_KEPT, n + 1
            if full:
                moved.append([])
        elif not line.startswith("  "):  # an entry's indented lines go with it; prose stays
            full = False
        (moved[-1] if full else kept).append(line)
    if moved:  # the history file first: a crash in between leaves an entry twice, not lost
        path = os.path.join(root, SHIPPED_FILE)
        try:
            old = "# Shipped\n\nThe older shipped cards, newest first. `board.py ship` moves them here from backlog.md.\n\n"
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    old = f.read()
            at = old.find("\n- **") + 1 or len(old)  # new rows go above the first entry; every other line stays as it is
            rows = [r for r in ("\n".join(block) + "\n" for block in moved) if r not in old]
            os.makedirs(os.path.dirname(path), exist_ok=True)
            write_atomic(path, old[:at] + "".join(rows) + old[at:])
        except (OSError, ValueError) as e:
            print("WARNING: %s cannot be read or written (%s); the older entries stay in backlog.md" % (SHIPPED_FILE, e))
            kept = [entry] + body.lstrip("\n").split("\n")
    write_atomic(board.path, head + sep + "\n" + "\n".join(kept) + sep2 + tail)


def _evidence_command(root, slug):
    """The test command in the card's `## Evidence` block, or "": with an empty tests setting the agent took it from CLAUDE.md."""
    pad = read_text(os.path.join(root, "docs/superpowers/scratchpads/%s.md" % slug))
    found = re.search(r"^- Tests: `([^`\n]+)` -> ", scratchpad_sections(pad or "").get("Evidence", ""), re.M)
    return found.group(1).strip() if found else ""


def ship(root, slug, tests_cmd=None, release_cmd=None):
    """Land a QA card: rebase on main, retest, merge fast-forward, version, CHANGELOG, release, archive. Holds the ship lock and
    the board lock for the whole window. Writes the Shipped entry and pushes the archive; leaves evidence, retro, cleanup and notify to the lead."""
    if not re.fullmatch(r"[A-Za-z0-9][\w-]*", slug):
        raise BoardError("not a card slug: %s" % slug)
    tests_cmd = tests_cmd or load_config(root).get("tests")
    if not isinstance(tests_cmd, str) or not tests_cmd.strip():
        tests_cmd = _evidence_command(root, slug)
        if tests_cmd:
            print("Retest command from the card's evidence: %s" % tests_cmd)
    if not tests_cmd:
        raise BoardError("no tests command: record it on the card (board.py evidence %s --tests \"<cmd>\" --result \"<last line>\"), pass --tests, or set it "
                         "for the project (tests in .claude/kanban.json, or Configuration on the web board); ship never skips the retest" % slug)
    card, _ = _flight_card(Board(root), slug)
    with ship_lock(root, title=card.title if card else slug):
        with board_lock(root):
            _ship(root, slug, tests_cmd, release_cmd)


def _commit_known_dirt(root, slug, main):
    """Commit main's dirt when it is only the web Configuration save or other in-flight cards' scratchpads; refuse anything else untouched."""
    board = Board(root)
    slugs = {s for _, _, s in card_slugs(board)} | {os.path.basename(c.scratchpad)[:-3] for col in ("Blocked", "Backlog") for c in board.cards(col) if c.scratchpad}
    known = {".claude/kanban.json"} | {"docs/superpowers/scratchpads/%s.md" % s for s in slugs if s != slug} | {state_rel(s) for s in slugs}
    lines = git(root, "status", "--porcelain", "--untracked-files=all").stdout.splitlines()
    # a quoted, renamed, deleted or conflicted entry never matches: only plain adds and edits of known paths are committed
    other = [l[3:] for l in lines if l[3:] not in known or set(l[:2]) & set("DRCU")]
    if other:
        raise BoardError("%s must be checked out and clean to ship (commit or stash what is there): %s" % (main, ", ".join(other)))
    paths = [l[3:] for l in lines]
    if paths:  # a pathspec commit takes only these paths, never anything else staged
        git(root, "add", "--", *paths)
        r = git(root, "commit", "-q", "-m", "board: save %s before shipping %s" % (", ".join(paths), slug), "--", *paths)
        if r.returncode:
            raise BoardError("could not commit %s on %s: %s" % (", ".join(paths), main, r.stdout + r.stderr))


def _ship(root, slug, tests_cmd, release_cmd):
    card, sec = _flight_card(Board(root), slug)
    if not card:
        raise BoardError("no card in flight with the slug %s" % slug)
    if sec != "QA":
        raise BoardError('"%s" is in %s: only a card in QA ships' % (card.title, sec))
    title, branch, main = card.title, card.field("Branch"), default_branch(root)
    wt = worktree_of(root, branch) if branch else ""
    if not wt or not main:
        raise BoardError('"%s" has no worktree for its Branch: field' % title)
    if git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() != main:
        raise BoardError("%s must be checked out and clean to ship (commit or stash what is there)" % main)
    try:
        _commit_known_dirt(root, slug, main)
    except BoardError as e:
        left = git(root, "log", "-1", "--format=%s", "--", "CHANGELOG.md").stdout.strip()
        if load_config(root).get("release_per") == "run" and str(e).endswith(": CHANGELOG.md") and "(%s)" % slug not in left:
            raise BoardError('%s. If an interrupted ship of this card wrote it, commit it as "unreleased v%s (%s)" and ship again' % (e, ship_version(root, slug), slug))
        raise
    done_before = _released_version(root, slug)
    if done_before == run_version(root) != "" and git(root, "merge-base", "--is-ancestor", "refs/heads/" + branch, "HEAD").returncode:
        done_before = ""  # merged for the run's release, then changed again: the new commits still have to be tested and merged
    if done_before:
        return _ship_archive(root, slug, done_before, released=done_before != open_version(root))  # released earlier, archive failed: never release twice
    if git(wt, "status", "--porcelain").stdout.strip():
        raise BoardError("%s has uncommitted changes: commit them, then ship" % wt)
    top = re.search(r"^## \[v?(\d+\.\d+\.\d+)\]", read_text(os.path.join(root, "CHANGELOG.md")), re.M)
    per_run = load_config(root).get("release_per") == "run"
    if top and not (per_run and open_version(root) == top.group(1)) and git(root, "rev-parse", "-q", "--verify", "refs/tags/v" + top.group(1)).returncode:
        raise BoardError("half-done release v%s: finish it with scripts/release.sh %s or remove that CHANGELOG section (cards merged for one release per run: board.py release)" % (top.group(1), top.group(1)))
    version = ship_version(root, slug)
    try:
        with open(os.path.join(root, ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
            current = json.load(f).get("version")
    except (OSError, ValueError, AttributeError):
        current = None
    if isinstance(current, str) and re.fullmatch(r"\d+\.\d+\.\d+", current) and _ver(version) <= _ver(current):
        raise BoardError("v%s is not above plugin.json's %s: nothing was changed" % (version, current))
    pad = read_text(os.path.join(wt, "docs/superpowers/scratchpads/%s.md" % slug))
    if not pad:
        raise BoardError("no scratchpad docs/superpowers/scratchpads/%s.md on the branch" % slug)
    if os.path.exists(os.path.join(root, "docs/superpowers/cards/%s.md" % slug)):
        raise BoardError("docs/superpowers/cards/%s.md already exists" % slug)
    unmet = done_missing(root, card, read_text(os.path.join(root, "docs/superpowers/scratchpads/%s.md" % slug)), read_state(root, slug))  # evidence and Release live on main's pad
    if unmet:
        raise BoardError(done_message(unmet))
    missing = _steps_missing_in(root, slug, pad)
    if missing and missing != STEPS_NONE:
        raise BoardError('cannot archive: missing step "%s" (%s)' % (missing, _steps_label(root, slug)))
    done = git(wt, "rebase", main)
    if done.returncode:
        git(wt, "rebase", "--abort")
        _ship_back(root, slug, title, wt, "rebase onto %s conflicts: %s" % (main, _tail(done.stdout + done.stderr)))
    sha = git(wt, "rev-parse", "HEAD").stdout.strip()
    ran = subprocess.run(tests_cmd, shell=True, cwd=wt, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    if ran.returncode:
        _ship_back(root, slug, title, wt, "tests failed (exit %d) on %s: %s" % (ran.returncode, sha[:9], _tail(ran.stdout)))
    tip = git(wt, "rev-parse", "HEAD").stdout.strip()
    if tip != sha or git(root, "rev-parse", "refs/heads/" + branch).stdout.strip() != sha:
        raise BoardError("%s moved after the retest (%s to %s): nothing merged, run ship again" % (branch, sha[:9], tip[:9]))
    done = git(root, "merge", "--ff-only", sha)
    if done.returncode:
        raise BoardError("the fast-forward merge of %s failed, nothing merged: %s" % (branch, _tail(done.stdout + done.stderr)))
    half = "half-done: %s is merged into %s" % (branch, main)

    def stop(what):
        if per_run:
            raise BoardError('%s; %s. %s was not reset. Fix it, commit CHANGELOG.md as "unreleased v%s (%s)", then run board.py ship %s again' % (what, half, main, version, slug, slug))
        if git(root, "rev-parse", "-q", "--verify", "refs/tags/v" + version).returncode == 0:
            hint = "the tag v%s exists: push %s and v%s by hand" % (version, main, version)
        else:
            hint = "fix it by hand, then run scripts/release.sh %s" % version if release_cmd or os.path.exists(os.path.join(root, "scripts/release.sh")) \
                else "fix it by hand, then tag v%s and push %s and the tag" % (version, main)
        raise BoardError("%s; %s. %s was not reset. %s" % (what, half, main, hint))
    try:
        pad = read_text(os.path.join(root, "docs/superpowers/scratchpads/%s.md" % slug)) or pad
        notes = [l.strip() for l in scratchpad_sections(pad).get("Release", "").split("\n") if l.strip() and l.strip().lower() != "none"]
        bullets = [l if l.startswith("- ") else "- " + l for l in notes] or ["- " + title]
        kind = "Fixed" if version.split(".")[2] != "0" else "Added"
        text = read_text(os.path.join(root, "CHANGELOG.md"))
        entry = "## [%s] - %s\n\n### %s\n%s\n\n" % (version, date.today().isoformat(), kind, "\n".join(bullets))
        at = re.search(r"^## \[", text, re.M)
        mine = re.search(r"^## \[v?%s\]" % re.escape(version), text, re.M)
        if mine:  # another card of this run: its notes go under the open section
            at = mine
            end = re.search(r"\n+(?=## \[)|\s*\Z", text[at.end():])
            text = text[:at.end() + end.start()] + "\n" + "\n".join(bullets) + "\n\n" + text[at.end() + end.end():]
        else:
            text = text[:at.start()] + entry + text[at.start():] if at else (text.rstrip("\n") or "# Changelog") + "\n\n" + entry.rstrip("\n") + "\n"
        write_atomic(os.path.join(root, "CHANGELOG.md"), text)
        done = git(root, "add", "--", "CHANGELOG.md")  # a new CHANGELOG.md is untracked: commit's pathspec alone refuses it
        done = done if done.returncode else git(root, "commit", "-q", "-m", "%s v%s (%s)" % ("unreleased" if per_run else "changelog", version, slug), "--", "CHANGELOG.md")
        if done.returncode:
            stop("the CHANGELOG commit failed (%s)" % _tail(done.stdout + done.stderr))
    except OSError as e:
        stop("the CHANGELOG could not be written (%s)" % e)
    if per_run:
        return _ship_archive(root, slug, version, released=False)
    _release(root, version, release_cmd, stop)
    _ship_archive(root, slug, version)


def _on_origin(root, version):
    """True or False when origin answers whether it has the tag; None when there is no answer."""
    asked = git(root, "ls-remote", "--tags", "origin", "refs/tags/v" + version)
    return None if asked.returncode else bool(asked.stdout.strip())


def _release(root, version, release_cmd, stop, undo_tag=False, tests_cmd=None):
    """Runs the project's release for a version whose CHANGELOG section is on main; `stop(what)` raises with what to do by hand.
    With undo_tag a default release whose push fails takes its tag back when origin does not have it, so it can run again."""
    main = default_branch(root)
    if release_cmd:
        ran = subprocess.run("%s %s" % (release_cmd, version), shell=True, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    elif os.path.exists(os.path.join(root, "scripts/release.sh")):
        ran = subprocess.run(["bash", "scripts/release.sh", version], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    else:  # no release set up: the default release, approved by the run start like any ship's push and tag
        cfg = tests_cmd or load_config(root).get("tests")
        ran = subprocess.run(cfg, shell=True, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True) \
            if isinstance(cfg, str) and cfg.strip() else subprocess.CompletedProcess([], 0, "")
        if not ran.returncode:
            ran = git(root, "tag", "-a", "v" + version, "-m", "v" + version)
        if not ran.returncode and git(root, "remote", "get-url", "origin").returncode == 0:
            ran = git(root, "push", "--atomic", "origin", main, "refs/tags/v" + version)
            if ran.returncode and undo_tag and _on_origin(root, version) is False:
                git(root, "tag", "-d", "v" + version)
        elif not ran.returncode:
            print("No origin remote: tagged v%s, nothing pushed" % version)
    if ran.returncode:
        tagged = git(root, "rev-parse", "-q", "--verify", "refs/tags/v" + version).returncode == 0
        stop("the release failed (exit %d: %s); the tag v%s %s" % (ran.returncode, _tail(ran.stdout + (ran.stderr or "")), version, "exists" if tagged else "does not exist"))


def release_run(root, release_cmd=None, tests_cmd=None):
    """`board.py release`: one release for every card merged since the last one (config `release_per: "run"`)."""
    with ship_lock(root):
        main = default_branch(root)
        if git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() != main:
            raise BoardError("%s must be checked out and clean to release" % main)
        version = open_version(root)
        last, remote = run_version(root), git(root, "remote", "get-url", "origin").returncode == 0
        push = "git push --atomic origin %s v%s" % (main, version or last)
        if not version and last and remote and not _on_origin(root, last):
            raise BoardError("v%s is tagged here, but origin does not have the tag or did not answer: when it answers, finish the release with %s" % (last, push))
        if not version:
            print("Nothing to release: every merged card is out.")
            return
        with board_lock(root):
            _commit_known_dirt(root, "", main)
            if not (release_cmd or os.path.exists(os.path.join(root, "scripts/release.sh")) or tests_cmd or str(load_config(root).get("tests") or "").strip()):
                raise BoardError('no test command, and a release is not made untested: board.py release --tests "<cmd>"')

            def stop(what):
                if git(root, "rev-parse", "-q", "--verify", "refs/tags/v" + version).returncode == 0:
                    raise BoardError("%s. v%s is tagged here and maybe not on origin: check `git ls-remote --tags origin v%s`, then finish by hand with %s" % (what, version, version, push))
                raise BoardError("%s; fix it on %s, then run board.py release again" % (what, main))
            _release(root, version, release_cmd, stop, undo_tag=True, tests_cmd=tests_cmd)
            if open_version(root):  # the project's own release made no tag here (npm publish): mark it, or it would run twice
                if not remote or git(root, "fetch", "-q", "origin", "refs/tags/v%s:refs/tags/v%s" % (version, version)).returncode:
                    git(root, "tag", "-a", "v" + version, "-m", "v" + version)
                    if remote:
                        print("Tagged v%s here; the release did not push the tag. If it should be on origin: %s" % (version, push))
        print("Released v%s" % version)


def default_branch(root):
    """The default branch: origin/HEAD, then main, then master; "" when none."""
    head = git(root, "symbolic-ref", "-q", "refs/remotes/origin/HEAD").stdout.strip()
    base = head[len("refs/remotes/origin/"):] if head.startswith("refs/remotes/origin/") else ""
    return base or next((n for n in ("main", "master") if git(root, "rev-parse", "--verify", "-q", "refs/heads/" + n).returncode == 0), "")


NO_PROOF = re.compile(r"(?:it |this |that )?(?:(?:all |the |unit |\d+ )*tests? )?(?:\d+ )?(?:(?:are|is|has|have|all) )*(?:pass(?:es|ed|ing)?|green|ok(?:ay)?|done|works?|working|worked|checked|verified|yes|fine)?[.!]?", re.I)


def _split_check(check, accept):
    """(item, proof) of `<item> :: <proof>`; an Accept item may hold `::` itself (a pytest name), so its own words are tried first."""
    text = " ".join(check.split())
    for item in sorted(accept, key=len, reverse=True):
        rest = text[len(item):].lstrip()
        if text.lower().startswith(item.lower()) and rest.startswith("::"):
            return item, rest[2:].strip()
    item, _, proof = text.partition("::")
    return item.strip(), proof.strip()


def evidence(root, slug, tests, result, checks):
    """Write the scratchpad's `## Evidence` block (before ## Release, replacing an older one) from git output; prints it."""
    if not re.fullmatch(r"[A-Za-z0-9][\w-]*", slug):
        raise BoardError("not a card slug: %s" % slug)
    card = _steps_card(root, slug)
    checks = [_split_check(c, card.accept if card else []) for c in checks]
    empty = [item for item, proof in checks if NO_PROOF.fullmatch(proof)]
    if empty:
        raise BoardError('say what you saw when you used it, not that it passed: --check "<item> :: <what you did and what happened>" (no proof for: %s)' % "; ".join(empty))
    with _steps_lock(root, slug):
        _evidence(root, slug, tests, result, checks)


def _evidence(root, slug, tests, result, checks):
    path = os.path.join(root, "docs/superpowers/scratchpads/%s.md" % slug)
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        raise BoardError("no scratchpad docs/superpowers/scratchpads/%s.md" % slug)
    parts = scratchpad_sections(text)
    error, warning = steps_ship_check(root, slug)
    if error:
        raise BoardError(error)
    if not warning and "Steps" in parts and load_config(root).get("steps") is not False:
        entries = read_steps(text)
        if red_unresolved(entries, parts.get("Tests", "")):
            raise BoardError("red result without systematic-debugging: log it (with the root cause) and a new green tests step first")
        shown = [re.sub(r"^RED\s+", "", e["note"]).partition(" -> ")[0].strip() for e in entries if e["name"] == "tests" and e["note"]]
        want = str(load_config(root).get("tests", "")).strip() or (shown[-1] if shown else "")
        if want and " ".join(tests.split()) != " ".join(want.split()):
            raise BoardError("evidence tests command differs from the tests step: %s vs %s" % (tests.strip(), want))
    branch = _steps_branch(parts, _steps_card(root, slug))
    if not warning and "Steps" in parts and load_config(root).get("steps") is not False:
        latest = {}
        for e in read_steps(text):
            latest[e["name"]] = e
        for n in ("tests", "verification", "verification-before-completion"):
            if n in latest:
                found = re.findall(r"\bon ([0-9a-f]{7,40})\b", latest[n]["note"])
                if not found or not branch_tip_ok(root, branch, found[-1]):
                    raise BoardError('the latest "%s" step does not name the branch tip: rerun it on the rebased branch (tests role) and log board.py step %s %s'
                                     % (n, slug, n))
    sha = git(root, "rev-parse", "--short", "refs/heads/" + branch, timeout=5)
    default = default_branch(root)
    if not default:
        raise BoardError("no default branch found (origin/HEAD, main, master)")
    base = git(root, "merge-base", "refs/heads/" + default, "refs/heads/" + branch, timeout=5)
    if sha.returncode or base.returncode:
        raise BoardError("cannot find branch %s or its merge-base with %s" % (branch, default))
    base = base.stdout.strip()
    if base == git(root, "rev-parse", "refs/heads/" + branch, timeout=5).stdout.strip():
        raise BoardError("already merged into %s; evidence not rewritten" % default)
    tip = git(root, "rev-parse", "refs/heads/" + default, timeout=5).stdout.strip()
    stat = git(root, "diff", "--shortstat", base, "refs/heads/" + branch, timeout=10).stdout.strip() or "no changes"
    log = [l for l in git(root, "log", "--oneline", "%s..refs/heads/%s" % (base, branch), timeout=10).stdout.split("\n") if l]
    shown = log[:8] + (["+%d more" % (len(log) - 8)] if len(log) > 8 else [])
    found = parts.get("Open findings", "").strip()
    block = "## Evidence\n\n- Tests: `%s` -> %s (on %s)\n- Diff: %s\n- Commits: %s\n- Open findings: %s\n" % (
        tests.strip().replace("`", ""), result.strip(), sha.stdout.strip(), stat, "; ".join(shown) or "none",
        "none" if not found or found.lower().rstrip(".") == "none" else " ".join(found.split()))
    if base != tip:
        block += "- Note: branch not rebased on %s\n" % default
    for item, proof in checks:
        block += "- [%s] %s \u2014 %s\n" % (" " if proof.lower().startswith("not proven") else "x", item, proof)
    card = _steps_card(root, slug)
    accept = card.accept if card else []
    head, sep, ledger = text.partition("\n## Ledger\n")
    head = re.sub(r"^## Evidence[ \t]*\n.*?(?=^## |\Z)", "", head + "\n", flags=re.M | re.S).rstrip("\n") + "\n"
    m = re.search(r"^## Release[ \t]*$", head, re.M)
    head = head[:m.start()] + block + "\n" + head[m.start():] if m else head + "\n" + block
    write_atomic(path, head + (sep + ledger if sep else ""))
    write_state(root, slug, tests={"command": tests.strip(), "result": result.strip(), "commit": sha.stdout.strip()},
                accept=[{"item": item, "proof": proof} for item, proof in checks])
    print(block, end="")
    if warning:
        print(warning)
    left = unproven(accept, read_state(root, slug))
    if left:
        print("WARNING: no --check for: %s (start each --check with the Accept item, word for word)" % "; ".join(left))
