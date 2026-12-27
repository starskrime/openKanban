"""The Kanban board's state, kept in the main checkout's backlog.md (its `Board:` line is the only switch).

  board.py status              the board in columns (changes nothing)
  board.py pause               pause when the card in flight is done
  board.py pause now           pause at once
  board.py resume [--repaired] run again, after `verify`
  board.py resume --cards N [--goal "<text>"]  run N cards (those in flight count), then pause; --goal writes a Run goal: line for the run (none clears it)
  board.py pick                the next card, or a refusal while paused
  board.py gate                exit 1 when board work must stop
  board.py hook                the gate as a PreToolUse hook (JSON on stdin)
  board.py recall              the in-flight card's scratchpad, without its ledger (JSON with the session title)
  board.py title               UserPromptSubmit hook: sets the session title (never fails)
  board.py verify              is the paused card's scratchpad complete and true?
  board.py tokens [session.jsonl]  what the last /kanban session spent, per model
  board.py config              .claude/kanban.json merged over the defaults, as JSON
  board.py tools               the installable tools (graphify, ponytail) and their install commands
  board.py set-model <model>   write "model" into .claude/settings.json, keeping its other keys
  board.py skill-sets          the skill sets this project loads (plugins, built-in, claude.ai), as JSON
  board.py skill-sets set [<id>...] [--keep <tool>]...  switch those off and every other set on, in .claude/settings.local.json (its other keys stay); prints the starting context before and after
  board.py serve [--setup]     the live board (or the setup page) in the browser: 127.0.0.1, token, stdlib only
  board.py serve stop          stop the web board
  board.py web-url [--open]    the running web board's URL, opened in the browser with --open (exit 1, no output, when none runs)
  board.py json                the board as JSON (what the web pane reads)
  board.py move <slug> <doing|review|qa>  move an in-flight card between Doing, Ready for review and QA (one commit)
  board.py move "<title>" top  move a Backlog or Blocked card to the top of Backlog (one commit)
  board.py archive <slug> [--from <commit>]  keep a shipped card's story in docs/superpowers/cards/ (does not commit)
  board.py evidence <slug> --tests "<cmd>" --result "<line>" [--check "<criterion> :: <proof>"]...  write the scratchpad's ## Evidence block from git output
  board.py retro <slug> --line "<what slowed us>" [--candidate "<lesson>"]...  write the scratchpad's ## Retro block (0-2 lesson candidates, one line each, 10-160 chars)
  board.py step <slug> <name> [--note T] [--skip WHY] [--red] [--adopt a,b] [--skip-planning WHY]  log a framework step in the scratchpad's ## Steps (order, proofs, skips)
  board.py brief <slug> [--restart] [--skill <name>]...  the brief for the card's next agent, named on its first line, with the skill files it reads (--restart: stricter context rules after a thrash; --skill: one more skill, as plugin:name or a project skill's name)
  board.py task <slug> ["<name>" | <n> done [<commit>]]  a larger card's tasks: list, add one, tick one off; kept in the card's state file
  board.py release [--tests "<cmd>"] [--release "<cmd>"]  with release_per "run": one release for every card merged since the last one
  board.py reviewed <slug>     the reviewer's saved report into the scratchpad's Open findings, the card on to its fixes (one commit)
  board.py brief <slug> <step> [--role <role>]  the filled header for a subagent brief (framework, step, role, skill file to read first, the card's words)
  board.py lessons [--json]  the open lesson candidates (from archived Retro blocks, most repeated first) and the accepted count
  board.py lessons accept <id> [--text "<edited>"]  you accept a candidate into .claude/kanban-lessons.md (one commit); `lessons reject <id>` records it as rejected
  board.py notify <shipped|blocked|gate> "<title>" [--detail "<text>"] [--slug <slug>]  log the event; bell, desktop message or your command when kanban.json "notify" turns them on (all off by default)
  board.py approval <slug> <gate> [--why "<reason>"]  exit 1 (card Blocked: "Waits on you: approve <gate>") when kanban.json "gates" lists the gate and the user has not approved it; exit 2 on an error (fix the cause, rerun)
  board.py metrics [--json] [--days N]  flow metrics (shipped per week, cycle time, blocked share, fix rounds, reopened, rollbacks) from backlog.md history; each with its sample size; the SLE (p85 cycle time) and each in-flight card's age, with an ALERT past the SLE
  board.py watch [--json]     per in-flight card: Phase, minutes since its last tool call, last commit and scratchpad change, tokens and minutes used, and a verdict ok / idle / looping / over limit / over SLE
  board.py watch --until-stuck  wait in silence until a card is idle, looping or worked on past its limit (or none is in flight, or the board is paused); run it in the background
  board.py run-review          the run's review: Goal and Run goal, shipped this run, not shipped and why, age alerts, a proposed Backlog order (changes nothing)
  board.py run-retro           the run's retro: fix waves, blocked waits and repeated lesson candidates of the cards shipped this run, at most 2 improvements (changes nothing)
  board.py approve <slug> <gate>  you approve the gate a Blocked card waits on: Approved line, card to the top of Backlog (what the web board's Approve does)
  board.py add <words> [--title T] [--after <card>]  a new card at the bottom of Backlog, your words verbatim (what the web board's Add does); --after makes pick wait until that card ships
  board.py add <words> --follow-up <slug> [--kind bug|feature]  a Backlog card asking for a fix or feature on a shipped card, linked to its story
  board.py cleanup <branch> [--check]  after the merge: remove the branch's worktree, local and origin branch; --check only verifies
  board.py init                create backlog.md (Board: RUNNING, six columns) if missing; never overwrites
  board.py gitignore <framework> [--graphify]   add the ignore lines for this setup (idempotent)
  board.py claude-md           add the marked openKanban rule (dev tasks go to the board) to CLAUDE.md (idempotent)
  board.py version             the plugin version
  board.py update-check        one line if a newer release exists (once a day, silent on any error)
  board.py updates             the update commands per framework or tool, as JSON
  board.py selftest [group...]  the self-test: all of it, or the named groups (`selftest list` names them)

The project is the main checkout of the git repository at $CLAUDE_PROJECT_DIR (else the current directory).
"""

import json
import os
import re
import subprocess
import tempfile
import time
from urllib.parse import unquote


HEADINGS = ["Card", "Branch", "Worktree", "Head", "Step", "Done", "In flight", "Next action",
            "Decisions", "Open findings", "Tests", "External state", "Notes", "Ledger"]
COLUMN = 22
# What ships a card: blocked while paused, along with starting subagents. The config's release_commands add to it.
_ARG = r"""(?:"[^"]*"|'[^']*'|\S+)"""
RELEASE = (r"""\bgh\b(?:\s+-\S+(?:\s+\S+)?)*\s+pr\s+merge\b|\b(?:git|hub)(?:\s+-[Cc]\s*""" + _ARG
           + r"""|\s+--(?:git-dir|work-tree|namespace)(?:=\S+|\s+""" + _ARG + r""")|\s+-\S+)*\s+(?:push|merge)(?![\w-])""")
MAX_PARALLEL = 4  # most cards the board may run at once

SKELETON = """# Backlog

Board: RUNNING

## Doing

## Ready for review

## QA

## Backlog

## Blocked

## Shipped
"""
SHIPPED_FILE = "docs/superpowers/shipped.md"  # older Shipped entries, so that backlog.md stays short to read
SHIPPED_KEPT = 8  # the newest entries that stay in backlog.md
INFLIGHT = ("Doing", "Ready for review", "QA")  # columns where a card is being worked, in flow order
OPTIONAL_SECTIONS = ("Ready for review", "QA")  # boards made before these columns lack them: read as empty


def card_block(lines, start):
    """End (exclusive) of the card at lines[start]: its indented lines, and blank lines only when an indented line follows."""
    end = start + 1
    while True:
        nxt = end
        while nxt < len(lines) and not lines[nxt].strip():
            nxt += 1
        if nxt < len(lines) and lines[nxt].startswith(" "):
            end = nxt + 1
        else:
            return end


class BoardError(Exception):
    def __init__(self, message, code=400):
        super().__init__(message)
        self.code = code


def git(root, *args, timeout=None):
    try:
        return subprocess.run(["git", "-C", root] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              encoding="utf-8", errors="replace", timeout=timeout)
    except (subprocess.TimeoutExpired, OSError):
        return subprocess.CompletedProcess(["git"] + list(args), 1, "", "git failed or timed out")


def project_name(root):
    """Repo name from the origin remote's path (never its host or credentials); the folder name when none fits."""
    url = git(root, "remote", "get-url", "origin", timeout=10).stdout.strip()
    url = url.split("#")[0].split("?")[0]
    if "://" in url:
        url = url.partition("://")[2].partition("/")[2]  # drop scheme and authority (user:token@host:port)
    elif ":" in url.split("/")[0]:
        url = url.partition(":")[2]  # scp form git@host:o/r
    for seg in reversed(url.split("/")):
        seg = unquote(seg[:-4] if seg.endswith(".git") else seg)
        if seg in ("", ".", "..") or seg.isdigit():
            continue
        return seg
    return os.path.basename(root)


def git_retry(root, *args, env=None, stdin=None):
    """git, tried again (20 times, 0.25 s apart) while another git process holds index.lock. Bytes stdin stays bytes."""
    raw = isinstance(stdin, bytes)
    for n in range(20):
        try:
            done = subprocess.run(["git", "-C", root] + list(args), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                  universal_newlines=not raw, env=env, input=stdin, timeout=60)
        except (subprocess.TimeoutExpired, OSError):
            return subprocess.CompletedProcess(["git"], 1, "", "git failed or timed out")
        if raw:
            done.stdout, done.stderr = done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace")
        if not done.returncode or "index.lock" not in done.stderr or n == 19:
            return done
        time.sleep(0.25)


def committable(root, paths):
    """The paths a commit can name: those that exist and git does not ignore (a project may ignore scratchpads or *.json)."""
    paths = [p for p in paths if os.path.exists(os.path.join(root, p))]
    return [p for p in paths if git(root, "check-ignore", "-q", "--", p).returncode]


def warn(message):
    print("WARNING: " + message)


def write_atomic(path, text):
    """Writes text to path through a temp file in the same directory, then os.replace."""
    path = os.path.realpath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, temp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.chmod(temp, os.stat(path).st_mode & 0o777 if os.path.exists(path) else 0o644)
        os.replace(temp, path)
    except BaseException:
        if os.path.exists(temp):
            os.remove(temp)
        raise


def asked(card):
    found = re.search(r"\(asked (\d{4}-\d\d-\d\d)\)", card.text)
    return found.group(1) if found else ""


def card_slug(card, taken):
    """The scratchpad's file stem if linked, else the title as a slug; -2, -3... on a clash. Adds it to taken."""
    base = os.path.splitext(os.path.basename(card.scratchpad))[0] or re.sub(r"[^a-z0-9]+", "-", card.title.lower()).strip("-") or "card"
    slug, n = base, 1
    while slug in taken:
        n += 1
        slug = "%s-%d" % (base, n)
    taken.add(slug)
    return slug


LEGACY = re.compile(r"v?(\d+\.\d+\.\d+) \(([^()]*)\):? ?(.*?)(?=\.?\s+v?\d+\.\d+\.\d+ \(|\.?\s*\Z)", re.S)


def top_part(text):
    """The text before the first line starting with "## " (the heading may be on line 1)."""
    return re.split(r"^## ", text, maxsplit=1, flags=re.M)[0]


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            lead = json.load(f)
    except (OSError, ValueError):
        return None
    return lead if isinstance(lead, dict) else None


def read_text(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, ValueError):
        return ""


def common_file(root, name):
    """A file in the git common dir (shared by every worktree, never committed)."""
    if os.path.isfile(os.path.join(root, ".git", "HEAD")):
        return os.path.join(os.path.realpath(root), ".git", name)  # the main checkout, without a git process
    out = git(root, "rev-parse", "--git-common-dir")
    if out.returncode:
        raise BoardError("not in a git repository")
    return os.path.join(os.path.realpath(os.path.join(root, out.stdout.strip())), name)

USAGE = __doc__
