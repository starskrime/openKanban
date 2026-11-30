#!/usr/bin/env python3
"""The Kanban board's state, kept in the main checkout's backlog.md (its `Board:` line is the only switch).

  board.py status              the board in columns (changes nothing)
  board.py pause               pause when the card in flight is done
  board.py pause now           pause at once
  board.py resume [--repaired] run again, after `verify`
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
  board.py serve [--setup]     the live board (or the setup page) in the browser: 127.0.0.1, token, stdlib only
  board.py serve stop          stop the web board
  board.py web-url [--open]    the running web board's URL, opened in the browser with --open (exit 1, no output, when none runs)
  board.py json                the board as JSON (what the web pane reads)
  board.py move <slug> <doing|review|qa>  move an in-flight card between Doing, Ready for review and QA (one commit)
  board.py archive <slug> [--from <commit>]  keep a shipped card's story in docs/superpowers/cards/ (does not commit)
  board.py evidence <slug> --tests "<cmd>" --result "<line>" [--check "<criterion> :: <proof>"]...  write the scratchpad's ## Evidence block from git output
  board.py retro <slug> --line "<what slowed us>" [--candidate "<lesson>"]...  write the scratchpad's ## Retro block (0-2 lesson candidates, one line each, 10-160 chars)
  board.py step <slug> <name> [--note T] [--skip WHY] [--red] [--adopt a,b] [--skip-planning WHY]  log a framework step in the scratchpad's ## Steps (order, proofs, skips)
  board.py brief <slug> <step> [--role <role>]  the filled header for a subagent brief (framework, step, role, skill to invoke first, the card's words)
  board.py lessons [--json]  the open lesson candidates (from archived Retro blocks, most repeated first) and the accepted count
  board.py lessons accept <id> [--text "<edited>"]  you accept a candidate into .claude/kanban-lessons.md (one commit); `lessons reject <id>` records it as rejected
  board.py notify <shipped|blocked|gate> "<title>" [--detail "<text>"] [--slug <slug>]  log the event; bell, desktop message or your command when kanban.json "notify" turns them on (all off by default)
  board.py approval <slug> <gate> [--why "<reason>"]  exit 1 (card Blocked: "Waits on you: approve <gate>") when kanban.json "gates" lists the gate and the user has not approved it; exit 2 on an error (fix the cause, rerun)
  board.py metrics [--json] [--days N]  flow metrics (shipped per week, cycle time, blocked share, fix rounds, reopened, rollbacks) from backlog.md history; each with its sample size
  board.py approve <slug> <gate>  you approve the gate a Blocked card waits on: Approved line, card to the top of Backlog (what the web board's Approve does)
  board.py add <words> [--title T]  a new card at the bottom of Backlog, your words verbatim (what the web board's Add does)
  board.py add <words> --follow-up <slug> [--kind bug|feature]  a Backlog card asking for a fix or feature on a shipped card, linked to its story
  board.py cleanup <branch> [--check]  after the merge: remove the branch's worktree, local and origin branch; --check only verifies
  board.py init                create backlog.md (Board: RUNNING, six columns) if missing; never overwrites
  board.py gitignore <framework> [--graphify]   add the ignore lines for this setup (idempotent)
  board.py version             the plugin version
  board.py update-check        one line if a newer release exists (once a day, silent on any error)
  board.py updates             the update commands per framework or tool, as JSON
  board.py selftest

The project is the main checkout of the git repository at $CLAUDE_PROJECT_DIR (else the current directory).
"""
import contextlib
import functools
import glob
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import textwrap
import threading
import unicodedata
import time
import urllib.error
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlparse
from datetime import date, datetime, timezone

HEADINGS = ["Card", "Branch", "Worktree", "Head", "Step", "Done", "In flight", "Next action",
            "Decisions", "Open findings", "Tests", "External state", "Notes", "Ledger"]
COLUMN = 22
# What ships a card: blocked while paused, along with starting subagents. The config's release_commands add to it.
_ARG = r"""(?:"[^"]*"|'[^']*'|\S+)"""
RELEASE = (r"""\bgh\b(?:\s+-\S+(?:\s+\S+)?)*\s+pr\s+merge\b|\b(?:git|hub)(?:\s+-[Cc]\s*""" + _ARG
           + r"""|\s+--(?:git-dir|work-tree|namespace)(?:=\S+|\s+""" + _ARG + r""")|\s+-\S+)*\s+(?:push|merge)(?![\w-])""")
MAX_PARALLEL = 4  # most cards the board may run at once
FRAMEWORKS = ("superpowers", "speckit", "bmad", "none")
DEFAULTS = {"version": 1, "framework": "none", "steps": False, "graphify": False, "prompt_optimizer": False, "parallel": 1,
            "models": {"orchestrator": {"model": "opus"},
                       "implement": {"model": "sonnet", "mode": "subagent"},
                       "tests": {"model": "haiku", "mode": "subagent"},
                       "review": {"model": "sonnet", "mode": "subagent"},
                       "final_review": {"model": "opus", "mode": "subagent"},
                       "research": {"model": "sonnet", "mode": "subagent"},
                       "optimizer": {"model": "sonnet", "mode": "subagent"}},
            "tests": "", "release": [], "release_commands": [], "gates": [],
            "ready": ["size", "accept"], "done": ["tests", "checks", "release"],
            "notify": {"desktop": False, "bell": False, "command": ""}}
# Approval gates a project may switch on in kanban.json "gates"; each makes the card wait for the user.
GATES = ("spec", "ship", "dependency", "migration")
READY_ITEMS = ("size", "accept")  # Definition of Ready: checked by `gate` before build
DONE_ITEMS = ("tests", "checks", "release")  # Definition of Done: checked before ship
# Tools setup can install (setup.md now, the setup page later). "install" commands run in the terminal, in order.
TOOLS = {
    "graphify": {"label": "graphify (token economy: a code map the agents query)",
                 "install": ["uv tool install --upgrade graphifyy", "GRAPHIFY_BACKEND=none graphify extract . --code-only"],
                 "fallback": "pipx install --force graphifyy instead of uv"},
    "ponytail": {"label": "ponytail (the laziest solution that works)",
                 "install": ["claude plugin marketplace add DietrichGebert/ponytail",
                             "claude plugin install ponytail@ponytail --scope project"],
                 "after": "/reload-plugins"},
}
# What `/kanban update` runs per tool or framework (update.md reads this via `board.py updates`).
# "ask" commands may rewrite files the project owns: warn and ask first.
UPDATES = {
    "superpowers": {"run": ["claude plugin update superpowers@claude-plugins-official -s project -y"], "after": "/reload-plugins"},
    "speckit": {"run": ["uv tool install --force specify-cli"],
                "ask": ["specify init --here --force --non-interactive --integration claude"]},
    "bmad": {"run": [], "note": "v6: npx -y bmad-method@latest install (flags from --help); v7: the npx skills add commands in setup.md; use what setup detected"},
    "graphify": {"run": ["uv tool install --upgrade graphifyy", "graphify update ."]},
    "ponytail": {"run": ["claude plugin update ponytail@ponytail -s project -y"], "after": "/reload-plugins"},
}
RELEASES_URL = "https://api.github.com/repos/starskrime/openKanban/releases/latest"
MARKER = "# openKanban"
OLD_MARKER = "# claude-kanban"  # blocks written before the rename
SKELETON = """# Backlog

Board: RUNNING

## Doing

## Ready for review

## QA

## Backlog

## Blocked

## Shipped
"""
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
                              universal_newlines=True, timeout=timeout)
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


_BOARD_LOCKS = threading.local()
BOARD_LOCK_WAIT = 60.0
SHIP_LOCK_WAIT = 1800.0


LOCK_RANKS = {"ship": 0, "board": 1, "step": 2}


@contextlib.contextmanager
def _order_check(name):
    """Locks are taken ship -> board -> step. Taking a lower rank while a higher one is held would deadlock two
    processes, so it is refused. Same rank again is allowed (board in board, ship then board)."""
    ranks = getattr(_BOARD_LOCKS, "ranks", None)
    if ranks is None:
        ranks = _BOARD_LOCKS.ranks = []
    rank = LOCK_RANKS[name]
    if ranks and max(ranks) > rank:
        raise BoardError("lock order: ship -> board -> step")
    ranks.append(rank)
    try:
        yield
    finally:
        ranks.pop()


def write_shipping(root, title):
    """Marks a ship in progress: "pid<TAB>title" in the git dir. Waiters trust it only while that pid is alive."""
    with open(common_file(root, "kanban-shipping"), "w", encoding="utf-8") as f:
        f.write("%d\t%s" % (os.getpid(), " ".join(title.split())))


def shipping_title(path):
    """The title a live ship is landing (file at path), else ''. A missing, malformed or dead-pid file is stale."""
    try:
        with open(path, encoding="utf-8") as f:
            pid, _, title = f.read().partition("\t")
        os.kill(int(pid), 0)
    except PermissionError:
        pass  # the pid exists, owned by someone else
    except (OSError, ValueError):
        return ""
    return title.strip()


@contextlib.contextmanager
def board_lock(root, timeout=None):
    """One writer of backlog.md at a time, across processes (flock in the git dir, pid written in it); re-entrant
    per thread. Waits 60 s, or up to 1800 s while a ship holds it (printing "waiting: <title> is shipping")."""
    try:
        import fcntl
    except ImportError:
        yield
        return
    path = common_file(root, "kanban-board.lock")
    held = getattr(_BOARD_LOCKS, "held", None)
    if held is None:
        held = _BOARD_LOCKS.held = {}
    if path in held:
        held[path][1] += 1
        try:
            yield
        finally:
            held[path][1] -= 1
        return
    with _order_check("board"):
        yield from _board_lock_take(root, path, held, timeout)


def _board_lock_take(root, path, held, timeout):
    import fcntl
    fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o644)
    start, told = time.time(), False
    ship_path = common_file(root, "kanban-shipping")  # once: not a git call per poll
    try:
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                pass
            ship = shipping_title(ship_path)
            if ship and not told:
                print("waiting: %s is shipping" % ship)
                told = True
            limit = timeout if timeout is not None else (SHIP_LOCK_WAIT if ship else BOARD_LOCK_WAIT)
            if time.time() - start >= limit:
                try:
                    pid = os.pread(fd, 32, 0).decode("ascii", "replace").strip() or "?"
                except OSError:
                    pid = "?"
                raise BoardError("board lock busy (held by pid %s); try again" % pid, 409)
            time.sleep(0.05)
        os.ftruncate(fd, 0)
        os.pwrite(fd, str(os.getpid()).encode("ascii"), 0)
        held[path] = [fd, 1]
        try:
            yield
        finally:
            del held[path]
    finally:
        os.close(fd)


@contextlib.contextmanager
def ship_lock(root, timeout=SHIP_LOCK_WAIT, title=""):
    """One ship at a time, across processes (flock in the git dir). Records "pid<TAB>title" in kanban-shipping
    while held and removes it on exit, even on an error. Re-entrant per thread. Rank 0: taken before the board lock."""
    try:
        import fcntl
    except ImportError:
        yield
        return
    path = common_file(root, "kanban-ship.lock")
    held = getattr(_BOARD_LOCKS, "ships", None)
    if held is None:
        held = _BOARD_LOCKS.ships = {}
    if path in held:
        held[path] += 1
        try:
            yield
        finally:
            held[path] -= 1
        return
    with _order_check("ship"):
        fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o644)
        try:
            start = time.time()
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError:
                    pass
                if time.time() - start >= timeout:
                    who = shipping_title(common_file(root, "kanban-shipping")) or "another card"
                    raise BoardError("ship lock busy: %s is shipping; try again" % who, 409)
                time.sleep(0.05)
            held[path] = 1
            try:
                write_shipping(root, title)
                yield
            finally:
                del held[path]
                try:
                    os.remove(common_file(root, "kanban-shipping"))
                except OSError:
                    pass
        finally:
            os.close(fd)


def board_locked(fn):
    """Runs fn(root, ...) under board_lock(root): its whole read, edit and commit is one step."""
    @functools.wraps(fn)
    def run(root, *args, **kw):
        with board_lock(root):
            return fn(root, *args, **kw)
    return run


def save_board(root, text, message, only_board_line=False):
    """Writes backlog.md atomically, then commits it. With only_board_line, a backlog.md that differs from HEAD
    beyond the Board line commits just the Board line; the other edits stay in the working file, uncommitted.
    During a rebase or merge nothing is committed."""
    path = os.path.join(root, "backlog.md")
    fd, temp = tempfile.mkstemp(dir=root, prefix=".backlog-")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(text)
    os.chmod(temp, os.stat(path).st_mode & 0o777)
    os.replace(temp, path)

    def fail(done):
        err = (done.stderr or done.stdout).strip()
        raise BoardError("the commit failed" + (" (git's index.lock stayed busy)" if "index.lock" in err else "") + ": " + err)

    for name in ("rebase-merge", "rebase-apply", "MERGE_HEAD"):
        where = git(root, "rev-parse", "--git-path", name).stdout.strip()
        if where and os.path.exists(os.path.join(root, where)):
            warn("the board line is not committed during a rebase or merge; it will be in the file")
            return

    board_re = rb"^Board: [^\r\n]*"
    data = text.encode("utf-8")
    new = re.search(board_re, data, re.M)
    signed = git(root, "config", "--type=bool", "commit.gpgsign").stdout.strip() == "true"
    for attempt in range(3):
        h = git(root, "rev-parse", "HEAD").stdout.strip()
        try:
            shown = subprocess.run(["git", "-C", root, "show", h + ":backlog.md"], stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, timeout=60)
        except (subprocess.TimeoutExpired, OSError):
            shown = subprocess.CompletedProcess([], 1, b"", b"")
        head = shown.stdout
        if (not only_board_line or not h or shown.returncode or not new or not re.search(board_re, head, re.M)
                or re.sub(board_re, b"", head, flags=re.M) == re.sub(board_re, b"", data, flags=re.M)):
            done = git_retry(root, "commit", "-q", "-m", message, "--", "backlog.md")
            if done.returncode:
                fail(done)
            return
        committed = re.sub(board_re, lambda _: new.group(0), head, count=1, flags=re.M)
        blob = git_retry(root, "hash-object", "-w", "--path=backlog.md", "--stdin", stdin=committed)
        if blob.returncode:
            fail(blob)
        sha = blob.stdout.strip()
        listed = git(root, "ls-tree", h, "backlog.md").stdout.split()
        mode = listed[0] if listed else "100644"
        old = git(root, "rev-parse", h + ":backlog.md").stdout.strip()
        staged = git(root, "rev-parse", ":backlog.md").stdout.strip()
        tmp = tempfile.mkdtemp()
        try:
            env = dict(os.environ, GIT_INDEX_FILE=os.path.join(tmp, "index"))
            steps = [("read-tree", h), ("update-index", "--cacheinfo", "%s,%s,backlog.md" % (mode, sha)), ("write-tree",)]
            for step in steps:
                done = git_retry(root, *step, env=env)
                if done.returncode:
                    fail(done)
            tree = done.stdout.strip()
            cmd = ["commit-tree", tree, "-p", h, "-m", message] + (["-S"] if signed else [])
            done = git_retry(root, *cmd)
            if done.returncode:
                if signed:
                    warn("the board line was not committed (signing failed: %s); it is in the file" % (done.stderr.strip() or "no reason given"))
                    return
                fail(done)
            done = git_retry(root, "update-ref", "-m", "commit: " + message, "HEAD", done.stdout.strip(), h)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        if not done.returncode:
            break
    else:
        warn("HEAD kept moving; the board line is not committed, it is in the file")
        return
    if staged != old:
        warn("backlog.md has staged changes; the board line was committed, your staged version was left as is")
    elif git_retry(root, "update-index", "--cacheinfo", "%s,%s,backlog.md" % (mode, sha)).returncode:
        warn("the board line was committed, but the index could not follow; run git reset -q -- backlog.md")


def main_checkout():
    """The main checkout, also from inside a worktree: a worktree's own backlog.md is not the board."""
    start = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    out = git(start, "rev-parse", "--git-common-dir")
    if out.returncode:
        raise BoardError("not in a git repository")
    common = os.path.join(start, out.stdout.strip())
    return os.path.dirname(os.path.realpath(common))


class Card:
    def __init__(self, line):
        self.title = re.search(r"\*\*(.+?)\*\*", line).group(1)
        self.text = line
        self.carried = 0

    @property
    def fields(self):
        """The card after the user's quoted words, which may say anything ("Branch:", "HOLD")."""
        found = re.search(r'"\.?\s+(Size:.*)', self.text.split("\n")[0])
        return found.group(1) if found else ""

    def field(self, name):
        found = re.search(r"\b%s: ?(?:`([^`]+)`|([^\s,;(]+))" % name, self.fields)
        return (found.group(1) or found.group(2)).rstrip(".") if found else ""

    @property
    def hold(self):
        return bool(re.search(r"\bHOLD:", self.fields))

    @property
    def scratchpad(self):
        found = re.search(r"\bScratchpad: ?`?([^\s`]+\.md)", self.fields)
        return found.group(1) if found else ""


    @property
    def quote(self):
        found = re.search(r'user: "(.*)"\.?\s+Size:', self.text.split("\n")[0])
        return found.group(1)[:600] if found else ""

    @property
    def prompt(self):
        found = re.search(r"^\s+Prompt: ?(.*)", self.text, re.M)
        return found.group(1).strip()[:600] if found else ""


    @property
    def accept(self):
        """The `  Accept: a; b; c` line as its raw items (never truncated or filtered, never a card field)."""
        found = re.search(r"^\s+Accept: ?(.*)", self.text, re.M)
        return [x for x in (" ".join(i.split()) for i in (found.group(1).split(";") if found else [])) if x]

    @property
    def accept_invalid(self):
        """True when the Accept items break the rules the edit endpoint enforces (more than 3, a quote, over 200 characters)."""
        items = self.accept
        return len(items) > 3 or any('"' in x or len(x) > 200 for x in items)

    @property
    def notes(self):
        return [m.strip()[:1000] for m in re.findall(r"^  Note \(you, [\d-]+\): ?(.*)", self.text, re.M)]


class Board:
    def __init__(self, root):
        self.root = root
        self.path = os.path.join(root, "backlog.md")
        try:
            with open(self.path, encoding="utf-8") as f:
                self.text = f.read()
        except OSError as e:
            raise BoardError("cannot read backlog.md: %s" % e)
        self.parse()

    @property
    def limit(self):
        """How many cards may run at once: the config's parallel, 1 when absent or not 1..MAX_PARALLEL."""
        n = load_config(self.root).get("parallel")
        return n if type(n) is int and 1 <= n <= MAX_PARALLEL else 1

    def parse(self):
        self.sections = {}
        for part in re.split(r"^## ", self.text, flags=re.M)[1:]:
            name, _, body = part.partition("\n")
            self.sections[name.strip()] = body
        intro = top_part(self.text)
        found = re.search(r"^Board: (.*)$", intro, re.M)
        self.line = found.group(1).strip() if found else ""

    @property
    def state(self):
        word = self.line.split(" ")[0].lower()
        if word not in ("running", "pausing", "paused"):
            raise BoardError('backlog.md has no readable "Board:" line (found "%s")' % self.line)
        return word

    @property
    def since(self):
        found = re.search(r"\((\d{4}-\d\d-\d\d)\)", self.line)
        return found.group(1) if found else "?"

    @property
    def paused_cards(self):
        """Titles the Board line names: `after in-flight cards: "A", "B"` (or the old `after "X"`) while pausing, `cards: "B"` while paused. [] = none named."""
        for form in (r'after in-flight cards: (".*")$', r'— cards: (".*")$'):
            found = re.search(form, self.line)
            if found:
                return found.group(1)[1:-1].split('", "')
        found = re.search(r'after "(.*)"$', self.line)
        return [found.group(1)] if found else []

    @property
    def last_card(self):
        return '", "'.join(self.paused_cards)

    def cards(self, section):
        if section not in self.sections:
            if section in OPTIONAL_SECTIONS:
                return []
            raise BoardError('backlog.md has no "## %s" section' % section)
        cards = []
        lines = self.sections[section].split("\n")
        i = 0
        while i < len(lines):
            if re.match(r"- (~~)?\*\*.+?\*\*", lines[i]):
                cards.append(Card(lines[i]))
                end = card_block(lines, i)
                for line in lines[i + 1:end]:
                    if line.startswith(" "):
                        cards[-1].text += "\n" + line
                        cards[-1].carried += bool(re.match(r"\s+- (~~)?\*\*", line))
                i = end
            else:
                i += 1
        return cards

    def inflight_all(self):
        """Every in-flight card with its column name, in flow order."""
        return [(c, sec) for sec in INFLIGHT for c in self.cards(sec)]

    def inflight(self):
        """(first in-flight card, its column name), or (None, "") when none."""
        found = self.inflight_all()
        return found[0] if found else (None, "")

    @property
    def doing(self):
        return self.inflight()[0]

    @property
    def doing_all(self):
        """Every in-flight card, in flow order (doing is the first)."""
        return [c for c, _ in self.inflight_all()]

    def stop_reason(self, slug=None):
        """Why board work must stop now; empty when it may go on. With a slug, a paused board that names other cards (resume <slug>) lets that card go on."""
        if self.state == "paused":
            held = self.paused_cards
            mine = next((c.title for c, _, sl in card_slugs(self) if sl == slug), None) if slug else None
            if held and mine is not None and mine not in held:
                return ""
            return "The board is paused (%s)." % self.since
        if self.state == "pausing" and self.pausing_over():
            return 'The board pauses after "%s", and that card is no longer in flight (Doing, Ready for review or QA).' % self.last_card
        return ""

    def pausing_over(self):
        """True when none of the cards the pausing line names is in flight any more (an empty list is over at once)."""
        return not any(c.title in self.paused_cards for c in self.doing_all)

    def pad_reason(self, slug=None):
        """Why no subagent may start yet: an in-flight card's memory is not on disk. Checks the card with that slug; None checks every card."""
        out = []
        for card, column, name in card_slugs(self):
            if slug is not None and name != slug:
                continue
            if not (card.scratchpad and os.path.isfile(os.path.join(self.root, card.scratchpad))):
                out.append('"%s" is in %s without a scratchpad: make it first ("Scratchpad" in SKILL.md).' % (card.title, column))
        return " ".join(out)

    def set(self, line, message):
        """Writes the Board line in one step, then commits backlog.md alone."""
        new = "Board: " + line
        with board_lock(self.root):
            self.__init__(self.root)  # read under the lock: another writer may have saved since this Board was made
            if re.search(r"^Board: .*$", top_part(self.text), re.M):
                text = re.sub(r"^Board: .*$", lambda _: new, self.text, count=1, flags=re.M)
            else:
                text = self.text.replace("\n## ", "\n%s\n\n## " % new, 1)
            try:
                save_board(self.root, text, "backlog.md: " + message, only_board_line=True)
            except BoardError as e:
                print("WARNING: backlog.md says it, but " + str(e) + ". Commit it yourself.")
            self.__init__(self.root)


# MARK: scratchpad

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


# MARK: commands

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
    out = ["Board: " + state, "", out[0], rule] + out[1:]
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
        form = 'after "%s"' % names[0] if len(names) == 1 else 'after in-flight cards: "%s"' % '", "'.join(names)
        board.set("pausing (%s) \u2014 %s" % (today, form), "board pausing")
        print('Pausing after "%s". No new card starts.' % '", "'.join(names))


def resume(board, repaired, slug=None):
    with board_lock(board.root):
        board.__init__(board.root)
        return _resume(board, repaired, slug)


def _resume(board, repaired, slug=None):
    flight = card_slugs(board)
    if slug is not None and slug not in [sl for _, _, sl in flight]:
        print("no card in flight with the slug %s (in flight: %s)" % (slug, ", ".join(sl for _, _, sl in flight) or "none"))
        return 1
    drop_lead(board.root, slug)
    if board.state == "running":
        print("Already running.")
        return 0
    found = gaps(board, slug)
    if found and not repaired:
        print("Not resumed. Reconcile each gap with git, correct the scratchpad, then `resume --repaired`:")
        print("\n".join("- " + g for g in found))
        return 1
    targets = [c for c, _, sl in flight if slug is None or sl == slug]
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
    board.set("running", "board running")
    print("Running." + "".join(' Resume "%s"%s.' % (c.title, " from " + c.scratchpad if c.scratchpad else "") for c in targets))
    return 0


def _stale_pausing(board):
    return board.state == "pausing" and board.pausing_over()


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


def _pick(board):
    if _stale_pausing(board):
        last = board.last_card
        board.set("paused (%s)" % date.today().isoformat(), "board paused")
        if board.doing:
            print('Paused: "%s" is now in %s (the card "%s" was renamed or replaced). Stop here; /kanban pause now or resume to go on.' % (board.doing.title, board.inflight()[1], last))
        else:
            print('Paused: "%s" is done. Stop here.' % last)
        return 1
    reason = board.stop_reason()
    if reason:
        print(reason + " Stop here.")
        return 1
    picked, skipped = 0, []
    while board.state == "running" and len(board.inflight_all()) < board.limit:
        backlog = board.cards("Backlog")
        k = -1
        for i, c in enumerate(backlog):
            if c.hold:
                continue
            if pad_blocked(board, c):
                if c.title not in skipped:
                    skipped.append(c.title)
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
            save_board(board.root, _move_block(board, "Backlog", k, "Doing"), 'board: "%s" to Doing' % first.title)
        except BaseException:
            fd, temp = tempfile.mkstemp(dir=board.root, prefix=".backlog-")
            with os.fdopen(fd, "wb") as f:
                f.write(original)
            os.chmod(temp, os.stat(board.path).st_mode & 0o777)
            os.replace(temp, board.path)
            raise
        board.__init__(board.root)
        picked += 1
        if first.field("Branch") or phase not in ("", "intake"):
            print('Resume: "%s" (Phase: %s)' % (first.title, phase or "?"))
        else:
            print('Next: "%s"' % first.title)
    for title in skipped:
        print('skipped "%s": its scratchpad says blocked' % title)
    if picked:
        return 0
    flight = board.inflight_all()
    if flight:
        for card, column in flight:
            print('%s: "%s"' % (column, card.title))
        return 0
    print("Nothing to pick: Backlog is empty or on HOLD.")
    return 1


def recall(board):
    """Puts the card back in front of a lead whose context was compacted. The ledger is long: read it where it is."""
    card = board.doing
    path = os.path.join(board.root, card.scratchpad) if card and card.scratchpad else ""
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as f:
        pad = f.read().partition("\n## Ledger\n")[0]
    context = ("The Kanban board is %s. The card in %s is \"%s\"; its scratchpad (%s) is your memory of it, "
               "over your own recollection:\n\n%s" % (board.state, board.inflight()[1], card.title, card.scratchpad, pad.strip()))
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context,
                                             "sessionTitle": session_title(board)}}))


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


def asked(card):
    found = re.search(r"\(asked (\d{4}-\d\d-\d\d)\)", card.text)
    return found.group(1) if found else ""


def hold_reason(card):
    found = re.search(r"\bHOLD: ?(.*?)(?:\.(?:\s|$)|$)", card.fields)
    return (found.group(1).strip() or "Held") if found else ""


def card_slug(card, taken):
    """The scratchpad's file stem if linked, else the title as a slug; -2, -3... on a clash. Adds it to taken."""
    base = os.path.splitext(os.path.basename(card.scratchpad))[0] or re.sub(r"[^a-z0-9]+", "-", card.title.lower()).strip("-") or "card"
    slug, n = base, 1
    while slug in taken:
        n += 1
        slug = "%s-%d" % (base, n)
    taken.add(slug)
    return slug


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


LEGACY = re.compile(r"v?(\d+\.\d+\.\d+) \(([^()]*)\):? ?(.*?)(?=\.?\s+v?\d+\.\d+\.\d+ \(|\.?\s*\Z)", re.S)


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
            if "Steps" in secs and cfg.get("steps") is not False:
                expected = steps_expected(steps_framework(cfg), card.field("Size"))
                nstep = steps_next(expected, steps_groups(steps_framework(cfg), card.field("Size")), read_steps(text))
        return {"title": card.title, "phase": card.field("Phase"), "size": card.field("Size"), "plan_done": done, "plan_total": total,
                "done_checked": ticked, "done_total": listed, "asked": asked(card), "slug": card_slug(card, taken), "quote": card.quote, "prompt": card.prompt, "accept": card.accept, "accept_invalid": card.accept_invalid, "step": step.split("\n")[0].strip(), "next_action": nxt.split("\n")[0].strip(), "next_step": nstep}

    cards = [dict(fields(c), column=sec) for c, sec in board.inflight_all()]
    doing = {k: v for k, v in cards[0].items() if k != "column"} if cards else None
    return {"state": board.state, "doing": doing, "cards": cards, "limit": board.limit, "column": board.inflight()[1],
            "col": next((k for k, v in COLUMN_ARGS.items() if v == board.inflight()[1]), ""),
            "blocked": [brief(c, taken) for c in board.cards("Blocked")],
            "backlog": [brief(c, taken) for c in board.cards("Backlog")],
            "blocked_waits": [(re.search(r"\bWaits (?:on|for) (.+?)(?:\. [A-Z]|\.$|\n)", c.fields or c.text.split('"')[-1]) or [0, ""])[1] for c in board.cards("Blocked")],
            "shipped": shipped_all(board.sections.get("Shipped", "")),
            "shipped_versions": shipped_versions(board.sections.get("Shipped", "").strip().split("\n\n")[0])}


def load_config(root):
    """The project's .claude/kanban.json over DEFAULTS (models merge key by key); unreadable means defaults."""
    config = json.loads(json.dumps(DEFAULTS))
    try:
        with open(os.path.join(root, ".claude", "kanban.json"), encoding="utf-8") as f:
            mine = json.load(f)
    except (OSError, ValueError):
        return config
    if isinstance(mine, dict):
        models = mine.pop("models", None)
        notify = mine.pop("notify", None)
        config.update(mine)
        if isinstance(notify, dict):
            config["notify"].update({k: v for k, v in notify.items() if k in config["notify"]})
        for role, value in (models if isinstance(models, dict) else {}).items():
            role = "implement" if role == "code" else role  # 0.1.0 wrote "code"
            if isinstance(value, str):  # 0.1.0 wrote role -> model name
                value = {"model": value} if role == "orchestrator" else {"model": value, "mode": "subagent"}
            if isinstance(value, dict):
                config["models"].setdefault(role, {}).update(value)
    return config


def set_session_model(root, model):
    """Write "model" into .claude/settings.json, keeping every other key."""
    path = os.path.join(root, ".claude", "settings.json")
    try:
        with open(path, encoding="utf-8") as f:
            settings = json.load(f)
    except FileNotFoundError:
        settings = {}
    except (OSError, ValueError):
        raise BoardError(".claude/settings.json is not readable JSON; left unchanged")
    if not isinstance(settings, dict):
        raise BoardError(".claude/settings.json is not an object; left unchanged")
    settings["model"] = model
    write_atomic(path, json.dumps(settings, indent=2) + "\n")


def release_match(root, command):
    """True when the command ships a card: RELEASE or any release_commands pattern (each tried alone). Never raises."""
    if re.search(RELEASE, command):
        return True
    try:
        patterns = load_config(root).get("release_commands")
        for p in patterns if isinstance(patterns, list) else []:
            try:
                if isinstance(p, str) and not re.search(p, "") and re.search(p, command):
                    return True
            except (re.error, TypeError, RecursionError):
                pass
    except Exception:
        pass
    return False


def init(root):
    """Returns 0 when a board exists or was made, 1 when a backlog.md that is not a board is in the way."""
    path = os.path.join(root, "backlog.md")
    if os.path.exists(path):
        if uses_board(root):
            print("backlog.md exists; left as it is.")
            return 0
        print("backlog.md exists but has no `Board:` line, so it is not a board. Nothing was changed.\n"
              "Move or rename it and run init again, or add this skeleton to it by hand:\n\n" + SKELETON)
        return 1
    with open(path, "w", encoding="utf-8") as f:
        f.write(SKELETON)
    print("Created backlog.md (Board: RUNNING; `board.py pause` is the switch).")
    return 0


def gitignore(root, framework, graphify):
    """Adds the lines this setup needs under the marker, once. Spec Kit's and BMAD's folders are committed."""
    want = [".claude/worktrees/", ".claude/kanban-web.pid", ".claude/kanban-web.url", ".claude/kanban-events.jsonl", ".claude/kanban-lead", ".claude/kanban-lead.d/"] + ([".superpowers/"] if framework == "superpowers" else []) \
        + (["graphify-out/"] if graphify else [])
    path = os.path.join(root, ".gitignore")
    text = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    have = {l.strip() for l in text.split("\n")}
    add = [w for w in want if w not in have]
    if add:
        if text and not text.endswith("\n"):
            text += "\n"
        mark = MARKER if MARKER in have or OLD_MARKER not in have else OLD_MARKER
        if mark not in have:
            text += mark + "\n"
            text += "\n".join(add) + "\n"
        else:  # the block exists (under either marker): put new lines right under it
            text = text.replace(mark + "\n", mark + "\n" + "\n".join(add) + "\n", 1)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    print("gitignore: added %s" % ", ".join(add) if add else "gitignore: nothing to add.")


def version():
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "..", "..", ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
        return json.load(f)["version"]


def semver(text):
    """(major, minor, patch) from 'v1.2.3' or '1.2.3', else None."""
    m = re.match(r"v?(\d+)\.(\d+)\.(\d+)", str(text).strip())
    return tuple(int(x) for x in m.groups()) if m else None


def update_check(url=RELEASES_URL, now=None):
    """One line when a newer release exists, else ''. At most once per 24 h; every error is silence."""
    if os.environ.get("KANBAN_NO_UPDATE_CHECK") == "1":
        return ""
    try:
        folder = os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.join(os.path.expanduser("~"), ".cache", "openKanban")
        stamp = os.path.join(folder, "update-check")
        now = time.time() if now is None else now
        try:
            if now - os.path.getmtime(stamp) < 24 * 3600:
                return ""
        except OSError:
            pass
        os.makedirs(folder, exist_ok=True)
        with open(stamp, "w") as f:  # stamped before the request: an offline machine is not retried every session
            f.write(str(now))
        req = urllib.request.Request(url, headers={"User-Agent": "openKanban", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=3) as r:
            tag = json.load(r)["tag_name"]
        have = version()
        if semver(tag) and semver(tag) > semver(have):
            return "kanban v%s is available (you have v%s): run /kanban update" % (".".join(map(str, semver(tag))), have)
    except Exception:
        pass
    return ""


def top_part(text):
    """The text before the first line starting with "## " (the heading may be on line 1)."""
    return re.split(r"^## ", text, maxsplit=1, flags=re.M)[0]


def uses_board(root):
    """A project is on the board only when the top of its backlog.md has a real Board: state line."""
    try:
        with open(os.path.join(root, "backlog.md"), encoding="utf-8") as f:
            text = f.read()
    except (OSError, ValueError):
        return False
    return bool(re.search(r"^Board: (running|pausing|paused)\b", top_part(text), re.M | re.I))


def card_slugs(board):
    """[(card, column, slug)] for every in-flight card, slugs from card_slug with one shared taken set (as step briefs and move do)."""
    taken = set()
    return [(c, col, card_slug(c, taken)) for c, col in board.inflight_all()]


def _lead_dir(root):
    return os.path.join(root, ".claude", "kanban-lead.d")


def _legacy_path(root):
    return os.path.join(root, ".claude", "kanban-lead")


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            lead = json.load(f)
    except (OSError, ValueError):
        return None
    return lead if isinstance(lead, dict) else None


def _legacy_slug(board, legacy):
    """The slug of the in-flight card the legacy claim's `card` names, or None."""
    return next((slug for c, _, slug in card_slugs(board) if c.title == legacy.get("card")), None)


def read_leads(root):
    """{slug: {card, session}} from .claude/kanban-lead.d/. A legacy .claude/kanban-lead counts as the claim of the in-flight card its `card` names."""
    out = {}
    try:
        names = sorted(os.listdir(_lead_dir(root)))
    except OSError:
        names = []
    for name in names:
        lead = ".tmp" not in name and _read_json(os.path.join(_lead_dir(root), name))
        if lead:
            out[name] = lead
    legacy = _read_json(_legacy_path(root))
    if legacy:
        slug = _legacy_slug(Board(root), legacy)
        if slug:
            out.setdefault(slug, legacy)
    return out


def lead_reason(root, board, call, slug=None):
    """One session owns each in-flight card: .claude/kanban-lead.d/<card_slug> names it. Returns a deny reason when another session holds the card (default: the first in-flight one)."""
    sid = call.get("session_id")
    found = card_slugs(board)
    if slug is not None:
        found = [f for f in found if f[2] == slug]
    if not sid or not found or not uses_board(root):
        return None
    card, column, slug = found[0]
    lead = read_leads(root).get(slug) or {}
    if lead.get("card") == card.title:
        if lead.get("session") == sid:
            return None
        return ('Another session owns the in-flight card "%s" (%s). To take it over, run /kanban resume in this session; '
                'for work outside the board, start the description with `other:`.' % (card.title, column))
    return None


def _drop_legacy_if(root, title=None, slug=None):
    """Deletes the legacy claim file only when it names this card (by title, or by the card_slug of an in-flight card)."""
    legacy = _read_json(_legacy_path(root))
    if not legacy:
        return
    if title is None and slug is not None:
        title = next((c.title for c, _, sl in card_slugs(Board(root)) if sl == slug), None)
    if legacy.get("card") == title:
        try:
            os.remove(_legacy_path(root))
        except OSError:
            pass


def write_lead(root, card, sid):
    """Atomically record that session sid owns the in-flight card titled `card` (and remove a legacy file that names it). Never raises."""
    try:
        slug = next((sl for c, _, sl in card_slugs(Board(root)) if c.title == card), None)
        if not slug:
            return
        path = os.path.join(_lead_dir(root), slug)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp%d" % os.getpid()
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"card": card, "session": sid}, f)
        os.replace(tmp, path)
    except OSError:
        return
    _drop_legacy_if(root, title=card)


def drop_lead(root, slug=None):
    """Drops one card's claim (by card_slug), or (no slug) every claim including a legacy file."""
    if slug is not None:
        _drop_legacy_if(root, slug=slug)
        try:
            os.remove(os.path.join(_lead_dir(root), slug))
        except OSError:
            pass
        return
    try:
        names = os.listdir(_lead_dir(root))
    except OSError:
        names = []
    for name in names:
        try:
            os.remove(os.path.join(_lead_dir(root), name))
        except OSError:
            pass
    try:
        os.remove(_legacy_path(root))
    except OSError:
        pass


LESSONS_DENY = ("Only the user accepts or rejects lessons: the Lessons panel on the web board, or their own terminal. "
                "Do not run `board.py lessons accept|reject`, write the lessons files, or call /api/lessons.")


def lessons_guard(command):
    """True when a Bash command would decide or edit lessons: lessons accept|reject, a write to a lessons file, or /api/lessons."""
    if re.search(r"board\.py\b.*\blessons\s+(accept|reject)\b", command, re.S):
        return True
    if "/api/lessons" in command and re.search(r"\b(curl|wget|http|python3?|node|nc|fetch)\b", command):
        return True
    if re.search(r"kanban-lessons", command):
        if re.search(r">\s*['\"]?[^\s'\"]*kanban-lessons|\btee\b|\bsed\b[^|;&]*\s-\w*i|\b(mv|cp|rm|truncate|install|dd|ed|ex)\b|\b(python3?|node|perl|ruby|php)\b", command):
            return True
    return False


CARD_PREFIX = re.compile(r"\s*card:\s*([\w.-]+?)(?=:|\s|$)", re.I)


def _named(root, call, flight):
    """The in-flight slugs a call names, in order: a `card:<slug>` prefix of description, message or summary (exact match, so a never matches a-2), and, for Bash, a cwd inside .claude/worktrees/<slug>."""
    asked = call.get("tool_input") or {}
    names = {slug for _, _, slug in flight}
    out = []
    for key in ("description", "message", "summary"):
        found = CARD_PREFIX.match(str(asked.get(key) or ""))
        if found and found.group(1) in names and found.group(1) not in out:
            out.append(found.group(1))
    cwd = call.get("cwd")
    if asked.get("command") is not None and cwd:
        try:
            rel = os.path.relpath(os.path.realpath(str(cwd)), os.path.join(os.path.realpath(root), ".claude", "worktrees"))
        except ValueError:
            return out
        first = rel.split(os.sep)[0]
        if first in names and not rel.startswith("..") and first not in out:
            out.append(first)
    return out


def card_identity(root, board, call):
    """Which in-flight card a call belongs to: its slug, None when no card is in flight, "?" when several are and the call names none."""
    flight = card_slugs(board)
    named = _named(root, call, flight)
    if len(named) == 1 or not flight:
        return named[0] if named else None
    return flight[0][2] if len(flight) == 1 else "?"


def _advise(root, call):
    note = steps_reminder(root, call)
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": note}} if note else None


def hook(root, call):
    """Stops board subagents and release commands while paused. Work outside the board says so: `other:` first. Intake's optimizer says `intake:`."""
    asked = call.get("tool_input") or {}
    command = asked.get("command")
    if command is not None and lessons_guard(str(command)):
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": LESSONS_DENY}}
    if command is not None and call.get("cwd") and uses_board(root) and "board.py" not in str(command) \
            and not any(str(asked.get(k) or "").strip().lower().startswith("other:") for k in ("description", "message", "summary")):
        board = Board(root)
        flight = card_slugs(board)
        named = _named(root, call, flight) if len(flight) > 1 else []  # at N=1 Bash is never claim-checked
        owned = lead_reason(root, board, call, named[0]) if len(named) == 1 else None
        if owned:
            return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": owned}}
    if command is not None and not release_match(root, str(command)):
        return _advise(root, call)
    said = [str(asked.get(k) or "") for k in ("description", "message", "summary")]
    if any(s.strip().lower().startswith("other:") for s in said):
        return None
    if command is None and said[0].strip().lower().startswith("intake:"):
        return None  # the prompt optimizer at intake (an Agent call; Bash and release commands never pass here)
    board = Board(root)
    who = card_identity(root, board, call) if uses_board(root) else None
    if command is not None and who == "?":
        who = None  # only dispatches are refused for naming no card
    two = _named(root, call, card_slugs(board)) if who == "?" else []
    if len(two) > 1:
        return {"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": "This call names two cards: %s. Name one: card:<slug> at the start of the description or message." % ", ".join(two)}}
    if who == "?":
        slugs = [sl for _, _, sl in card_slugs(board)]
        return {"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": 'More than one card is in flight (%s): name the card: card:<slug> at the start of the description or message, e.g. "card:%s: implement". '
                                        'Only if this is not board work, start it with `other:`.' % (", ".join(slugs), slugs[0])}}
    owned = lead_reason(root, board, call, who) if command is None else None
    if owned:
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": owned}}
    reason = board.stop_reason(who)
    # While pausing, a shipped card's last push may come after it left Doing.
    if command is not None and board.state != "paused":
        return None
    if reason:
        reason += " Follow \"Pause now\" in the kanban plugin's skills/kanban/SKILL.md."
    elif command is None:
        reason = board.pad_reason(who)
    if not reason:
        mine = next((c for c, _, sl in card_slugs(board) if sl == who), None)
        if command is None and call.get("session_id") and mine and uses_board(root):
            write_lead(root, mine.title, call["session_id"])
        return _advise(root, call)
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": reason + " Only if this is not board work, start the description or message with `other:`."}}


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


@board_locked
def move(root, slug, column):
    """Move an in-flight card to another column and commit; the file goes back to its old bytes if that fails."""
    board = Board(root)
    new = move_inflight(board, slug, column)
    title = None
    taken = set()
    for sec in INFLIGHT:
        for c in board.cards(sec):
            if card_slug(c, taken) == slug:
                title = c.title
    column = COLUMN_ARGS.get(column.lower(), column)
    with open(board.path, "rb") as f:
        original = f.read()
    try:
        save_board(root, new, 'board: "%s" to %s' % (title, column))
    except BaseException:
        fd, temp = tempfile.mkstemp(dir=root, prefix=".backlog-")
        with os.fdopen(fd, "wb") as f:
            f.write(original)
        os.chmod(temp, os.stat(board.path).st_mode & 0o777)
        os.replace(temp, board.path)
        raise
    print('Moved "%s" to %s.' % (title, column))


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
    """The next version for the card: bump(max(latest v* tag, plugin.json version)); patch for a fix/ branch or Kind: bug, else minor."""
    card, _ = _flight_card(Board(root), slug)
    branch = (card.field("Branch") if card else "") or slug
    patch = (card.field("Kind").lower() == "bug") if card else False
    patch = patch or branch.startswith("fix/") or (not card and branch.startswith("fix-"))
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
    """The version this card already shipped as (its changelog commit is on HEAD and the tag exists), else ""."""
    out = git(root, "log", "--format=%s", "--fixed-strings", "--grep=(%s)" % slug).stdout.split("\n")
    for line in out:
        m = re.fullmatch(r"changelog v(\d+\.\d+\.\d+) \(%s\)" % re.escape(slug), line.strip())
        if m and git(root, "rev-parse", "-q", "--verify", "refs/tags/v" + m.group(1)).returncode == 0:
            return m.group(1)
    return ""


def _ship_archive(root, slug, version):
    """Archive after a release and commit just the card's story and scratchpad paths."""
    try:
        archive(root, slug)
    except BoardError as e:
        raise BoardError("released v%s; archive failed: %s; run board.py archive %s" % (version, e, slug))
    for rel in ("docs/superpowers/cards/%s.md" % slug, "docs/superpowers/scratchpads/%s.md" % slug):
        git(root, "add", "-A", "--", rel)
    if git(root, "diff", "--cached", "--name-only").stdout.strip():
        git(root, "commit", "-q", "-m", "ship: archive %s" % slug)
    print("Shipped %s as v%s" % (slug, version))


def ship(root, slug, tests_cmd=None, release_cmd=None):
    """Land a QA card: rebase on main, retest, merge fast-forward, version, CHANGELOG, release, archive. Holds the ship lock and
    the board lock for the whole window. Leaves evidence, retro, the Shipped entry, cleanup and notify to the lead."""
    if not re.fullmatch(r"[A-Za-z0-9][\w-]*", slug):
        raise BoardError("not a card slug: %s" % slug)
    tests_cmd = tests_cmd or load_config(root).get("tests")
    if not isinstance(tests_cmd, str) or not tests_cmd.strip():
        raise BoardError("no tests command: set tests in .claude/kanban.json or pass --tests (ship never skips the retest)")
    card, _ = _flight_card(Board(root), slug)
    with ship_lock(root, title=card.title if card else slug):
        with board_lock(root):
            _ship(root, slug, tests_cmd, release_cmd)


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
    if git(root, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() != main or git(root, "status", "--porcelain").stdout.strip():
        raise BoardError("%s must be checked out and clean to ship (commit or stash what is there)" % main)
    done_before = _released_version(root, slug)
    if done_before:
        return _ship_archive(root, slug, done_before)  # released earlier, archive failed: never release twice
    if git(wt, "status", "--porcelain").stdout.strip():
        raise BoardError("%s has uncommitted changes: commit them, then ship" % wt)
    top = re.search(r"^## \[v?(\d+\.\d+\.\d+)\]", read_text(os.path.join(root, "CHANGELOG.md")), re.M)
    if top and git(root, "rev-parse", "-q", "--verify", "refs/tags/v" + top.group(1)).returncode:
        raise BoardError("half-done release v%s: finish it with scripts/release.sh %s or remove that CHANGELOG section" % (top.group(1), top.group(1)))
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
    unmet = done_missing(root, card, read_text(os.path.join(root, "docs/superpowers/scratchpads/%s.md" % slug)))  # evidence and Release live on main's pad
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
        if git(root, "rev-parse", "-q", "--verify", "refs/tags/v" + version).returncode == 0:
            hint = "the tag v%s exists: push %s and v%s by hand" % (version, main, version)
        else:
            hint = "fix it by hand, then run scripts/release.sh %s" % version
        raise BoardError("%s; %s. %s was not reset. %s" % (what, half, main, hint))
    try:
        pad = read_text(os.path.join(root, "docs/superpowers/scratchpads/%s.md" % slug)) or pad
        notes = [l.strip() for l in scratchpad_sections(pad).get("Release", "").split("\n") if l.strip() and l.strip().lower() != "none"]
        bullets = [l if l.startswith("- ") else "- " + l for l in notes] or ["- " + title]
        kind = "Fixed" if version.split(".")[2] != "0" else "Added"
        text = read_text(os.path.join(root, "CHANGELOG.md"))
        entry = "## [%s] - %s\n\n### %s\n%s\n\n" % (version, date.today().isoformat(), kind, "\n".join(bullets))
        at = re.search(r"^## \[", text, re.M)
        text = text[:at.start()] + entry + text[at.start():] if at else text.rstrip("\n") + "\n\n" + entry.rstrip("\n") + "\n"
        write_atomic(os.path.join(root, "CHANGELOG.md"), text)
        done = git(root, "commit", "-q", "-m", "changelog v%s (%s)" % (version, slug), "--", "CHANGELOG.md")
        if done.returncode:
            stop("the CHANGELOG commit failed (%s)" % _tail(done.stdout + done.stderr))
    except OSError as e:
        stop("the CHANGELOG could not be written (%s)" % e)
    if release_cmd:
        ran = subprocess.run("%s %s" % (release_cmd, version), shell=True, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    elif os.path.exists(os.path.join(root, "scripts/release.sh")):
        ran = subprocess.run(["bash", "scripts/release.sh", version], cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    else:
        stop("there is no scripts/release.sh and no --release command")
    if ran.returncode:
        tagged = git(root, "rev-parse", "-q", "--verify", "refs/tags/v" + version).returncode == 0
        stop("the release failed (exit %d: %s); the tag v%s %s" % (ran.returncode, _tail(ran.stdout), version, "exists" if tagged else "does not exist"))
    _ship_archive(root, slug, version)


def default_branch(root):
    """The default branch: origin/HEAD, then main, then master; "" when none."""
    head = git(root, "symbolic-ref", "-q", "refs/remotes/origin/HEAD").stdout.strip()
    base = head[len("refs/remotes/origin/"):] if head.startswith("refs/remotes/origin/") else ""
    return base or next((n for n in ("main", "master") if git(root, "rev-parse", "--verify", "-q", "refs/heads/" + n).returncode == 0), "")


def evidence(root, slug, tests, result, checks):
    """Write the scratchpad's `## Evidence` block (before ## Release, replacing an older one) from git output; prints it."""
    if not re.fullmatch(r"[A-Za-z0-9][\w-]*", slug):
        raise BoardError("not a card slug: %s" % slug)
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
    for c in checks:
        crit, _, proof = c.partition("::")
        block += "- [x] %s \u2014 %s\n" % (crit.strip(), proof.strip() or "checked")
    card = _steps_card(root, slug)
    accept = card.accept if card else []
    head, sep, ledger = text.partition("\n## Ledger\n")
    head = re.sub(r"^## Evidence[ \t]*\n.*?(?=^## |\Z)", "", head + "\n", flags=re.M | re.S).rstrip("\n") + "\n"
    m = re.search(r"^## Release[ \t]*$", head, re.M)
    head = head[:m.start()] + block + "\n" + head[m.start():] if m else head + "\n" + block
    write_atomic(path, head + (sep + ledger if sep else ""))
    print(block, end="")
    if warning:
        print(warning)
    if len(checks) < len(accept):
        print("WARNING: the card has %d Accept items but %d --check; add one per item: %s" % (len(accept), len(checks), "; ".join(accept[len(checks):])))


# MARK: framework steps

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


def done_missing(root, card, pad):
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


LEAD = "lead only: the lead invokes it itself, never a subagent"
INVOKE = {
    "superpowers": {
        "brainstorming": "superpowers:brainstorming", "builder-check": "a fresh subagent that reads the spec cold (builder-check-prompt.md)",
        "writing-plans": "superpowers:writing-plans", "using-git-worktrees": "superpowers:using-git-worktrees",
        "test-driven-development": "superpowers:test-driven-development", "subagent-driven-development": "superpowers:subagent-driven-development",
        "tests": "superpowers:test-driven-development (only to write tests); superpowers:systematic-debugging when red",
        "requesting-code-review": "superpowers:requesting-code-review", "receiving-code-review": LEAD + " (superpowers:receiving-code-review)",
        "verification-before-completion": LEAD + " (superpowers:verification-before-completion)",
        "finishing-a-development-branch": LEAD + " (superpowers:finishing-a-development-branch)",
        "systematic-debugging": "superpowers:systematic-debugging"},
    "speckit": {
        "using-git-worktrees": "superpowers:using-git-worktrees (or git worktree add)", "specify": "/speckit.specify", "clarify": "/speckit.clarify",
        "plan": "/speckit.plan", "tasks": "/speckit.tasks", "analyze": "/speckit.analyze", "implement": "/speckit.implement",
        "tests": "the project's tests; superpowers:test-driven-development only to write tests", "analyze-final": "/speckit.analyze",
        "final-review": "superpowers:requesting-code-review", "verification": LEAD + " (run the checks the card promised)"},
    "bmad": {
        "analyst": "the BMAD analyst agent", "pm": "the BMAD pm agent", "architect": "the BMAD architect agent", "po": "the BMAD po agent",
        "using-git-worktrees": "superpowers:using-git-worktrees (or git worktree add)", "dev": "the BMAD dev agent",
        "tests": "the project's tests; superpowers:test-driven-development only to write tests", "code-review": "the BMAD qa agent",
        "verification": LEAD + " (run the checks the card promised)"},
    "none": {
        "plan": "write the plan in the scratchpad's ## Plan", "using-git-worktrees": "git worktree add", "implement": "the plan's tasks, tests first",
        "tests": "the project's tests", "final-review": "a fresh reviewer subagent", "verification": LEAD + " (run the checks the card promised)"},
}
ROLE_OF = {"tests": "tests", "requesting-code-review": "final_review", "code-review": "review", "final-review": "final_review",
           "brainstorming": "research", "specify": "research", "clarify": "research", "analyze": "research", "analyze-final": "research",
           "analyst": "research", "pm": "research", "architect": "research", "po": "research", "plan": "research", "builder-check": "research"}
BRIEF_ROLES = ("implement", "tests", "review", "final_review", "research")


def step_brief(root, slug, step_name, role=None):
    """The filled header of a subagent brief (spec 6.1): framework, step, role, skill to invoke, the card's words, the step command."""
    config = load_config(root)
    fw = steps_framework(config)
    known = list(dict.fromkeys([e["name"] for e in STEPS[fw]] + STEP_EXTRAS.get(fw, [])))
    if step_name not in known:
        raise BoardError("%s is not a step of %s; allowed: %s" % (step_name, fw, ", ".join(known)))
    card = _steps_card(root, slug)
    if not card:
        raise BoardError("no card with the scratchpad %s.md" % slug)
    role = role or ROLE_OF.get(step_name, "implement")
    if role not in BRIEF_ROLES:
        raise BoardError("role must be one of: %s" % ", ".join(BRIEF_ROLES))
    invoke = INVOKE[fw].get(step_name, "")
    lines = ["Framework: %s   Step: %s   Role: %s" % ("plain" if fw == "none" else fw, step_name, role),
             "Card slug: %s   Worktree: %s   Branch: %s" % (slug, os.path.join(root, ".claude", "worktrees", slug), card.field("Branch") or "<set when the worktree is made>"),
             "Description prefix: start every dispatch of this card with `card:%s:` (e.g. `card:%s: implement`)." % (slug, slug),
             "Invoke first: " + invoke]
    if invoke.startswith("lead only"):
        lines.append("(%s: do not put this step in a subagent brief.)" % step_name)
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
        if re.search(r"^Framework:", prompt, re.M) and re.search(r"^Invoke first:", prompt, re.M):
            return None
        mark = _reminded(root, Board(root).doing)
        if mark is None:
            return None
        return "Name the framework skill in this brief: board.py brief <slug> <step> [--role <role>] prints the header (Framework, Step, Role, Invoke first)."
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


LESSON_MIN, LESSON_MAX = 10, 160
HIDDEN_CATEGORIES = {"Cc", "Cf", "Zl", "Zp", "Co"}  # control, format (zero-width, tags), line and paragraph separators, private use


def check_lesson_text(text):
    """A lesson's text: trimmed, one line, 10-160 chars, no backtick; else BoardError."""
    text = str(text).strip()
    if "\n" in text or "\r" in text:
        raise BoardError("a lesson is one line")
    if "`" in text:
        raise BoardError("a lesson has no backticks")
    if any(unicodedata.category(ch) in HIDDEN_CATEGORIES for ch in text):
        raise BoardError("a lesson has no hidden or control characters")
    if not LESSON_MIN <= len(text) <= LESSON_MAX:
        raise BoardError("a lesson is %d-%d characters (this one is %d)" % (LESSON_MIN, LESSON_MAX, len(text)))
    return text


FIX_WAVE = re.compile(r"^- .*(?:fix (?:wave|round)|review fix)", re.M | re.I)  # a Done line that records a fix round (retro and metrics)


def lesson_id(text):
    """L + 6 hex of sha1 over the text lowercased, punctuation removed, whitespace collapsed."""
    norm = " ".join(re.sub(r"[^\w\s]", "", text.lower()).split())
    return "L" + hashlib.sha1(norm.encode("utf-8")).hexdigest()[:6]


def retro(root, slug, line, candidates):
    """Write the scratchpad's `## Retro` block (before ## Release, replacing an older one); prints it."""
    if not re.fullmatch(r"[A-Za-z0-9][\w-]*", slug):
        raise BoardError("not a card slug: %s" % slug)
    if len(candidates) > 2:
        raise BoardError("at most 2 lesson candidates per card (got %d)" % len(candidates))
    line = " ".join(str(line).split())
    if not line:
        raise BoardError("--line says what slowed us (\"Nothing slowed us.\" is allowed)")
    candidates = [check_lesson_text(c) for c in candidates]
    with _steps_lock(root, slug):
        _retro(root, slug, line, candidates)


def _retro(root, slug, line, candidates):
    rel = "docs/superpowers/scratchpads/%s.md" % slug
    path = os.path.join(root, rel)
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        raise BoardError("no scratchpad " + rel)
    parts = scratchpad_sections(text)
    for e in read_steps(text):
        if e["state"] in ("skipped", "adopted") and not re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(e["name"]), line, re.I):
            print('WARNING: %s step "%s" is not named in the retro line' % (e["state"], e["name"]))
    fixes = len(FIX_WAVE.findall(parts.get("Done", "")))
    found = " ".join(parts.get("Open findings", "").split())
    title = re.match(r"# Scratchpad: (.+)", text)
    waits = 0
    if title:
        waits = sum(1 for t in card_timeline(root, title.group(1).strip(), rel) if re.search(r"\bblocked\b", t["subject"], re.I))
    block = "## Retro\n\n- Slowed us: %s\n- Fix waves: %d\n- Open findings at ship: %s\n" % (
        line, fixes, "none" if not found or found.lower().rstrip(".") == "none" else found)
    if waits:
        block += "- Blocked waits: %d\n" % waits
    for c in candidates:
        block += "Lesson candidate: %s\n" % c
    head, sep, ledger = text.partition("\n## Ledger\n")
    head = re.sub(r"^## Retro[ \t]*\n.*?(?=^## |\Z)", "", head + "\n", flags=re.M | re.S).rstrip("\n") + "\n"
    m = re.search(r"^## Release[ \t]*$", head, re.M)
    head = head[:m.start()] + block + "\n" + head[m.start():] if m else head + "\n" + block
    write_atomic(path, head + (sep + ledger if sep else ""))
    print(block, end="")


LESSONS_FILE, REJECTED_FILE, LESSONS_CAP = ".claude/kanban-lessons.md", ".claude/kanban-lessons-rejected.txt", 28  # lesson lines (`- `)
LESSONS_HEAD = ("# Kanban lessons\n<!-- Accepted by the user. board.py lessons writes this file; the agent never does. Max %d lessons. -->\n"
                % LESSONS_CAP)


def lessons_data(root):
    """{accepted, candidates, rejected, used, cap}: candidates are the `Lesson candidate:` lines of archived stories' Retro blocks
    that are neither accepted nor rejected, most repeated first, then newest story."""
    text = read_text(os.path.join(root, LESSONS_FILE))
    accepted = [{"id": m.group(2), "text": m.group(1), "cards": [c for c in m.group(3).split(", ") if c]}
                for m in re.finditer(r"^- (.+) \[(L[0-9a-f]{6})\] \((.*)\)$", text, re.M)]
    rejected = {m.group(1) for m in re.finditer(r"^(L[0-9a-f]{6}) ", read_text(os.path.join(root, REJECTED_FILE)), re.M)}
    done = {a["id"] for a in accepted} | rejected
    found = {}
    files = [f for f in glob.glob(os.path.join(root, "docs", "superpowers", "cards", "*.md"))
             if re.fullmatch(r"[A-Za-z0-9][\w-]*", os.path.basename(f)[:-3])]

    def story_date(f):  # commit date of the story (0 when untracked), not mtime
        out = git(root, "log", "-1", "--format=%ct", "--", os.path.relpath(f, root), timeout=5).stdout.strip()
        return int(out) if out.isdigit() else 0
    for path in sorted(files, key=lambda f: (-story_date(f), os.path.basename(f))):
        slug = os.path.basename(path)[:-3]
        retro_text = scratchpad_sections(read_text(path)).get("Retro", "")
        for m in re.finditer(r"^Lesson candidate: (.+)$", retro_text, re.M):
            try:
                t = check_lesson_text(m.group(1))
            except BoardError:
                continue
            i = lesson_id(t)
            if i in done:
                continue
            c = found.setdefault(i, {"id": i, "text": t, "count": 0, "cards": []})
            if slug not in c["cards"]:
                c["cards"].append(slug)
                c["count"] += 1
    cands = sorted(found.values(), key=lambda c: -c["count"])  # stable: newest story first within a count
    return {"accepted": accepted, "candidates": cands, "rejected": len(rejected), "used": len(re.findall(r"^- ", text, re.M)), "cap": LESSONS_CAP}


def lessons_write(root, rel, new, message):
    """Write rel atomically and commit just it; refuse (409) when it is dirty or a rebase or merge runs."""
    for name in ("rebase-merge", "rebase-apply", "MERGE_HEAD"):
        where = git(root, "rev-parse", "--git-path", name).stdout.strip()
        if where and os.path.exists(os.path.join(root, where)):
            raise BoardError("a rebase or merge is in progress: finish it, then try again", 409)
    path = os.path.join(root, rel)
    ign = git(root, "check-ignore", "-v", "--", rel)
    if ign.returncode == 0 and ign.stdout.strip():
        rule = ign.stdout.split("\t")[0].strip()
        raise BoardError("%s is ignored by the gitignore rule %s: remove that rule, then try again" % (rel, rule))
    if git(root, "status", "--porcelain", "--", rel).stdout.strip():
        raise BoardError("%s has uncommitted changes: commit or discard them, then try again" % rel, 409)
    old = read_text(path) if os.path.exists(path) else None
    write_atomic(path, new)
    done = git_retry(root, "add", "--", rel)
    if not done.returncode:
        done = git_retry(root, "commit", "-q", "-m", message, "--", rel)
    if done.returncode:
        git(root, "reset", "-q", "--", rel)
        if old is None:
            os.remove(path)
        else:
            write_atomic(path, old)
        raise BoardError("the commit failed: " + (done.stderr or done.stdout).strip())


def lesson_candidate(root, id):
    if not re.fullmatch(r"L[0-9a-f]{6}", str(id)):
        raise BoardError("not a lesson id: %s" % id)
    data = lessons_data(root)
    found = next((c for c in data["candidates"] if c["id"] == id), None)
    if not found:
        raise BoardError("%s is not an open candidate (unknown, accepted or rejected)" % id)
    return found, data


def lessons_accept(root, id, text=None):
    found, data = lesson_candidate(root, id)
    text = check_lesson_text(found["text"] if text is None else text)
    have = read_text(os.path.join(root, LESSONS_FILE))
    if data["used"] + 1 > LESSONS_CAP:
        raise BoardError("lessons file is full (%d of %d): remove one by hand, then accept" % (data["used"], LESSONS_CAP))
    have = have or LESSONS_HEAD
    have += ("" if have.endswith("\n") else "\n") + "- %s [%s] (%s)\n" % (text, id, ", ".join(found["cards"]))
    lessons_write(root, LESSONS_FILE, have, "lessons: accept " + id)


def lessons_reject(root, id):
    found, _ = lesson_candidate(root, id)
    have = read_text(os.path.join(root, REJECTED_FILE))
    have += ("" if not have or have.endswith("\n") else "\n") + "%s %s\n" % (id, found["text"])
    lessons_write(root, REJECTED_FILE, have, "lessons: reject " + id)


def lessons_command(root, args):
    try:
        if args[:1] == ["accept"] and len(args) in (2, 4) and args[2:3] in ([], ["--text"]):
            lessons_accept(root, args[1], args[3] if len(args) == 4 else None)
            print("Accepted %s." % args[1])
        elif args[:1] == ["reject"] and len(args) == 2:
            lessons_reject(root, args[1])
            print("Rejected %s." % args[1])
        elif args in ([], ["--json"]):
            data = lessons_data(root)
            if args:
                print(json.dumps(data))
                return 0
            print("Accepted: %d lessons, %d of %d lines used. Rejected: %d." % (len(data["accepted"]), data["used"], data["cap"], data["rejected"]))
            for c in data["candidates"]:
                print("%s  %d card%s  %s  (%s)" % (c["id"], c["count"], "" if c["count"] == 1 else "s", c["text"], ", ".join(c["cards"])))
            if not data["candidates"]:
                print("No candidates yet. They appear when a card ships with `board.py retro`.")
        else:
            print('ERROR: usage: board.py lessons [--json] | lessons accept <id> [--text "<edited>"] | lessons reject <id>')
            return 1
    except BoardError as e:
        print("ERROR: %s" % e)
        return 1
    return 0


CARD_CAP = 64 * 1024
STORY_KEYS = {"steps": "Steps", "done": "Done", "decisions": "Decisions", "open_findings": "Open findings", "tests": "Tests", "notes": "Notes", "evidence": "Evidence", "retro": "Retro", "release": "Release"}


def inside_docs(root, rel):
    """The real path of rel when it stays under docs/superpowers/, else ""."""
    base = os.path.realpath(os.path.join(root, "docs/superpowers"))
    path = os.path.realpath(os.path.join(root, rel))
    return path if rel and not os.path.isabs(rel) and path.startswith(base + os.sep) else ""


def read_text(path):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except (OSError, ValueError):
        return ""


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


def cleanup(root, branch, check=False):
    """Remove a merged branch's worktree, local branch and origin branch, then verify nothing is left."""
    if branch.startswith("-") or git(root, "check-ref-format", "--branch", branch).returncode:
        print("ERROR: not a usable branch name: %s" % branch)
        return 1
    ref = "refs/heads/" + branch

    def fail(msg, r=None):
        print("ERROR: " + msg + (": " + r.stderr.strip() if r is not None and r.stderr.strip() else ""))
        return 1

    def remote_sha():
        out = git(root, "ls-remote", "origin", ref).stdout.split()
        return out[0] if out and len(out) > 1 and out[1] == ref else ""

    def leftovers():
        left = []
        if git(root, "rev-parse", "--verify", "-q", ref).returncode == 0:
            left.append("local branch " + branch)
        path = None
        for line in git(root, "worktree", "list", "--porcelain").stdout.splitlines():
            if line.startswith("worktree "):
                path = line[9:]
            elif line == "branch " + ref:
                left.append("worktree " + path)
        if remote_sha():
            left.append("origin branch " + branch)
        return left

    if not check:
        base = default_branch(root)
        if not base:
            return fail("no default branch found (origin/HEAD, main, master); nothing was touched")
        if branch == base:
            return fail("%s is the default branch; nothing was touched" % branch)
        if git(root, "symbolic-ref", "-q", "HEAD").stdout.strip() == ref:
            return fail("%s is checked out in the main checkout; nothing was touched" % branch)
        sha = git(root, "rev-parse", "--verify", "-q", ref).stdout.strip()
        if not sha:
            return fail("no local branch %s; nothing was touched" % branch)
        if git(root, "merge-base", "--is-ancestor", ref, "refs/heads/" + base).returncode:
            return fail("%s is not merged into %s; nothing was touched" % (branch, base))
        git(root, "worktree", "prune")
        wts = [l[9:] for l in leftovers() if l.startswith("worktree ")]
        for wt in wts:
            if git(wt, "status", "--porcelain").stdout.strip():
                return fail("%s has uncommitted changes; nothing was removed" % wt)
        rsha = remote_sha()
        if rsha:
            r = git(root, "fetch", "origin", base)
            if r.returncode:
                return fail("git fetch origin %s failed" % base, r)
            # in base itself, or only as rebased copies (git cherry: every remote-only commit has a "-" twin in base)
            up = "refs/remotes/origin/" + base
            if git(root, "merge-base", "--is-ancestor", rsha, up).returncode and \
                    git(root, "merge-base", "--is-ancestor", rsha, "refs/heads/" + base).returncode and \
                    any(l.startswith("+") for l in git(root, "cherry", up, rsha).stdout.splitlines()):
                print("ERROR: origin/%s has commits not in %s; nothing was touched" % (branch, base))
                return 1
        for wt in wts:
            r = git(root, "worktree", "remove", wt)
            if r.returncode:
                return fail("git worktree remove failed", r)
        r = git(root, "update-ref", "-d", ref, sha)
        if r.returncode:
            return fail("could not delete local branch", r)
        if rsha:
            r = git(root, "push", "origin", "--force-with-lease=%s:%s" % (ref, rsha), ":" + ref)
            if r.returncode:
                return fail("could not delete origin branch", r)
        git(root, "worktree", "prune")
    left = leftovers()
    if left:
        print("Left behind: " + "; ".join(left))
        return 1
    print("Clean: no worktree or branch left for %s." % branch)
    return 0


def run(args, root):
    command = args[0] if args else "status"
    if args == ["init"]:
        return init(root)
    if args[:1] == ["serve"]:
        return serve(root, args[1:])
    if args in (["web-url"], ["web-url", "--open"]):
        return web_url(root, bool(args[1:]))
    if command == "cleanup" and len(args) in (2, 3) and args[2:] in ([], ["--check"]):
        return cleanup(root, args[1], check=bool(args[2:]))
    if command == "archive" and len(args) in (2, 4) and args[2:3] in ([], ["--from"]):
        try:
            archive(root, args[1], args[3] if len(args) == 4 else None)
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "ship" and len(args) in (2, 4, 6) and all(a in ("--tests", "--release") for a in args[2::2]) and len(set(args[2::2])) == len(args[2::2]):
        opts = dict(zip(args[2::2], args[3::2]))
        try:
            ship(root, args[1], opts.get("--tests"), opts.get("--release"))
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "move" and len(args) == 3:
        try:
            move(root, args[1], args[2])
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "evidence" and len(args) >= 2:
        opts, i = {"--tests": [], "--result": [], "--check": []}, 2
        while i + 1 < len(args) and args[i] in opts:
            opts[args[i]].append(args[i + 1])
            i += 2
        if i != len(args) or len(opts["--tests"]) != 1 or len(opts["--result"]) != 1:
            print('ERROR: usage: board.py evidence <slug> --tests "<cmd>" --result "<line>" [--check "<criterion> :: <proof>"]...')
            return 1
        try:
            evidence(root, args[1], opts["--tests"][0], opts["--result"][0], opts["--check"])
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "step" and len(args) >= 2:
        opts, i, name = {"--note": "", "--skip": "", "--adopt": "", "--skip-planning": ""}, 2, ""
        if i < len(args) and not args[i].startswith("--"):
            name, i = args[i], i + 1
        red = False
        while i < len(args) and (args[i] == "--red" or (args[i] in opts and i + 1 < len(args))):
            if args[i] == "--red":
                red, i = True, i + 1
            else:
                opts[args[i]], i = args[i + 1], i + 2
        if i != len(args) or not (name or opts["--skip-planning"]):
            print('ERROR: usage: board.py step <slug> <name> [--note T] [--skip WHY] [--red] [--adopt a,b] [--skip-planning WHY]')
            return 1
        try:
            print(step(root, args[1], name, opts["--note"], opts["--skip"], opts["--adopt"], opts["--skip-planning"], red))
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "brief" and len(args) in (3, 5) and args[3:4] in ([], ["--role"]):
        try:
            print(step_brief(root, args[1], args[2], args[4] if len(args) == 5 else None))
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "retro" and len(args) >= 2:
        opts, i = {"--line": [], "--candidate": []}, 2
        while i + 1 < len(args) and args[i] in opts:
            opts[args[i]].append(args[i + 1])
            i += 2
        if i != len(args) or len(opts["--line"]) != 1:
            print('ERROR: usage: board.py retro <slug> --line "<what slowed us>" [--candidate "<lesson>"]...')
            return 1
        try:
            retro(root, args[1], opts["--line"][0], opts["--candidate"])
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "lessons":
        return lessons_command(root, args[1:])
    if command == "notify" and len(args) >= 3 and len(args) % 2 == 1 and all(a in ("--detail", "--slug") for a in args[3::2]) \
            and len(set(args[3::2])) == len(args[3::2]):
        opts = dict(zip(args[3::2], args[4::2]))
        try:
            notify(root, args[1], args[2], opts.get("--detail", ""), slug=opts.get("--slug", ""))
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "approval" and len(args) in (3, 5) and args[3:4] in ([], ["--why"]):
        try:
            code, said = approval(root, args[1], args[2], args[4] if len(args) == 5 else "")
        except BoardError as e:
            print("ERROR: %s" % e)
            return 2
        if said:
            print(said)
        return code
    if command == "add" and len(args) >= 2:
        rest, opts = args[1:], {}
        for flag in ("--title", "--follow-up", "--kind"):
            if flag in rest[:-1]:
                i = rest.index(flag)
                opts[flag], rest = rest[i + 1], rest[:i] + rest[i + 2:]
        try:
            if "--follow-up" in opts and "--title" in opts:
                raise BoardError("--title does not go with --follow-up: the follow-up sets the title.")
            if "--follow-up" in opts:
                print("Added: %s." % followup_card(root, opts["--follow-up"], opts.get("--kind"), " ".join(rest)))
            elif "--kind" in opts:
                raise BoardError("--kind goes with --follow-up.")
            else:
                print("Added: %s." % add_card(root, opts.get("--title", ""), " ".join(rest)))
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "metrics":
        return metrics_command(root, args[1:])
    if command == "approve" and len(args) == 3:
        try:
            approve_card(root, args[1], args[2])
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        print("Approved %s on %s: top of Backlog." % (args[2], args[1]))
        return 0
    if command in ("config", "gitignore", "tools", "updates", "set-model"):
        board = None
    else:
        board = Board(root)
    if command == "status" and len(args) < 2:
        status(board)
    elif command == "pause" and args[1:] in ([], ["now"]):
        pause(board, now=args[1:] == ["now"])
    elif command == "resume" and args[1:] in ([], ["--repaired"]):
        return resume(board, repaired=bool(args[1:]))
    elif command == "resume" and len(args) in (2, 3) and not args[1].startswith("-") and args[2:] in ([], ["--repaired"]):
        return resume(board, repaired=bool(args[2:]), slug=args[1])
    elif args == ["pick"]:
        return pick(board)
    elif command == "gate" and len(args) <= 2:
        flight = card_slugs(board)
        if len(args) == 2:
            flight = [f for f in flight if f[2] == args[1]]
            if not flight:
                print("no card in flight with the slug %s (in flight: %s)" % (args[1], ", ".join(sl for _, _, sl in card_slugs(board)) or "none"))
                return 1
        changed = unread_events(root)
        if len(board.inflight_all()) > board.limit:
            print("WARNING: more than one card in flight")
        results = []
        for card, column, slug in flight or [(None, "", None)]:
            reason = board.stop_reason(slug) or board.pad_reason(slug)
            extra = ""
            if not reason and card:
                extra = steps_gate_message(root, slug, board)
                if extra.startswith("Missing step"):
                    reason, extra = extra, ""
            if not reason and card and card.field("Phase").startswith("build"):
                unmet = ready_missing(board, card)
                if unmet:
                    reason = "Not ready: " + "; ".join(r for _, r in unmet)
            tag = "%s: " % slug if len(flight) > 1 else ""
            results.append((reason, "".join(tag + l + "\n" for l in extra.split("\n") if l) if extra else "",
                            tag + (reason or "Go on." + (" The card is in %s." % column if card else ""))))
        print((changed + "\n" if changed else "") + "".join(e for _, e, _ in results) + "\n".join(m for _, _, m in results))
        return 1 if any(r for r, _, _ in results) else 0
    elif command == "tokens" and len(args) <= 3 and "--card" in args[1:2] + args[2:3]:
        rest = [a for a in args[1:] if a != "--card"]
        tokens(rest[0] if rest else last_kanban_session(root), by_card=True)
    elif command == "tokens" and len(args) <= 2:
        tokens(args[1] if len(args) == 2 else last_kanban_session(root))
    elif args == ["config"]:
        print(json.dumps(load_config(root), indent=2))
    elif args == ["tools"]:
        print(json.dumps(TOOLS, indent=2))
    elif args == ["updates"]:
        print(json.dumps(UPDATES, indent=2))
    elif command == "set-model" and len(args) == 2:
        if args[1] == "inherit":
            print("Nothing to set: inherit means the session keeps its own model.")
            return 0
        if not re.fullmatch(r"(opus|sonnet|haiku|default|opusplan|claude-[a-z0-9-]+)(\[1m\])?", args[1]):
            print("Not a model: %s. Use opus, sonnet, haiku, default, opusplan or a full claude-* id (optionally with [1m])." % args[1])
            return 1
        set_session_model(root, args[1])
    elif command == "gitignore" and len(args) in (2, 3) and args[1] in FRAMEWORKS and args[2:] in ([], ["--graphify"]):
        gitignore(root, args[1], len(args) == 3)
    elif args == ["recall"]:
        recall(board)
    elif args == ["json"]:
        print(json.dumps(pane_data(board)))
    elif args == ["verify"]:
        found = gaps(board)
        flight = card_slugs(board)
        if flight and (board.limit > 1 or len(flight) > 1):
            leads = read_leads(root)
            for card, _, sl in flight:
                branch = card.field("Branch")
                tree = worktree_of(root, branch) if branch else ""
                mine = [g.split(": ", 1)[1] if g.startswith(sl + ": ") else g for g in gaps(board, sl)]
                print("%s: claim %s, worktree %s, branch %s, scratchpad %s%s" % (
                    sl, "yes" if sl in leads else "no",
                    (tree if tree and os.path.isdir(tree) else "missing") if branch else "none",
                    branch or "none",
                    (card.scratchpad if os.path.isfile(os.path.join(root, card.scratchpad)) else card.scratchpad + " missing") if card.scratchpad else "none",
                    "; " + "; ".join(mine) if mine else ""))
        else:
            print("\n".join("- " + g for g in found) or "Nothing would be lost.")
        return 1 if found else 0
    else:
        print(__doc__)
        return 64
    return 0


def main(args):
    if args == ["selftest"]:
        return selftest()
    if args == ["version"]:
        print(version())
        return 0
    if args == ["hook"]:
        # Any failure to find a board means no board: allow. Only a real board (backlog.md with a Board: line)
        # that cannot be read fails closed (exit 2 blocks the call).
        try:
            root = main_checkout()
            if not uses_board(root):
                return 0  # a plugin hook fires in every project: only boards are gated
        except Exception:
            return 0  # no git, not a repo, no backlog.md, unreadable file: no board here
        try:
            denied = hook(root, json.load(sys.stdin))
        except Exception as e:
            print("kanban board unreadable, so this is blocked: %s" % e, file=sys.stderr)
            return 2
        if denied:
            print(json.dumps(denied))
        return 0
    if args == ["update-check"]:
        msg = update_check()
        if msg:
            print(json.dumps({"systemMessage": msg, "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": msg}}))
        return 0
    if args == ["title"]:
        # Fails open: a title is never worth blocking a prompt.
        try:
            root = main_checkout()
            if not uses_board(root):
                return 0
            try:
                d = json.loads(sys.stdin.read() or "{}") if select.select([sys.stdin], [], [], 2)[0] else {}
                board = Board(root)
                if (isinstance(d, dict) and d.get("session_id") and board.doing and re.match(
                        r"/kanban(?::kanban)?\s+(resume|start|continue)\b", str(d.get("prompt") or "").strip(), re.I)):
                    write_lead(root, board.doing.title, d["session_id"])
            except Exception:
                pass
            out = {"hookEventName": "UserPromptSubmit", "sessionTitle": session_title(Board(root))}
            changed = unread_events(root)
            if changed:
                out["additionalContext"] = changed
            print(json.dumps({"hookSpecificOutput": out}))
        except Exception:
            pass
        return 0
    if args == ["recall"]:
        # Fails open and silent, like title: no board here, nothing to recall.
        try:
            root = main_checkout()
            if uses_board(root):
                recall(Board(root))
        except Exception:
            pass
        return 0
    try:
        return run(args, main_checkout())
    except BoardError as e:
        print("board.py: %s" % e)
        return 2


# MARK: metrics

METRICS_FEW = 5
LIVE_COLS = {"Backlog", "Blocked"} | set(INFLIGHT)  # any column a card sits in before it ships
METRICS_COLS = ("Backlog", "Doing", "Ready for review", "QA", "Blocked", "Shipped")


def metrics_cache_path(root):
    """Inside the git dir (shared by worktrees), so no file lands in a working tree."""
    common = git(root, "rev-parse", "--git-common-dir").stdout.strip() or ".git"
    return os.path.join(os.path.abspath(os.path.join(root, common)), "kanban-metrics.json")


def backlog_events(root):
    """Every card's column over time, from ONE `git log -p` pass over backlog.md (first-parent, oldest first):
    {title: [[unix time, [columns it is in, sorted; empty when gone]], ...]}; a title can sit in Shipped and Backlog at once. The file is replayed hunk by hunk, so no git call per card."""
    done = git(root, "log", "--first-parent", "--reverse", "-p", "-U0", "--no-color", "--format=@@@%H %ct", "--", "backlog.md")
    if done.returncode:
        return {}
    lines, events, last, ts = [], {}, {}, 0
    hunks, hunk = [], None

    def finish():
        for a, b, added, _o, _n in reversed(hunks):
            at = a - 1 if b else a
            lines[at:at + b] = added
        hunks.clear()
        col, seen = None, {}
        for line in lines:
            if line.startswith("## "):
                col = line[3:].strip()
            m = re.match(r"- (?:~~)?\*\*(.+?)\*\*", line)
            if m and col in METRICS_COLS:
                seen.setdefault(m.group(1), set()).add(col)
        for title in set(seen) | set(last):
            now = sorted(seen.get(title, ()))
            if last.get(title, []) != now:
                events.setdefault(title, []).append([ts, now])
                last[title] = now

    started = False
    for line in done.stdout.split("\n"):
        if hunk and (hunk[3] > 0 or hunk[4] > 0) and line[:1] in ("+", "-", "\\"):
            if line[0] == "+":
                hunk[2].append(line[1:])
                hunk[4] -= 1
            elif line[0] == "-":
                hunk[3] -= 1
            continue
        if line.startswith("@@@"):
            if started:
                finish()
            started, hunk = True, None
            try:
                ts = int(line.split()[1])
            except (IndexError, ValueError):
                ts = 0
            continue
        m = re.match(r"@@ -(\d+)(?:,(\d+))? \+\d+(?:,(\d+))? @@", line)
        if m:
            b = int(m.group(2) if m.group(2) is not None else 1)
            d = int(m.group(3) if m.group(3) is not None else 1)
            hunk = [int(m.group(1)), b, [], b, d]
            hunks.append(hunk)
    if started:
        finish()
    return events


def _percentile(values, p):
    """p50 is the true median (mean of the middle two when even); others are nearest-rank."""
    values = sorted(values)
    if p == 50:
        mid = len(values) // 2
        return values[mid] if len(values) % 2 else (values[mid - 1] + values[mid]) / 2
    return values[max(0, -(-len(values) * p // 100) - 1)]


def metrics_events(root):
    """backlog_events, cached in <git common dir>/kanban-metrics.json by the newest commit that touched backlog.md."""
    head = git(root, "log", "-1", "--format=%H", "--", "backlog.md").stdout.strip()
    path = metrics_cache_path(root)
    try:
        with open(path, encoding="utf-8") as f:
            cached = json.load(f)
        if head and cached.get("head") == head and cached.get("v") == 3 and isinstance(cached.get("events"), dict):
            return head, cached["events"]
    except (OSError, ValueError):
        pass
    events = backlog_events(root)
    try:
        write_atomic(path, json.dumps({"v": 3, "head": head, "events": events}))
    except OSError:
        pass
    return head, events


def _span(seconds):
    if seconds < 3600:
        return "%d min" % round(seconds / 60)
    if seconds < 86400 * 2:
        return "%.1f h" % (seconds / 3600)
    return "%.1f days" % (seconds / 86400)


def flow_metrics(root, days=30, now=None):
    """Flow numbers for the last `days` days and for all time, from history already kept (no new fields on cards).
    Each metric carries n, its sample size, and `few` when n is under 5."""
    now = int(now if now is not None else time.time())
    head, events = metrics_events(root)
    text = ""
    try:
        with open(os.path.join(root, "backlog.md"), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        pass
    stories = {}
    for m in re.finditer(r"^- (?:~~)?\*\*(.+?)\*\*(?:~~)? — .*? Story: `docs/superpowers/cards/([^`/]+)\.md`", text, re.M):
        stories[m.group(1)] = m.group(2)
    follow = set()
    fb = Board(root)
    for c in [c for c, _ in fb.inflight_all()] + fb.cards("Blocked") + fb.cards("Backlog"):
        m = re.fullmatch(r"docs/superpowers/cards/([^/]+)\.md", c.field("Follow-up of").strip("` "))
        if m:
            follow.add(m.group(1))

    def followed(title):
        return stories.get(title) in follow
    cards = []
    for title, seq in events.items():
        ships, live = [], True  # a ship: Shipped and nowhere else, after the title was last live in another column
        for t, cols in seq:
            if LIVE_COLS & set(cols):
                live = True
            elif "Shipped" in cols and live:
                ships.append(t)
                live = False
        prev = -1
        mine = []
        for ship in ships:
            start = next((t for t, cols in seq if prev < t <= ship and set(INFLIGHT) & set(cols)), None)
            blocked = 0
            if start is not None:
                for i, (t, cols) in enumerate(seq):
                    if "Blocked" in cols and start <= t < ship:
                        end = seq[i + 1][0] if i + 1 < len(seq) else ship
                        blocked += max(0, min(end, ship) - t)
            again = any(t > ship and LIVE_COLS & set(cols) for t, cols in seq)
            mine.append({"title": title, "ship": ship, "cycle": ship - start if start is not None else None,
                         "blocked": blocked, "reopened": again})
            prev = ship
        if mine and followed(title):
            mine[-1]["reopened"] = True
        cards.extend(mine)
    rev = git(root, "log", "--first-parent", "-i", "--grep=^revert", "--format=%ct").stdout.split()
    revert_times = [int(x) for x in rev if x.isdigit()]
    cl_text = ""
    try:
        with open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8") as f:
            cl_text = f.read()
    except OSError:
        pass
    releases = []  # (date as unix time, rolled back?)
    for part in re.split(r"^## ", cl_text, flags=re.M)[1:]:
        m = re.match(r"\[?[\w.\-]+\]? - (\d{4}-\d\d-\d\d)", part)
        if m:
            when = int(datetime.strptime(m.group(1), "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp())
            releases.append((when, bool(re.search(r"^### Reverted", part, re.M))))

    def story_fixed(slug):
        try:
            with open(os.path.join(root, "docs", "superpowers", "cards", slug + ".md"), encoding="utf-8") as f:
                body = f.read()
        except OSError:
            return None
        done = re.search(r"^## Done\n(.*?)(?=^## |\Z)", body, re.M | re.S)
        if not done:
            return None
        return bool(FIX_WAVE.search(done.group(1)))

    first = min([c["ship"] for c in cards] or [now])

    def build(since):
        mine = [c for c in cards if c["ship"] >= since]
        span_days = max(7.0, (now - max(since, first)) / 86400)  # per week is never stated over less than a week
        timed = [c for c in mine if c["cycle"] is not None]
        cyc = [c["cycle"] for c in timed]
        fixes = [f for f in (story_fixed(stories[c["title"]]) for c in mine if c["title"] in stories) if f is not None]
        tot = sum(cyc)
        rel = [r for r in releases if r[0] >= since]
        out = {
            "shipped": {"n": len(mine), "value": len(mine), "per_week": round(len(mine) / (span_days / 7), 2),
                        "text": "%d shipped, %.1f per week" % (len(mine), len(mine) / (span_days / 7))},
            "cycle": {"n": len(cyc), "median": _percentile(cyc, 50) if cyc else None, "p85": _percentile(cyc, 85) if cyc else None},
            "blocked": {"n": len(timed), "seconds": sum(c["blocked"] for c in timed),
                        "share": round(sum(c["blocked"] for c in timed) / tot, 3) if tot else None},
            "fix_rounds": {"n": len(fixes), "with_fix": sum(fixes), "rate": round(sum(fixes) / len(fixes), 3) if fixes else None},
            "reopened": {"n": len(mine), "count": sum(c["reopened"] for c in mine)},
            "rollbacks": {"n": len(rel), "count": sum(1 for r in rel if r[1]) + sum(1 for t in revert_times if t >= since)},
        }
        c = out["cycle"]
        c["text"] = "median %s, p85 %s" % (_span(c["median"]), _span(c["p85"])) if cyc else "no data"
        b = out["blocked"]
        b["text"] = "%s blocked, %d%% of cycle time" % (_span(b["seconds"]), round(b["share"] * 100)) if b["share"] is not None else "no data"
        f = out["fix_rounds"]
        f["text"] = "%d of %d stories mention a fix (approximation)" % (f["with_fix"], f["n"]) if fixes else "no data"
        out["reopened"]["text"] = "%d of %d shipped cards came back" % (out["reopened"]["count"], len(mine))
        out["rollbacks"]["text"] = "%d rollback%s in %d release%s" % (out["rollbacks"]["count"], "" if out["rollbacks"]["count"] == 1 else "s", len(rel), "" if len(rel) == 1 else "s")
        for v in out.values():
            v["few"] = v["n"] < METRICS_FEW
        return out

    return {"head": head, "days": days, "now": now, "window": build(now - days * 86400), "all": build(0)}


METRIC_NAMES = (("shipped", "Shipped"), ("cycle", "Cycle time (in flight to Shipped)"), ("blocked", "Blocked time"),
                ("fix_rounds", "Fix-round rate"), ("reopened", "Reopened"), ("rollbacks", "Rollbacks"))


def metrics_text(data):
    out = []
    for key, label in (("window", "Last %d days" % data["days"]), ("all", "All time")):
        out.append(label)
        for k, name in METRIC_NAMES:
            v = data[key][k]
            out.append("  %-30s %s (n=%d%s)" % (name, v["text"], v["n"], ", too few cards" if v["few"] else ""))
        out.append("")
    out.append("Derived from the git history of backlog.md and the archived stories; not a score, not used for sizing.")
    return "\n".join(out)


def metrics_command(root, args):
    days, as_json, i = 30, False, 0
    while i < len(args):
        if args[i] == "--json":
            as_json = True
        elif args[i] == "--days" and i + 1 < len(args) and args[i + 1].isdigit() and int(args[i + 1]) > 0:
            days, i = int(args[i + 1]), i + 1
        else:
            print("usage: board.py metrics [--json] [--days N]")
            return 1
        i += 1
    data = flow_metrics(root, days)
    print(json.dumps(data) if as_json else metrics_text(data))
    return 0


# MARK: web

MODELS = ("opus", "sonnet", "haiku", "inherit")
MODES = ("subagent", "native")
POST_CAP = 64 * 1024
WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
STATIC = {"/app.css": "text/css", "/board.js": "text/javascript", "/setup.js": "text/javascript", "/favicon.svg": "image/svg+xml"}


def events_path(root):
    return os.path.join(root, ".claude", "kanban-events.jsonl")


def add_event(root, text):
    os.makedirs(os.path.join(root, ".claude"), exist_ok=True)
    with open(events_path(root), "a", encoding="utf-8") as f:
        f.write(json.dumps({"at": date.today().isoformat(), "text": text, "read": False}) + "\n")


def common_file(root, name):
    """A file in the git common dir (shared by every worktree, never committed)."""
    out = git(root, "rev-parse", "--git-common-dir")
    if out.returncode:
        raise BoardError("not in a git repository")
    return os.path.join(os.path.realpath(os.path.join(root, out.stdout.strip())), name)


LISTENER_FRESH = 15  # seconds: the band mod beats every 5


def listener_alive(root):
    """True when a Claude Code session with the band mod beat in the last LISTENER_FRESH seconds (kanban-session.json)."""
    try:
        with open(common_file(root, "kanban-session.json"), encoding="utf-8") as f:
            return abs(time.time() - float(json.load(f)["ts"]) / 1000) < LISTENER_FRESH
    except Exception:
        return False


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
def add_card(root, title, words, extra="", event=None):
    """Adds a Backlog card at the bottom, in the /kanban backlog add format; one commit. `extra` is server-written fields after Phase. Returns its title."""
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
        cut = found.start(1)
        tail = re.sub(r" ?\bHOLD:.*?(?:\.(?=\s|$)|$)", "", first[cut:], count=1)
        lines[start] = first[:cut] + tail
        if Card(lines[start]).hold or first[:cut] != lines[start][:cut]:
            raise BoardError("Could not release this card safely; edit backlog.md by hand.")
    if note:
        mine = [i for i in range(start + 1, end) if lines[i].startswith("  Note (you, ")]
        at = mine[-1] if mine else next((i for i in range(start + 1, end) if lines[i].startswith("  Prompt:")), start)
        lines.insert(at + 1, "  Note (you, %s): %s" % (date.today().isoformat(), note))
    save_board(root, "\n".join(lines), "backlog.md: %s %s (web)" % (card.title, "released" if release else "noted"))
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


@board_locked
def move_card(root, title, to, frm=None, reason=None, before=None, approved=None):
    """Moves a Backlog or Blocked card (with its indented lines) in backlog.md and commits that file alone."""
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
        src = {"backlog": "Backlog", "blocked": "Blocked"}.get(frm)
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
        save_board(root, "\n".join(lines), "backlog.md: %s %s (web)" % (title, "approved " + approved if approved else "moved to " + label))
    except BoardError as e:
        raise BoardError("moved in backlog.md, but " + str(e))
    add_event(root, "approved %s on %s" % (approved, title) if approved else '"%s" moved to %s' % (title, label))


@board_locked
def approve_card(root, slug, gate):
    """The user approves the gate a Blocked card waits on: Approved line, card to the top of Backlog; one commit."""
    if gate not in GATES:
        raise BoardError("gate must be one of " + ", ".join(GATES))
    require_clean(root)
    card = find_editable(root, slug, "blocked")[4]
    if not re.search(r"Waits on you: approve %s\b" % gate, card.fields):
        raise BoardError("The board changed; try again.", 409)
    move_card(root, card.title, "backlog-top", "blocked", approved=gate)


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
        unmet = done_missing(root, card, pad) if card and pad is not None else []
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


def check_setup(body):
    """(config to write, tools to install), or BoardError. Every hook reads this file, so everything is checked."""
    if not isinstance(body, dict) or body.get("framework") not in FRAMEWORKS:
        raise BoardError("framework must be one of " + ", ".join(FRAMEWORKS))
    models = body.get("models")
    if not isinstance(models, dict) or set(models) - set(DEFAULTS["models"]):
        raise BoardError("models must be an object of known roles")
    out = {}
    for role, v in models.items():
        if not isinstance(v, dict) or v.get("model") not in MODELS:
            raise BoardError("%s: model must be one of %s" % (role, ", ".join(MODELS)))
        out[role] = {"model": v["model"]}
        if role != "orchestrator":
            if v.get("mode") not in MODES:
                raise BoardError("%s: mode must be subagent or native" % role)
            out[role]["mode"] = v["mode"]
    tools = body.get("tools", [])
    if not isinstance(tools, list) or any(t not in TOOLS for t in tools):
        raise BoardError("tools must be a list of: " + ", ".join(TOOLS))
    release = body.get("release", [])
    if not isinstance(body.get("tests", ""), str) or not isinstance(release, list) or not all(isinstance(r, str) for r in release):
        raise BoardError("tests must be text and release a list of text")
    if not isinstance(body.get("prompt_optimizer", False), bool):
        raise BoardError("prompt_optimizer must be true or false")
    parallel = body.get("parallel", DEFAULTS["parallel"])
    if type(parallel) is not int or not 1 <= parallel <= MAX_PARALLEL:
        raise BoardError("parallel must be a whole number from 1 to %d" % MAX_PARALLEL)
    gates = body.get("gates", [])
    if not isinstance(gates, list) or any(g not in GATES for g in gates):
        raise BoardError("gates must be a list of: " + ", ".join(GATES))
    lists = {}
    for key, known in (("ready", READY_ITEMS), ("done", DONE_ITEMS)):
        if key not in body:
            continue  # absent: the saved value stays (never reset to the defaults)
        given = body[key]
        if not isinstance(given, list) or any(g not in known for g in given):
            raise BoardError("%s must be a list of: %s" % (key, ", ".join(known)))
        lists[key] = [g for g in known if g in given]
    notify_in = body.get("notify", DEFAULTS["notify"])
    if (not isinstance(notify_in, dict) or set(notify_in) - set(DEFAULTS["notify"]) or not isinstance(notify_in.get("desktop", False), bool)
            or not isinstance(notify_in.get("bell", False), bool) or not isinstance(notify_in.get("command", ""), str)):
        raise BoardError("notify must be {desktop: true|false, bell: true|false, command: text}")
    config = {"framework": body["framework"], "graphify": "graphify" in tools, "prompt_optimizer": body.get("prompt_optimizer", False),
              "parallel": parallel, "models": out, "tests": body.get("tests", "").strip(), "release": [r.strip() for r in release if r.strip()],
              "gates": [g for g in GATES if g in gates], **lists,
              "notify": {"desktop": notify_in.get("desktop", False), "bell": notify_in.get("bell", False),
                         "command": notify_in.get("command", "").strip()[:500]}}
    if "release_commands" in body:
        patterns = body["release_commands"]
        if not isinstance(patterns, list) or not all(isinstance(p, str) for p in patterns):
            raise BoardError("release_commands must be a list of text")
        for p in patterns:
            try:
                matches_all = bool(p.strip()) and re.search(p, "")
            except re.error:
                raise BoardError("Not a valid pattern: " + p)
            if not p.strip():
                raise BoardError("Not a valid pattern: " + p)
            if matches_all:
                raise BoardError("This pattern matches every command: " + p)
        config["release_commands"] = patterns
    return config, tools


def write_config(root, chosen):
    """The chosen answers over the file's other keys (release_commands stays)."""
    path = os.path.join(root, ".claude", "kanban.json")
    try:
        with open(path, encoding="utf-8") as f:
            mine = json.load(f)
        mine = mine if isinstance(mine, dict) else {}
    except (OSError, ValueError):
        mine = {}
    mine.update(chosen, version=1)
    write_atomic(path, json.dumps(mine, indent=2) + "\n")
    return mine

# graphify's own page loads vis-network from unpkg, so /graph (only) gets a looser policy
GRAPH_CSP = ("sandbox allow-scripts; default-src 'self'; script-src 'self' 'unsafe-inline' https://unpkg.com; style-src 'self' 'unsafe-inline'; "
             "img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")


def graph_page(root):
    """Path of graphify's graph.html when graphify is installed and has built it, else ''."""
    page = os.path.join(root, "graphify-out", "graph.html")
    return page if shutil.which("graphify") and os.path.isfile(page) else ""


def make_server(root, setup):
    """(server, token). After a setup page finishes, server.exit_code is 0 (saved) or 3 (cancelled)."""
    token = secrets.token_urlsafe(16)
    project = project_name(root)  # once: /api/board is polled every 2 s
    lock = threading.Lock()  # ponytail: one global lock is enough for a single-user local page

    class Handler(BaseHTTPRequestHandler):
        timeout = 10

        def log_message(self, *_):
            pass

        def send(self, code, body, kind="application/json", csp=None):
            data = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode()
            self.send_response(code)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", csp or "default-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(data)

        def authed(self):
            return hmac.compare_digest((self.headers.get("X-Token") or "").encode(), token.encode())

        def handle_any(self, post):
            if self.headers.get("Host") not in ("127.0.0.1:%d" % self.server.server_address[1], "localhost:%d" % self.server.server_address[1]):
                return self.send(403, {"error": "bad host"})
            path = urlparse(self.path).path
            if not post and (path == "/" or path in STATIC):
                name, kind = ("setup.html" if setup else "board.html", "text/html") if path == "/" else (path[1:], STATIC[path])
                with open(os.path.join(WEB, name), "rb") as f:
                    return self.send(200, f.read(), kind)
            if not post and path == "/setup" and not setup:  # the Configuration button: same page, board mode (the page reads the token itself)
                with open(os.path.join(WEB, "setup.html"), "rb") as f:
                    return self.send(200, f.read(), "text/html")
            if not post and path == "/graph" and not setup:
                given = (parse_qs(urlparse(self.path).query).get("token") or [""])[0]
                if not hmac.compare_digest(given.encode(), token.encode()):
                    return self.send(403, {"error": "token required"})
                page = graph_page(root)
                if not page:
                    return self.send(404, {"error": "not found"})
                with open(page, "rb") as f:
                    return self.send(200, f.read(), "text/html", GRAPH_CSP)
            if not path.startswith("/api/"):
                return self.send(404, {"error": "not found"})
            if not self.authed():
                return self.send(403, {"error": "token required"})
            try:
                body = {}
                if post:
                    size = int(self.headers.get("Content-Length") or 0)
                    if size < 0 or size > POST_CAP:
                        return self.send(413, {"error": "body too large"})
                    body = json.loads(self.rfile.read(size) or b"{}")
                with lock:
                    reply = self.route(urlparse(self.path).path, post, body)
                self.send(*reply)
            except BoardError as e:
                self.send(e.code, {"error": str(e)})
            except Exception as e:
                self.send(400, {"error": "bad request: %s" % e})

        def route(self, path, post, body):
            def setup_payload(fresh):
                return {"config": load_config(root), "tools": TOOLS, "frameworks": FRAMEWORKS,
                        "models": MODELS, "modes": MODES, "defaults": DEFAULTS,
                        "project": project, "fresh": fresh,
                        "graphify_available": bool(shutil.which("graphify") or shutil.which("uv") or shutil.which("pipx"))}

            if setup:
                if not post and path == "/api/setup":
                    return 200, setup_payload(not os.path.exists(os.path.join(root, ".claude", "kanban.json")))
                if post and path == "/api/ping":
                    server.last_ping = time.monotonic()
                    return 200, {"ok": True}
                if post and path == "/api/save":
                    chosen, tools = check_setup(body)
                    print(json.dumps(dict(write_config(root, chosen), tools=tools)), flush=True)
                    self.finish_with(0)
                    return 200, {"ok": True}
                if post and path == "/api/cancel":
                    self.finish_with(3)
                    return 200, {"ok": True}
            elif path == "/api/config":
                if not post:
                    return 200, dict(setup_payload(False), board=True)
                chosen, _ = check_setup(body)
                old = load_config(root)
                if chosen["framework"] != old.get("framework"):
                    raise BoardError("Change the framework with /kanban setup (it installs the framework's tools)", 409)
                new_model = chosen["models"].get("orchestrator", {}).get("model")
                if new_model and new_model != "inherit" and new_model != old["models"].get("orchestrator", {}).get("model"):
                    set_session_model(root, new_model)  # first: a malformed settings.json fails the save with nothing written
                saved = write_config(root, chosen)
                return 200, {"ok": True, "config": saved}
            elif not post and path == "/api/board":
                return 200, dict(pane_data(Board(root)), project=project, graph=bool(graph_page(root)),
                                  pickable=any(not c.hold for c in Board(root).cards("Backlog")), listener=listener_alive(root))
            elif not post and path == "/api/digest":
                return 200, digest(root, (parse_qs(urlparse(self.path).query).get("since") or ["0"])[0])
            elif not post and path == "/api/metrics":
                if (parse_qs(urlparse(self.path).query).get("head") or [""])[0] == git(root, "log", "-1", "--format=%H", "--", "backlog.md").stdout.strip() != "":
                    return 200, {"same": True}
                return 200, flow_metrics(root)
            elif not post and path == "/api/card":
                return 200, card_story(root, (parse_qs(urlparse(self.path).query).get("slug") or [""])[0])
            elif post and path == "/api/move":
                said = move_card(root, str(body.get("title", "")), str(body.get("to", "")),
                                 body.get("from") and str(body["from"]), body.get("reason") and str(body["reason"]),
                                 body.get("before") and str(body["before"]))
                return 200, {"ok": True, "message": said} if said else {"ok": True}
            elif post and path == "/api/approve":
                approve_card(root, str(body.get("slug", "")), str(body.get("gate", "")))
                return 200, {"ok": True}
            elif path == "/api/lessons":
                if not post:
                    return 200, lessons_data(root)
                action, id, text = body.get("action"), body.get("id"), body.get("text")
                if action not in ("accept", "reject") or not isinstance(id, str) or not (text is None or isinstance(text, str)):
                    raise BoardError("bad lesson request")
                if action == "accept":
                    lessons_accept(root, id, text)
                else:
                    lessons_reject(root, id)
                add_event(root, "%sed lesson %s" % (action, id) if action == "accept" else "rejected lesson " + id)
                return 200, {"ok": True}
            elif post and path == "/api/edit":
                said = edit_card(root, str(body.get("slug", "")), body["title"] if isinstance(body.get("title"), str) else None,
                                 body["prompt"] if isinstance(body.get("prompt"), str) else None,
                                 body["was"] if isinstance(body.get("was"), str) else None,
                                 body["accept"] if "accept" in body else None)
                new, taken, slug = str(body.get("title") or "").strip(), set(), ""
                for n in INFLIGHT + ("Blocked", "Backlog"):
                    for c in board_cards(root, n):
                        mine = card_slug(c, taken)
                        slug = slug or (mine if new and c.title == new else "")
                reply = {"ok": True}
                if said:
                    reply["message"] = said
                if slug:
                    reply["slug"] = slug
                return 200, reply
            elif post and path == "/api/add":
                return 200, {"ok": True, "title": add_card(root, body.get("title") or "", str(body.get("words") or ""))}
            elif post and path == "/api/followup":
                return 200, {"ok": True, "title": followup_card(root, str(body.get("slug", "")), body.get("kind"), str(body.get("words") or ""))}
            elif post and path == "/api/hold":
                hold_card(root, str(body.get("slug", "")), str(body.get("note") or ""), bool(body.get("release")),
                          body["title"] if isinstance(body.get("title"), str) else None)
                return 200, {"ok": True}
            elif post and path == "/api/remove":
                remove_card(root, str(body.get("slug", "")), str(body.get("from", "")),
                            body["title"] if isinstance(body.get("title"), str) else None)
                return 200, {"ok": True}
            elif post and path in ("/api/pause", "/api/resume"):
                board, now = Board(root), bool(body.get("now"))
                before = board.state
                with contextlib.redirect_stdout(io.StringIO()):
                    code = pause(board, now) if path == "/api/pause" else resume(board, False)
                after = Board(root).state
                if before != after:
                    add_event(root, path[5:] + (" now" if now else ""))
                if code:
                    message = "Can't resume from here: the board needs a repair. Ask Claude to run /kanban resume."
                elif before == after:
                    message = "Already %s." % after
                else:
                    message = {"pausing": "Pausing. Claude finishes the current card, then stops.",
                               "paused": "Paused. Claude stops at its next step.", "running": "Running."}[after]
                return 200, {"ok": not code, "state": after, "message": message}
            elif post and path == "/api/start":
                board = Board(root)
                code = 0
                held = board.inflight_all()
                if held and (len(held) >= board.limit or board.state != "running"):
                    # at the limit, or a paused/pausing board whose cards need Resume first
                    where = ", ".join(dict.fromkeys(sec for _, sec in held))
                    return 200, {"ok": False, "state": board.state,
                                 "message": "A card is in %s: use Resume to continue it." % where}
                if board.state == "paused":
                    with contextlib.redirect_stdout(io.StringIO()):
                        code = resume(board, False)
                    if not code:
                        add_event(root, "resume")
                drop_lead(root)  # nothing is in flight: a lock left by a shipped card owns nothing
                after = Board(root).state
                if code:
                    return 200, {"ok": False, "state": after,
                                 "message": "Can't resume from here: the board needs a repair. Ask Claude to run /kanban resume."}
                add_event(root, "start (the user asked to start the board: run /kanban start)")
                sid, live = add_start(root), listener_alive(root)
                return 200, {"ok": True, "state": after, "start": sid, "listener": live,
                             "message": "Starting: an open Claude Code session in this project is picking up the next card." if live else
                             "No Claude Code session with the board mod is open in this project. Open one (run claude in this folder) and it starts, or run /kanban start there."}
            return 404, {"error": "not found"}

        def finish_with(self, code):
            self.server.exit_code = code
            threading.Thread(target=self.server.shutdown, daemon=True).start()

        def do_GET(self):
            self.handle_any(False)

        def do_POST(self):
            self.handle_any(True)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.exit_code = None  # set by save (0) or cancel (3)
    server.last_ping = time.monotonic()
    return server, token


def pid_file(root):
    return os.path.join(root, ".claude", "kanban-web.pid")


def live_pid(root):
    """The pid of this repo's running board server; ValueError or OSError when there is none."""
    with open(pid_file(root)) as f:
        pid = int(f.read())
    if "board.py" not in subprocess.run(["ps", "-p", str(pid), "-o", "command="], capture_output=True, text=True).stdout:
        raise ValueError("stale pid")
    return pid


def url_file(root):
    return os.path.join(root, ".claude", "kanban-web.url")


def web_url(root, open_browser=False):
    """Prints the running board server's URL and returns 0; returns 1 with no output when none runs.
    open_browser also opens it, unless KANBAN_NO_BROWSER is set."""
    try:
        live_pid(root)
        with open(url_file(root)) as f:
            url = f.read().strip()
    except (OSError, ValueError):
        return 1
    if not url:
        return 1
    print(url, flush=True)
    if open_browser and not os.environ.get("KANBAN_NO_BROWSER"):
        webbrowser.open(url)
    return 0


SETUP_IDLE = 300  # seconds without a ping from the open page


def wait_setup(srv):
    """Block until the setup page saves or cancels (0 or 3), or no ping came for SETUP_IDLE seconds (shut down, 3)."""
    while srv.exit_code is None and time.monotonic() - srv.last_ping <= SETUP_IDLE:
        time.sleep(0.1)
    if srv.exit_code is None:
        srv.exit_code = 3
    srv.shutdown()
    return srv.exit_code


def serve(root, args):
    if args == ["stop"]:
        try:
            pid = live_pid(root)
            os.kill(pid, signal.SIGTERM)
            print("Stopped the web board.")
        except (OSError, ValueError):
            print("No web board is running.")
        for f in (pid_file(root), url_file(root)):
            with contextlib.suppress(OSError):
                os.remove(f)
        return 0
    if args not in ([], ["--setup"]):
        print(__doc__)
        return 64
    setup = bool(args)
    if not setup:
        Board(root)  # no board, no page
        with contextlib.suppress(OSError, ValueError):
            print("A board server is already running (pid %d). Run /kanban web stop first." % live_pid(root), file=sys.stderr)
            return 1
    server, token = make_server(root, setup)
    url = "http://127.0.0.1:%d/?token=%s" % (server.server_address[1], token)
    if not setup:
        os.makedirs(os.path.dirname(pid_file(root)), exist_ok=True)
        with open(pid_file(root), "w") as f:
            f.write(str(os.getpid()))
        fd = os.open(url_file(root), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(url)
        os.chmod(url_file(root), 0o600)
    print(url, flush=True)
    if os.environ.get("KANBAN_NO_BROWSER") != "1":
        webbrowser.open(url)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        if setup:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            return wait_setup(server)
        server.serve_forever()
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        server.server_close()
        if not setup:
            for f in (pid_file(root), url_file(root)):
                with contextlib.suppress(OSError):
                    os.remove(f)
    return 3 if setup else 0


# MARK: tokens

def transcript_usage(path):
    """(model, calls, tokens, contexts) of one transcript; a message id counts once, as it is logged per block."""
    seen, calls, tokens, contexts, model, sends = set(), 0, 0, [], "?", 0
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            message = row.get("message")
            if not isinstance(message, dict):
                continue
            for block in message.get("content") or []:
                sends += isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") == "SendMessage"
            if row.get("type") != "assistant" or "usage" not in message or message.get("id") in seen:
                continue
            seen.add(message.get("id"))
            used = message["usage"]
            context = sum(used.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens",
                                                     "cache_read_input_tokens"))
            calls, tokens, model = calls + 1, tokens + context + (used.get("output_tokens") or 0), message.get("model", model)
            contexts.append(context)
    return model, calls, tokens, contexts, sends


def agent_card(description):
    """The card slug in a dispatch description (`Card <slug>: ...` or `card:<slug>: ...`), else "other"."""
    found = re.match(r"\s*card[ :]\s*([\w.-]+)", description or "", re.I)
    if found:
        return found.group(1).rstrip(":")
    return "intake" if re.match(r"\s*intake\b", description or "", re.I) else "other"


def tokens(path, by_card=False):
    """The lead and its agents, per model. Agents live in <session>/subagents/."""
    def m(n):
        return "%.1fM" % (n / 1e6)
    model, calls, total, contexts, sends = transcript_usage(path)
    contexts.sort()
    median = contexts[len(contexts) // 2] if contexts else 0
    agents, cards, mismatched = {}, {}, 0
    for agent in sorted(glob.glob(os.path.join(path[:-len(".jsonl")], "subagents", "*.jsonl"))):
        a_model, _, a_tokens, _, _ = transcript_usage(agent)
        try:
            with open(agent[:-len(".jsonl")] + ".meta.json", encoding="utf-8") as f:
                meta = json.load(f)
        except (OSError, ValueError):
            meta = {}
        meta = meta if isinstance(meta, dict) else {}
        asked = meta.get("model")
        mismatched += bool(asked) and asked != "inherit" and a_model != "?" and str(asked) not in a_model
        slot = cards.setdefault(agent_card(meta.get("description")), [0, {}])
        slot[0] += 1
        per = slot[1]
        per[a_model] = per.get(a_model, 0) + a_tokens
        count, spent = agents.get(a_model, (0, 0))
        agents[a_model] = (count + 1, spent + a_tokens)
    everything = total + sum(t for _, t in agents.values()) or 1
    print("Session %s" % os.path.basename(path))
    print("lead     %-20s %4d calls  %7s  %3d%%  context median %dk, max %dk, %d SendMessage"
          % (model, calls, m(total), 100 * total // everything, median // 1000,
             (contexts[-1] if contexts else 0) // 1000, sends))
    for a_model, (count, spent) in sorted(agents.items(), key=lambda x: -x[1][1]):
        print("agents   %-20s %4d agents %7s  %3d%%" % (a_model, count, m(spent), 100 * spent // everything))
    print("total    %s" % m(everything))
    print("lead average cached context per turn: %dk" % (sum(contexts) // max(len(contexts), 1) // 1000))
    if by_card:
        for slug, (count, per) in sorted(cards.items(), key=lambda x: -sum(x[1][1].values())):
            spent = sum(per.values())
            print("card %-24s %3d agents  %s  %3d%%" % (slug, count, ", ".join(
                "%s %s" % (k, m(v)) for k, v in sorted(per.items(), key=lambda x: -x[1])), 100 * spent // everything))
        if mismatched:
            print("%d dispatch(es) ran on a different model than requested" % mismatched)


def last_kanban_session(root):
    folder = os.path.expanduser("~/.claude/projects/" + re.sub(r"[^A-Za-z0-9]", "-", root))
    files = []
    for path in glob.glob(os.path.join(folder, "*.jsonl")):
        try:
            if os.path.isfile(path):
                files.append((os.path.getmtime(path), path))
        except OSError:
            pass
    for _, path in sorted(files, reverse=True):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                if re.search(r"<command-name>/(?:[\w.-]+:)?kanban</command-name>", f.read()):
                    return path
        except OSError:
            pass
    raise BoardError("no /kanban session in %s" % folder)


# MARK: selftest

def selftest_pairs(st_repo, st_pad, cap, read, write):
    """The review/tests pair: the step engine and every reader of it accept the two members in either order."""
    ex, gr = ["x", "tests", "rev", "y"], [None, "g", "g", None]
    sat = lambda names: _steps_satisfied(ex, [{"name": n} for n in names], gr)
    assert sat(["x", "tests", "rev", "y"]) == [True] * 4
    assert sat(["x", "rev", "tests", "y"]) == [True] * 4  # both orders
    assert sat(["x", "tests"]) == [True, True, False, False]  # one member: pair and next step unmet
    assert sat(["x", "rev", "y"]) == [True, False, True, False]
    assert sat(["x", "tests", "rev"])[3] is False  # next step still needs its own line
    assert _steps_satisfied(ex, [{"name": n} for n in ["x", "tests", "rev", "y"]]) == [True] * 4  # groups=None as today
    assert steps_next(ex, gr, [{"name": "x"}, {"name": "rev"}]) == "tests"
    assert steps_next(ex, gr, [{"name": "x"}, {"name": "rev"}, {"name": "tests"}]) == "y"
    assert steps_next(ex, gr, [{"name": n} for n in ex]) == ""
    # superpowers, project: the old two-tests log with review in the middle, and the new order, stay valid
    sp = steps_expected("superpowers", "project")
    assert sp[5:9] == ["tests", "requesting-code-review", "receiving-code-review", "tests"], sp
    gsp = steps_groups("superpowers", "project")
    assert gsp[5] == gsp[6] == "review" and gsp[7] is None and gsp[8] is None, gsp
    old = ["brainstorming", "builder-check", "writing-plans", "using-git-worktrees", "subagent-driven-development",
           "tests", "requesting-code-review", "receiving-code-review", "tests", "verification-before-completion"]
    assert all(_steps_satisfied(sp, [{"name": n} for n in old], gsp)[:10])
    swapped = old[:5] + ["requesting-code-review", "tests"] + old[7:]
    assert all(_steps_satisfied(sp, [{"name": n} for n in swapped], gsp)[:10])
    assert _steps_satisfied(sp, [{"name": n} for n in old[:8]], gsp)[8] is False  # second tests needs a line after receiving
    gsk = steps_groups("speckit", "project")
    skx = steps_expected("speckit", "project")
    assert gsk[skx.index("analyze-final")] == "review" and gsk[skx.index("tests")] == "review" and gsk[skx.index("final-review")] is None, gsk
    assert steps_groups("speckit", "small") == [None, None, "review", None, None], steps_groups("speckit", "small")
    assert steps_groups("bmad", "small").count("review") == 2 and steps_groups("none", "small").count("review") == 2
    assert len(steps_groups("bmad", "project")) == len(steps_expected("bmad", "project"))

    # the QA run: a tests line logged after the pair and the step after it, then verification, ships in every framework and size
    for fw in ("superpowers", "speckit", "bmad", "none"):
        for size in ("project", "small"):
            full, grp = steps_expected(fw, size), steps_groups(fw, size)
            vi = max(i for i, n in enumerate(full) if n.startswith("verification"))
            a = grp.index("review")
            b = len(grp) - grp[::-1].index("review")  # the pair is full[a:b]; speckit small has one member
            for order in (full[a:b], full[a:b][::-1]):
                names = full[:a] + order + full[b:vi] + ["tests"] + full[vi:]
                ent = [{"name": n} for n in names]
                assert all(_steps_satisfied(full, ent, grp)), (fw, size, order, _steps_satisfied(full, ent, grp))
                assert steps_next(full, grp, ent) == "", (fw, size, order, steps_next(full, grp, ent))
            # a half-logged pair stays refused
            if b - a == 2:
                half = full[:a] + ["tests"] + full[b:vi] + ["tests"] + full[vi:]
                assert not all(_steps_satisfied(full, [{"name": n} for n in half], grp)), (fw, size, "half pair")

    def note(n, tip):
        return "make test -> 12 passed on " + tip if n in ("tests", "verification", "verification-before-completion") else "ok"

    for fw in ("superpowers", "speckit", "bmad", "none"):
        full, grp = steps_expected(fw, "project"), steps_groups(fw, "project")
        a = grp.index("review")
        b = len(grp) - 1 - grp[::-1].index("review")
        nx = full[b + 1]
        assert b == a + 1, (fw, grp)
        for order in ((full[a], full[b]), (full[b], full[a])):
            d, wt, first, tip = st_repo(fw)
            st_pad(d, full[:a] + list(order), tip)
            code, out = cap(["gate"], d)
            assert code == 0 and "next: %s" % nx in out, (fw, order, code, out)
            assert pane_data(Board(d))["doing"]["next_step"] == nx, (fw, order)
            story = card_story(d, "fx")
            assert story["fields"]["steps_expected"] == full and story["fields"]["steps_groups"] == grp, (fw, story["fields"])
            assert steps_missing(d, "fx") == nx, (fw, order, steps_missing(d, "fx"))
            # the whole log in this order ships
            d, wt, first, tip = st_repo(fw)
            st_pad(d, full[:a] + list(order) + full[b + 1:], tip)
            assert cap(["gate"], d)[0] == 0, (fw, order)
            assert cap(["evidence", "fx", "--tests", "make test", "--result", "12 passed"], d)[0] == 0, (fw, order)
            assert cap(["approval", "fx", "ship"], d)[0] == 0, (fw, order)
        # one member logged: the other is the missing step (stage 8 is past the pair), for gate, evidence and approval ship
        for have, lack in ((full[a], full[b]), (full[b], full[a])):
            d, wt, first, tip = st_repo(fw)
            st_pad(d, full[:a] + [have] + full[b + 1:], tip)
            for argv, want in ((["evidence", "fx", "--tests", "make test", "--result", "12 passed"], 1), (["approval", "fx", "ship"], 2)):
                code, out = cap(argv, d)
                assert code == want and 'cannot ship: missing step "%s"' % lack in out, (fw, have, argv, code, out)
            sp_ = os.path.join(d, "docs/superpowers/scratchpads/fx.md")
            write(read(sp_).replace("## Done", "## Step\n\n8 Verify\n\n## Done", 1), sp_)
            code, out = cap(["gate"], d)
            assert code == 1 and 'Missing step "%s"' % lack in out, (fw, have, code, out)
            assert pane_data(Board(d))["doing"]["next_step"] == lack, (fw, have)
        # the step command: either member first, and the step after the pair is refused until both are in
        for first_m, second_m in ((full[a], full[b]), (full[b], full[a])):
            d, wt, first, tip = st_repo(fw)
            st_pad(d, full[:a], tip)
            for m in (first_m, second_m):
                code, out = cap(["step", "fx", m, "--note", note(m, tip)], d)
                assert code == 0, (fw, m, code, out)
                if m == first_m:
                    code, out = cap(["step", "fx", nx, "--note", "ok"], d)
                    assert code == 1 and 'needs "%s" first' % second_m in out, (fw, first_m, code, out)
            code, out = cap(["step", "fx", nx, "--note", note(nx, tip)], d)
            assert code == 0, (fw, nx, code, out)
        d, wt, first, tip = st_repo(fw)
        st_pad(d, full[:a], tip)
        code, out = cap(["step", "fx", nx, "--note", "ok"], d)
        assert code == 1 and 'needs "%s" first' % full[a] in out, (fw, code, out)

    # the real starting state: scratchpads of cards shipped before this change, old wording and old order
    cards = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "superpowers", "cards")
    for slug, size in (("qa-review-columns", "project"), ("start-pause-toggle", "small"), ("framework-adopt-defaults", "small"),
                       ("web-project-name", "small")):
        path = os.path.join(cards, slug + ".md")
        assert os.path.isfile(path), "the old-card fixture %s is missing" % path
        steps_block = re.search(r"^## Steps\n(.*?)(?=^## )", read(path), re.M | re.S).group(1)
        d, wt, first, tip = st_repo("superpowers", size=size)
        sp_ = os.path.join(d, "docs/superpowers/scratchpads/fx.md")
        fixed = re.sub(r"\bon [0-9a-f]{7,40}\b", "on " + tip, steps_block)
        write(read(sp_).replace("## Done", "## Steps\n" + fixed + "\n## Done", 1), sp_)
        assert steps_missing(d, "fx") is None, (slug, steps_missing(d, "fx"))
        for argv in (["gate"], ["evidence", "fx", "--tests", "make test", "--result", "12 passed"], ["approval", "fx", "ship"], ["verify"]):
            code, out = cap(argv, d)
            assert "issing step" not in out and code == 0, (slug, argv, code, out)


def selftest_parallel_setting():
    """The parallel setting: default 1, max 4, checked on save, read by Board.limit, shown on the setup page."""
    assert DEFAULTS["parallel"] == 1 and MAX_PARALLEL == 4
    base = {"framework": "none", "models": json.loads(json.dumps(DEFAULTS["models"]))}
    assert check_setup(base)[0]["parallel"] == 1, "missing key saves the default"
    for ok in (1, 2, 4):
        assert check_setup({**base, "parallel": ok})[0]["parallel"] == ok
    for bad in (0, 5, "2", True, 1.5):
        try:
            check_setup({**base, "parallel": bad})
            assert False, bad
        except BoardError as e:
            assert str(e).startswith("parallel"), e
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(SKELETON)
        assert load_config(d)["parallel"] == 1 and Board(d).limit == 1, "no config file reads 1"
        os.makedirs(os.path.join(d, ".claude"))
        cfg = os.path.join(d, ".claude", "kanban.json")
        with open(cfg, "w", encoding="utf-8") as f:
            f.write('{"framework": "bmad"}')
        assert load_config(d)["parallel"] == 1 and Board(d).limit == 1, "old file without the key reads 1"
        with open(cfg, "w", encoding="utf-8") as f:
            f.write('{"parallel": 2}')
        assert Board(d).limit == 2
        with open(cfg, "w", encoding="utf-8") as f:
            f.write('{"parallel": 9}')
        assert Board(d).limit == 1, "a hand-edited bad value falls back to 1"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    web = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
    js = open(os.path.join(web, "setup.js"), encoding="utf-8").read()
    html = open(os.path.join(web, "setup.html"), encoding="utf-8").read()
    assert "parallel" in js and "innerHTML" not in js and 'id="parallel"' in html and 'max="4"' in html
    assert re.search(r'ERR_FIELDS = \[[^\]]*"parallel"', js), "clearErrors must clear the parallel error"


def _race(root, slug, tag, n=20):
    """Module-level so a child process can run it: n notes on one held card, each a read-modify-write-commit."""
    for i in range(n):
        hold_card(root, slug, note="%s-%d" % (tag, i))


def _hold_lock(root, ready, secs):
    with board_lock(root):
        open(ready, "w").close()
        time.sleep(secs)


def selftest_board_lock():
    """Two processes write the board at once: no lost update, one commit per write; a busy lock times out."""
    import multiprocessing
    ctx = multiprocessing.get_context("fork")
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        git(d, "init", "-q", "-b", "main")
        for a in (["config", "user.email", "t@example.com"], ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
            git(d, *a)
        cards = "".join('- **Card %s** (asked 2026-01-01) \u2014 user: "x". Size: small. HOLD: wait.\n  Prompt: P.\n\n' % t for t in "AB")
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n" + cards + "## Blocked\n\n## Shipped\n\n")
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        before = int(git(d, "rev-list", "--count", "HEAD").stdout)
        procs = [ctx.Process(target=_race, args=(d, "card-%s" % t.lower(), t.lower())) for t in "AB"]
        for p in procs:
            p.start()
        for p in procs:
            p.join(120)
        assert [p.exitcode for p in procs] == [0, 0], [p.exitcode for p in procs]
        with open(os.path.join(d, "backlog.md"), encoding="utf-8") as f:
            text = f.read()
        for t in "ab":
            for i in range(20):
                assert re.search(r"^  Note \(you, [\d-]+\): %s-%d$" % (t, i), text, re.M), "lost update %s-%d" % (t, i)
        Board(d)
        assert int(git(d, "rev-list", "--count", "HEAD").stdout) - before == 40, "one commit per write"
        assert git(d, "status", "--porcelain", "--", "backlog.md").stdout == "", "backlog.md committed"
        ready = os.path.join(d, "ready")
        holder = ctx.Process(target=_hold_lock, args=(d, ready, 3))
        holder.start()
        for _ in range(100):
            if os.path.exists(ready):
                break
            time.sleep(0.05)
        try:
            with board_lock(d, timeout=0.5):
                assert False, "lock was free"
        except BoardError as e:
            assert "board lock busy (held by" in str(e) and str(holder.pid) in str(e), e
        holder.terminate()
        holder.join(10)
        # ship wait: a live pid in kanban-shipping earns the long wait and the message; a dead pid or none is stale
        ship = common_file(d, "kanban-shipping")
        assert shipping_title(ship) == ""
        write_shipping(d, "Card A")
        assert open(ship).read() == "%d\tCard A" % os.getpid() and shipping_title(ship) == "Card A"
        dead = subprocess.Popen([sys.executable, "-c", "pass"])
        dead.wait()
        with open(ship, "w") as f:
            f.write("%d\tCard A" % dead.pid)
        assert shipping_title(ship) == "", "dead pid is stale"
        with open(ship, "w") as f:
            f.write("garbage")
        assert shipping_title(ship) == ""
        global BOARD_LOCK_WAIT, SHIP_LOCK_WAIT
        saved = BOARD_LOCK_WAIT, SHIP_LOCK_WAIT
        BOARD_LOCK_WAIT, SHIP_LOCK_WAIT = 0.3, 1.2
        try:
            for pid, long_wait in ((os.getpid(), True), (dead.pid, False)):
                with open(ship, "w") as f:
                    f.write("%d\tCard A" % pid)
                holder = ctx.Process(target=_hold_lock, args=(d, ready + "2", 3))
                holder.start()
                while not os.path.exists(ready + "2"):
                    time.sleep(0.05)
                os.remove(ready + "2")
                out, t0 = io.StringIO(), time.time()
                try:
                    with contextlib.redirect_stdout(out):
                        with board_lock(d):
                            assert False, "lock was free"
                except BoardError:
                    pass
                took = time.time() - t0
                assert (took >= 1.1 and "waiting: Card A is shipping" in out.getvalue()) if long_wait else (took < 1.0 and not out.getvalue()), (long_wait, took, out.getvalue())
                holder.terminate()
                holder.join(10)
        finally:
            BOARD_LOCK_WAIT, SHIP_LOCK_WAIT = saved
            os.remove(ship)
        # pick decides under the lock: a stale "pausing" read must not pause a board that is running now
        with open(os.path.join(d, "backlog.md"), encoding="utf-8") as f:
            running = f.read()
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(running.replace("Board: running", 'Board: pausing (2026-01-01) \u2014 after "Gone"', 1))
        stale = Board(d)
        assert stale.state == "pausing"
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(running)
        with contextlib.redirect_stdout(io.StringIO()):
            pick(stale)
        assert "Board: running" in open(os.path.join(d, "backlog.md"), encoding="utf-8").read(), "pick paused a running board"
        with board_lock(d):
            with board_lock(d):
                pass
    finally:
        shutil.rmtree(d, ignore_errors=True)


def selftest_parallel_claims():
    """Each in-flight card has its own lead claim in kanban-lead.d/<slug>; a legacy kanban-lead file still counts."""
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        cards = "".join('- **Card %s** (asked 2026-01-01) \u2014 user: "x". Size: small.\n\n' % t for t in "AB")
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# Project\n\nBoard: running\n\n## Doing\n\n" + cards + "## Backlog\n\n## Shipped\n\n")
        board = Board(d)
        write_lead(d, "Card A", "s1")
        write_lead(d, "Card B", "s2")
        assert set(read_leads(d)) == {"card-a", "card-b"}, read_leads(d)
        assert read_leads(d)["card-a"] == {"card": "Card A", "session": "s1"}
        assert lead_reason(d, board, {"session_id": "s1"}, "card-a") is None
        denied = lead_reason(d, board, {"session_id": "s1"}, "card-b")
        assert denied and "owns the in-flight card" in denied, denied
        assert lead_reason(d, board, {"session_id": "s2"}, "card-b") is None
        drop_lead(d, "card-a")
        assert set(read_leads(d)) == {"card-b"}
        drop_lead(d)
        assert read_leads(d) == {}
        # a legacy single-file claim is the claim of the first in-flight card; the next write_lead removes it
        legacy = os.path.join(d, ".claude", "kanban-lead")
        with open(legacy, "w", encoding="utf-8") as f:
            f.write('{"card": "Card A", "session": "old"}')
        assert read_leads(d)["card-a"]["session"] == "old", read_leads(d)
        assert lead_reason(d, board, {"session_id": "other"}) is not None, "the legacy claim still denies"
        assert lead_reason(d, board, {"session_id": "old"}) is None
        write_lead(d, "Card A", "s9")
        assert not os.path.exists(legacy), "write_lead for the card the legacy file names deletes it"
        assert read_leads(d) == {"card-a": {"card": "Card A", "session": "s9"}}, read_leads(d)
        with open(legacy, "w", encoding="utf-8") as f:
            f.write("not json")
        assert read_leads(d) == {"card-a": {"card": "Card A", "session": "s9"}}, "a garbled legacy file is ignored"
        drop_lead(d)
        assert not os.path.exists(legacy) and read_leads(d) == {}, "drop_lead() with no slug drops everything"
        # N=2: a legacy claim is mapped by its card title, and only the write/drop of that card deletes it
        with open(legacy, "w", encoding="utf-8") as f:
            f.write('{"card": "Card B", "session": "old"}')
        assert list(read_leads(d)) == ["card-b"] and read_leads(d)["card-b"]["session"] == "old", read_leads(d)
        assert lead_reason(d, board, {"session_id": "s1"}, "card-b") is not None
        assert lead_reason(d, board, {"session_id": "s1"}, "card-a") is None
        write_lead(d, "Card A", "s1")
        assert os.path.exists(legacy), "writing card A's claim keeps the legacy file that names card B"
        drop_lead(d, "card-a")
        assert os.path.exists(legacy), "dropping card A keeps it too"
        drop_lead(d, "card-b")
        assert not os.path.exists(legacy), "dropping card B removes the legacy claim that names it"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    # claims are keyed by card_slug (the scratchpad stem), as step, move and archive key a card
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        git(d, "init", "-q", "-b", "main")
        for a in (["config", "user.email", "t@example.com"], ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
            git(d, *a)
        pads = os.path.join(d, "docs", "superpowers", "scratchpads")
        os.makedirs(pads)
        cards = "".join('- **Title %s words** (asked 2026-01-01) \u2014 user: "x". Size: small. Scratchpad: `docs/superpowers/scratchpads/stem-%s.md`.\n\n' % (t, t) for t in "AB")
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# Project\n\nBoard: running\n\n## Doing\n\n" + cards + "## Backlog\n\n## Shipped\n\n")
        for t in "AB":
            with open(os.path.join(pads, "stem-%s.md" % t), "w", encoding="utf-8") as f:
                f.write("# Scratchpad: Title %s words\n" % t)
        board = Board(d)
        write_lead(d, "Title A words", "s1")
        write_lead(d, "Title B words", "s2")
        assert sorted(os.listdir(os.path.join(d, ".claude", "kanban-lead.d"))) == ["stem-A", "stem-B"]
        denied = lead_reason(d, board, {"session_id": "s1"}, "stem-B")
        assert denied and "owns the in-flight card" in denied, denied
        assert lead_reason(d, board, {"session_id": "s2"}, "stem-B") is None
        drop_lead(d, "stem-A")
        assert sorted(os.listdir(os.path.join(d, ".claude", "kanban-lead.d"))) == ["stem-B"]
        # archive drops the claim of the card that left flight
        board_text = open(os.path.join(d, "backlog.md"), encoding="utf-8").read()
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        shipped = board_text.replace("## Doing\n\n" + cards, "## Doing\n\n").replace("## Shipped\n\n", "## Shipped\n\n" + cards.split("\n\n")[1] + "\n\n")
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(shipped)
        write_lead(d, "Title B words", "s2")
        assert os.path.exists(os.path.join(d, ".claude", "kanban-lead.d", "stem-B"))
        with contextlib.redirect_stdout(io.StringIO()):
            archive(d, "stem-B")
        assert os.path.exists(os.path.join(d, "docs", "superpowers", "cards", "stem-B.md")), "the card was archived"
        assert not os.path.exists(os.path.join(d, ".claude", "kanban-lead.d", "stem-B")), "archive drops the claim"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def selftest_parallel_hook():
    """Card identity of a call: the card:<slug> prefix, or a Bash cwd inside .claude/worktrees/<slug>; one card needs neither."""
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        pads = os.path.join(d, "docs", "superpowers", "scratchpads")
        os.makedirs(pads)

        def card(t, slug):
            return '- **Card %s** (asked 2026-01-01) \u2014 user: "x". Size: small. Scratchpad: `docs/superpowers/scratchpads/%s.md`.\n\n' % (t, slug)

        def setup(doing, blocked="", pad_for=None):
            with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
                f.write("# Project\n\nBoard: running\n\n## Doing\n\n" + doing + "## Backlog\n\n## Blocked\n\n" + blocked + "## Shipped\n\n")
            for name in os.listdir(pads):
                os.remove(os.path.join(pads, name))
            for slug in pad_for or []:
                with open(os.path.join(pads, slug + ".md"), "w", encoding="utf-8") as f:
                    f.write("# Scratchpad\n")
            drop_lead(d)

        def agent(desc, sid="s1"):
            return {"session_id": sid, "tool_input": {"description": desc}}

        def bash(cwd, sid="s1", cmd="ls"):
            return {"session_id": sid, "cwd": cwd, "tool_input": {"command": cmd}}

        def reason(call):
            out = hook(d, call)
            return out["hookSpecificOutput"].get("permissionDecisionReason") if out and "permissionDecision" in out["hookSpecificOutput"] else None

        # two cards in flight
        setup(card("A", "card-a") + card("B", "card-b"), pad_for=["card-a", "card-b"])
        assert reason(agent("card:card-a: implement")) is None
        r = reason(agent("implement"))
        assert r and "name the card: card:" in r and "card-a" in r and "card-b" in r, r
        assert reason(agent("other: tidy")) is None and reason(agent("intake: optimize")) is None
        assert reason(agent("card:card-b: x", "s2")) is None
        assert "owns the in-flight card" in reason(agent("card:card-b: x", "s1")), "A's session under B"
        assert reason(agent("card:card-a: x", "s2")) and "Card A" in reason(agent("card:card-a: x", "s2"))
        assert reason(agent("card:nobody: x")) and "name the card" in reason(agent("card:nobody: x"))
        for tool in ("SendMessage", "Workflow"):
            call = {"session_id": "s1", "tool_name": tool, "tool_input": {"message": "go", "description": "implement"}}
            assert "name the card" in reason(call), tool
        tree_b = os.path.join(d, ".claude", "worktrees", "card-b")
        tree_a = os.path.join(d, ".claude", "worktrees", "card-a")
        assert "Card B" in reason(bash(tree_b, "s1")), "Bash in card-b's worktree uses B's claim"
        assert reason(bash(os.path.join(tree_b, "src"), "s2")) is None
        assert reason(bash(tree_a, "s1")) is None
        assert reason(bash(d, "s1")) is None and reason({"session_id": "s1", "tool_input": {"command": "ls"}}) is None, "no cwd: as before"
        s = {"session_id": "s1", "tool_input": {"description": "card:card-a: x", "message": "m"}}
        assert reason(s) is None
        two = {"session_id": "s1", "tool_name": "SendMessage", "tool_input": {"message": "card:card-a: x", "summary": "card:card-b: y"}}
        assert "names two cards: card-a, card-b" in reason(two), reason(two)
        assert reason(bash(tree_a, "s2", "python3 skills/kanban/board.py resume")) is None, "board.py is never claim-checked"
        assert "owns the in-flight card" in reason(bash(tree_a, "s2", "git status")), "N>=2: s2 in A's worktree is checked against A's claim"
        # a cwd never names a dispatch's card
        assert "name the card" in reason({"session_id": "s1", "cwd": tree_a, "tool_input": {"description": "implement"}})

        # a/a-2: exact slug match
        setup(card("A", "card-a") + card("A2", "card-a-2"), pad_for=["card-a", "card-a-2"])
        assert reason(agent("card:card-a-2: x", "s3")) is None
        assert sorted(read_leads(d)) == ["card-a-2"], read_leads(d)
        assert reason(agent("card:card-a: x", "s3")) is None and sorted(read_leads(d)) == ["card-a", "card-a-2"]
        assert "owns" in reason(agent("card:card-a-2: x", "s4")) and "owns" not in (reason(agent("card:card-a: x", "s3")) or "")

        # one card lacking its scratchpad stops only that card
        setup(card("A", "card-a") + card("B", "card-b"), pad_for=["card-a"])
        assert reason(agent("card:card-a: x")) is None
        r = reason(agent("card:card-b: x"))
        assert r and "without a scratchpad" in r and "Card B" in r, r
        assert Board(d).pad_reason("card-a") == "" and "Card B" in Board(d).pad_reason("card-b") and "Card B" in Board(d).pad_reason()

        # one card Blocked: its slug is not in flight, so only calls naming it fall back to the count rule
        setup(card("A", "card-a") + card("B", "card-b"), blocked=card("C", "card-c"), pad_for=["card-a", "card-b", "card-c"])
        assert reason(agent("card:card-a: x")) is None and reason(agent("card:card-b: x", "s2")) is None
        assert "name the card" in reason(agent("card:card-c: x"))

        # N=1: Bash is never claim-checked, even from inside the worktree
        setup(card("A", "card-a"), pad_for=["card-a"])
        assert reason(agent("card:card-a: x", "s1")) is None
        tree_a = os.path.join(d, ".claude", "worktrees", "card-a")
        assert reason(bash(tree_a, "s2", "git status")) is None
        assert reason(bash(tree_a, "s2", "python3 skills/kanban/board.py resume")) is None
        assert "owns the in-flight card" in reason(agent("card:card-a: x", "s2")), "N=2 and N=1: the dispatch is still refused"
        # a slug with a dot
        setup(card("V", "v1.2-fix") + card("B", "card-b"), pad_for=["v1.2-fix", "card-b"])
        assert reason(agent("card:v1.2-fix: x")) is None and sorted(read_leads(d)) == ["v1.2-fix"]

        # one card in flight: no prefix needed, same text as before
        setup(card("A", "card-a"), pad_for=["card-a"])
        assert reason(agent("implement")) is None and reason(agent("card:card-a: implement")) is None
        assert "owns the in-flight card" in reason(agent("implement", "s9"))
        setup(card("A", "card-a"))
        r = reason(agent("implement"))
        assert r and "is in Doing without a scratchpad" in r and "name the card" not in r, r

        # gate: no slug lists every card, a slug only that card
        setup(card("A", "card-a") + card("B", "card-b"), pad_for=["card-a"])
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(["gate"], d)
        assert code == 1 and "card-a: Go on." in out.getvalue() and "card-b:" in out.getvalue() and "Card B" in out.getvalue(), out.getvalue()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(["gate", "card-a"], d)
        assert code == 0 and "Go on." in out.getvalue() and "Card B" not in out.getvalue() and "card-b" not in out.getvalue(), out.getvalue()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(["gate", "card-b"], d)
        assert code == 1 and "Card B" in out.getvalue() and "Go on." not in out.getvalue(), out.getvalue()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(["gate", "nobody"], d)
        assert code == 1 and "no card in flight with the slug nobody (in flight: card-a, card-b)" in out.getvalue(), out.getvalue()

        # step_brief carries slug, worktree, branch and the prefix
        setup(card("A", "card-a"), pad_for=["card-a"])
        text = step_brief(d, "card-a", "plan")
        assert "card:card-a:" in text and os.path.join(d, ".claude", "worktrees", "card-a") in text and "Branch:" in text, text
    finally:
        shutil.rmtree(d, ignore_errors=True)


def selftest_parallel_pause():
    """pause, pause now, verify and resume with N cards: a list of cards in the Board line, per-card resume, per-card verify."""
    import io, contextlib, shutil
    dirs = []

    def repo(n, doing):
        d = os.path.realpath(tempfile.mkdtemp())
        dirs.append(d)
        git(d, "init", "-q", "-b", "main")
        git(d, "config", "user.email", "t@example.com")
        git(d, "config", "user.name", "t")
        git(d, "config", "commit.gpgsign", "false")
        pad = "# Scratchpad\n\n" + "\n\n".join("## %s\n%s" % (h, "Task 3" if h == "Next action" else "none") for h in HEADINGS) + "\n"
        cards = "".join('- **%s** (asked 2026-01-01) \u2014 user: "x". Size: small. Scratchpad: `docs/superpowers/scratchpads/%s.md`.\n' % (t, t.lower().replace(" ", "-"))
                        for t in doing)
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# P\n\nBoard: running\n\n## Doing\n\n%s\n## Backlog\n\n## Blocked\n\n## Shipped\n" % cards)
        os.makedirs(os.path.join(d, ".claude"))
        with open(os.path.join(d, ".claude", "kanban.json"), "w", encoding="utf-8") as f:
            json.dump({"parallel": n}, f)
        os.makedirs(os.path.join(d, "docs/superpowers/scratchpads"))
        for t in doing:
            with open(os.path.join(d, "docs/superpowers/scratchpads/%s.md" % t.lower().replace(" ", "-")), "w", encoding="utf-8") as f:
                f.write(pad)
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        return d

    def cap(args, r):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(list(args), r)
        return code, out.getvalue()

    def denied(d, slug, sid="s1"):
        out = hook(d, {"session_id": sid, "tool_input": {"description": "card:%s: x" % slug}})
        return bool(out and out["hookSpecificOutput"].get("permissionDecision") == "deny")

    try:
        # N=1: texts as before
        d = repo(1, ["Card A"])
        assert cap(["pause"], d) == (0, 'Pausing after "Card A". No new card starts.\n')
        assert 'Board: pausing' in open(os.path.join(d, "backlog.md"), encoding="utf-8").read() and 'after "Card A"' in Board(d).line
        assert Board(d).paused_cards == ["Card A"] and Board(d).last_card == "Card A"
        assert cap(["pause"], d) == (0, 'Already pausing after "Card A".\n')
        assert cap(["resume"], d) == (0, 'Running. Resume "Card A" from docs/superpowers/scratchpads/card-a.md.\n') and Board(d).state == "running"
        assert cap(["pause", "now"], d) == (0, 'Paused. "Card A" is in Doing: follow "Pause now" in SKILL.md.\n')
        assert cap(["verify"], d) == (0, "Nothing would be lost.\n")
        assert cap(["resume", "card-a"], d)[0] == 0 and Board(d).state == "running", "resume <slug> at N=1 resumes the card"
        d = repo(1, [])
        assert cap(["pause"], d) == (0, "Paused.\n") and cap(["pause"], d) == (0, "Already paused since %s.\n" % date.today().isoformat())
        assert cap(["resume"], d) == (0, "Running.\n") and cap(["resume"], d) == (0, "Already running.\n")

        # old-form line parses; empty Doing + pausing line ends at once
        d = repo(2, [])
        b = Board(d)
        b.set('pausing (2026-01-01) \u2014 after "X"', "t")
        assert Board(d).paused_cards == ["X"] and Board(d).pausing_over() and "no longer in flight" in Board(d).stop_reason()
        assert cap(["pick"], d)[0] == 1 and Board(d).state == "paused", "stale pausing line: paused at once"

        # N=2, two cards
        d = repo(2, ["Card A", "Card B"])
        code, out = cap(["pause"], d)
        assert code == 0 and out == 'Pausing after "Card A", "Card B". No new card starts.\n', out
        assert Board(d).paused_cards == ["Card A", "Card B"] and 'after in-flight cards: "Card A", "Card B"' in Board(d).line
        assert Board(d).stop_reason() == "" and cap(["pause"], d)[1].startswith("Already pausing")
        assert not git(d, "status", "--porcelain").stdout.strip(), "the line is committed"
        # A leaves Doing: still pausing; B leaves: over
        full = open(os.path.join(d, "backlog.md"), encoding="utf-8").read()
        line_a = next(l for l in full.split("\n") if l.startswith("- **Card A**"))
        line_b = next(l for l in full.split("\n") if l.startswith("- **Card B**"))
        write_text = lambda t: open(os.path.join(d, "backlog.md"), "w", encoding="utf-8").write(t)
        write_text(full.replace(line_a + "\n", ""))
        assert Board(d).state == "pausing" and not Board(d).pausing_over() and Board(d).stop_reason() == "", "B is still in flight"
        write_text(full.replace(line_a + "\n", "").replace(line_b + "\n", ""))
        assert Board(d).pausing_over() and "no longer in flight" in Board(d).stop_reason()
        # Blocked on A: B's claim and the pause state are untouched
        write_text(full.replace(line_a + "\n", "").replace("## Blocked\n", "## Blocked\n\n" + line_a + "\n"))
        write_lead(d, "Card B", "sb")
        assert Board(d).state == "pausing" and Board(d).paused_cards == ["Card A", "Card B"] and sorted(read_leads(d)) == ["card-b"]
        write_text(full)
        drop_lead(d)
        assert cap(["resume"], d)[1].startswith("Running. Resume \"Card A\"") and Board(d).state == "running", "resume clears pausing"

        # pause now: every card denied, resume card-a lets only A go
        assert cap(["pause", "now"], d)[1] == ('Paused. "Card A" is in Doing: follow "Pause now" in SKILL.md.'
                                               ' "Card B" is in Doing: follow "Pause now" in SKILL.md.\n')
        assert denied(d, "card-a") and denied(d, "card-b")
        assert cap(["pause", "now"], d)[1].startswith("Already paused")
        code, out = cap(["verify"], d)
        assert code == 0 and out.count("\n") == 2 and out.startswith("card-a: claim no, worktree none, branch none, scratchpad docs/superpowers/scratchpads/card-a.md"), out
        code, out = cap(["resume", "card-a"], d)
        assert code == 0 and 'Resume "Card A"' in out and 'Still paused: "Card B"' in out, out
        assert Board(d).state == "paused" and Board(d).paused_cards == ["Card B"] and 'cards: "Card B"' in Board(d).line
        assert not denied(d, "card-a") and denied(d, "card-b") and "paused" in Board(d).stop_reason("card-b") and Board(d).stop_reason("card-a") == ""
        assert cap(["pick"], d)[0] == 1, "no pick while any card is paused"
        line_before = Board(d).line
        code, out = cap(["pause"], d)
        assert code == 0 and out.startswith("Already paused") and "Card B" in out and Board(d).line == line_before, out
        assert Board(d).state == "paused" and denied(d, "card-b"), "a plain pause must not un-pause the cards still held"
        push = lambda slug: hook(d, {"session_id": "s1", "cwd": os.path.join(d, ".claude", "worktrees", slug),
                                     "tool_input": {"command": "git push", "description": "card:%s: push" % slug}})
        assert push("card-a") is None, "a resumed card's push passes while another stays paused"
        assert push("card-b")["hookSpecificOutput"].get("permissionDecision") == "deny"
        assert cap(["resume", "nobody"], d)[0] == 1 and Board(d).paused_cards == ["Card B"]
        code, out = cap(["gate", "card-a"], d)
        assert code == 0 and "Go on." in out, out
        assert cap(["gate", "card-b"], d)[0] == 1
        code, out = cap(["resume", "card-b"], d)
        assert code == 0 and Board(d).state == "running" and not denied(d, "card-b") and "Still" not in out, out
        # a second full pause after a partial one covers every card
        cap(["pause", "now"], d)
        cap(["resume", "card-a"], d)
        assert cap(["pause", "now"], d)[1].startswith("Paused.") and Board(d).paused_cards == []
        assert denied(d, "card-a") and denied(d, "card-b")
        # verify: a missing worktree is named on that card's line only
        write_text(open(os.path.join(d, "backlog.md"), encoding="utf-8").read().replace(
            "Scratchpad: `docs/superpowers/scratchpads/card-b.md`.", "Scratchpad: `docs/superpowers/scratchpads/card-b.md`. Branch: gone."))
        out = cap(["verify"], d)[1].split("\n")
        assert "worktree none" in out[0] and "worktree missing, branch gone" in out[1], out
        assert cap(["resume"], d)[0] in (0, 1)
    finally:
        for d in dirs:
            shutil.rmtree(d, ignore_errors=True)


def selftest_parallel_pick():
    """pick fills up to N in-flight cards under the board lock; the S2 refusal applies only above N."""
    import io, contextlib, shutil, subprocess
    dirs = []

    def card(title, slug):
        return ('- **%s** (asked 2026-01-01) — user: "x". Size: small. Scratchpad: `docs/superpowers/scratchpads/%s.md`.\n' % (title, slug))

    def repo(n, doing=(), backlog=(), pads=None):
        d = os.path.realpath(tempfile.mkdtemp())
        dirs.append(d)
        git(d, "init", "-q", "-b", "main")
        git(d, "config", "user.email", "t@example.com")
        git(d, "config", "user.name", "t")
        git(d, "config", "commit.gpgsign", "false")
        text = "# P\n\nBoard: running\n\n## Doing\n\n%s\n## Backlog\n\n%s\n## Blocked\n\n## Shipped\n" % (
            "".join(card(t, t.lower()) for t in doing), "".join(card(t, t.lower()) for t in backlog))
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(text)
        os.makedirs(os.path.join(d, ".claude"))
        with open(os.path.join(d, ".claude", "kanban.json"), "w", encoding="utf-8") as f:
            json.dump({"parallel": n}, f)
        for name, body in (pads or {}).items():
            os.makedirs(os.path.join(d, "docs/superpowers/scratchpads"), exist_ok=True)
            with open(os.path.join(d, "docs/superpowers/scratchpads/%s.md" % name), "w", encoding="utf-8") as f:
                f.write(body)
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        return d

    def cap(args, r):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(list(args), r)
        return code, out.getvalue()

    def titles(d, sec):
        return [c.title for c in Board(d).cards(sec)]

    try:
        # N=1: the first pick takes the head and prints today's line; the second prints the card in flight
        d = repo(1, backlog=("A", "B"))
        assert cap(["pick"], d) == (0, 'Next: "A"\n')
        assert titles(d, "Doing") == ["A"] and titles(d, "Backlog") == ["B"]
        assert cap(["pick"], d) == (0, 'Doing: "A"\n') and titles(d, "Backlog") == ["B"]
        assert not git(d, "status", "--porcelain").stdout.strip(), "the pick is committed"
        # N=2, 3 in Backlog
        d = repo(2, backlog=("A", "B", "C"))
        assert cap(["pick"], d) == (0, 'Next: "A"\nNext: "B"\n')
        assert titles(d, "Doing") == ["B", "A"] or titles(d, "Doing") == ["A", "B"]
        assert titles(d, "Backlog") == ["C"]
        assert cap(["pick"], d) == (0, 'Doing: "%s"\nDoing: "%s"\n' % tuple(titles(d, "Doing")))
        assert titles(d, "Backlog") == ["C"]
        # N=2 with one in flight: exactly one more
        d = repo(2, doing=("A",), backlog=("B", "C"))
        assert cap(["pick"], d) == (0, 'Next: "B"\n') and sorted(titles(d, "Doing")) == ["A", "B"] and titles(d, "Backlog") == ["C"]
        # a head Blocked in its scratchpad is skipped; HOLD too
        d = repo(1, backlog=("A", "B"), pads={"a": "# a\n\n## Step\n\nblocked: waits on you\n\n## Ledger\n"})
        assert cap(["pick"], d) == (0, 'Next: "B"\nskipped "A": its scratchpad says blocked\n') and titles(d, "Backlog") == ["A"]
        d = repo(1, backlog=("A", "B"), pads={"a": "# a\n\n## Blocked\n\nold note\n\n## Step\n\nbuild\n"})
        assert cap(["pick"], d) == (0, 'Next: "A"\n'), "a stale Blocked section is not the marker"
        d = repo(2, backlog=("A",), pads={"a": "# a\n\n## Step\n\nblocked on a credential\n"})
        assert cap(["pick"], d) == (1, 'skipped "A": its scratchpad says blocked\nNothing to pick: Backlog is empty or on HOLD.\n')
        d = repo(1, backlog=("A",), pads={"a": "# a\n\n## Step\n\nblocked\n"})
        with open(os.path.join(d, "backlog.md"), encoding="utf-8") as f:
            text = f.read().replace("a.md`.\n", "a.md`.\n  Approved (you, 2026-11-28): spec\n", 1)
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(text)
        git(d, "commit", "-qam", "approved")
        assert cap(["pick"], d) == (0, 'Next: "A"\n'), "an approved card is picked despite the note"
        # a failed commit puts backlog.md back
        d = repo(1, backlog=("A",))
        before = open(os.path.join(d, "backlog.md"), "rb").read()
        os.makedirs(os.path.join(d, ".git", "hooks"), exist_ok=True)
        hook = os.path.join(d, ".git", "hooks", "pre-commit")
        with open(hook, "w") as f:
            f.write("#!/bin/sh\nexit 1\n")
        os.chmod(hook, 0o755)
        try:
            cap(["pick"], d)
            failed = False
        except BoardError:
            failed = True
        assert failed and open(os.path.join(d, "backlog.md"), "rb").read() == before, "pick restored backlog.md"
        # pausing: nothing new is picked
        d = repo(2, doing=("A",), backlog=("B",))
        with open(os.path.join(d, "backlog.md"), encoding="utf-8") as f:
            text = f.read().replace("Board: running", 'Board: pausing (2026-01-01) — after "A"')
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(text)
        assert cap(["pick"], d) == (0, 'Doing: "A"\n') and titles(d, "Backlog") == ["B"]
        # two processes pick at once, N=2, 2 cards: each taken once
        d = repo(2, backlog=("A", "B"))
        script = os.path.abspath(__file__)
        procs = [subprocess.Popen([sys.executable, script, "pick"], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                 for _ in range(2)]
        outs = [p.communicate(timeout=60)[0] for p in procs]
        lines = [l for o in outs for l in o.splitlines() if l.startswith("Next:")]
        assert sorted(lines) == ['Next: "A"', 'Next: "B"'], outs
        assert sorted(titles(d, "Doing")) == ["A", "B"] and titles(d, "Backlog") == [], "no card taken twice"
        # lower N from 3 to 1 with 3 in flight: no pick; only the first card moves; at N=3 any card moves by slug
        d = repo(3, doing=("A", "B", "C"), backlog=("D",))
        assert cap(["pick"], d)[1].count("Doing:") == 3 and titles(d, "Backlog") == ["D"]
        code, out = cap(["move", "b", "qa"], d)
        assert code == 0 and titles(d, "QA") == ["B"], (out, titles(d, "QA"))
        d = repo(3, doing=("A", "B", "C"), backlog=("D",))
        with open(os.path.join(d, ".claude", "kanban.json"), "w", encoding="utf-8") as f:
            json.dump({"parallel": 1}, f)
        code, out = cap(["pick"], d)
        assert code == 0 and "Next:" not in out and titles(d, "Backlog") == ["D"], out
        code, out = cap(["move", "b", "qa"], d)
        assert code != 0 and "more than one card in flight" in out and titles(d, "Doing") == ["A", "B", "C"], out
        code, out = cap(["gate"], d)
        assert "WARNING: more than one card in flight" in out, out
        assert cap(["move", "a", "qa"], d)[0] == 0 and titles(d, "QA") == ["A"], "the first card still moves"
        assert Board(d).doing_all[0].title == Board(d).doing.title
        with open(os.path.join(d, ".claude", "kanban.json"), "w", encoding="utf-8") as f:
            json.dump({"parallel": 3}, f)
        d3 = repo(3, doing=("A", "B", "C"))
        assert "WARNING" not in cap(["gate"], d3)[1] and "In flight: 3/3" in cap(["status"], d3)[1]
    finally:
        for x in dirs:
            shutil.rmtree(x, ignore_errors=True)


def selftest_parallel_lock_order():
    """ship -> board -> step: two threads serialize on the ship lock; the reverse order is refused, not deadlocked."""
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        git(d, "init", "-q")
        spans, results = [], []

        def worker():
            try:
                with ship_lock(d, timeout=20, title="card %d" % len(spans)):
                    t0 = time.monotonic()
                    with board_lock(d):
                        with _steps_lock(d, "a"):
                            time.sleep(0.3)
                            results.append("ok")
                    spans.append((t0, time.monotonic()))
            except BaseException as e:
                results.append(repr(e))
        threads = [threading.Thread(target=worker) for _ in range(2)]
        for t in threads:
            t.start()
        for t in threads:
            t.join(20)
        assert results == ["ok", "ok"], results
        spans.sort()
        assert spans[0][1] <= spans[1][0], "two ships overlapped: %r" % spans
        assert not os.path.exists(common_file(d, "kanban-shipping")), "shipping file left behind"
        # the shipping file names the holder while held, and goes even when the body raises
        try:
            with ship_lock(d, title="  my\ncard "):
                assert shipping_title(common_file(d, "kanban-shipping")) == "my card"
                raise ValueError("boom")
        except ValueError:
            pass
        assert not os.path.exists(common_file(d, "kanban-shipping"))
        with ship_lock(d):
            with ship_lock(d):
                with board_lock(d):
                    pass
        with board_lock(d):
            try:
                with ship_lock(d):
                    assert False, "ship under board was allowed"
            except BoardError as e:
                assert "lock order" in str(e), e
            with board_lock(d):
                pass
        with _steps_lock(d, "a"):
            try:
                with board_lock(d):
                    assert False, "board under step was allowed"
            except BoardError as e:
                assert "lock order" in str(e), e
        with board_lock(d):
            pass  # the failed attempts left no rank behind
        assert not getattr(_BOARD_LOCKS, "ranks", None), _BOARD_LOCKS.ranks
    finally:
        shutil.rmtree(d, ignore_errors=True)


def selftest_parallel_status():
    """status and pane_data list every in-flight card; N=1 output keeps its shape."""
    import io, contextlib, shutil
    dirs = []

    def repo(n, cols):
        d = os.path.realpath(tempfile.mkdtemp())
        dirs.append(d)
        git(d, "init", "-q", "-b", "main")
        git(d, "config", "user.email", "t@example.com")
        git(d, "config", "user.name", "t")
        git(d, "config", "commit.gpgsign", "false")
        pad = "# Scratchpad\n\n" + "\n\n".join("## %s\n%s" % (h, "Task 3" if h == "Next action" else "none") for h in HEADINGS) + "\n"
        body = ""
        for sec in ("Doing", "Ready for review", "QA"):
            body += "## %s\n\n" % sec + "".join(
                '- **%s** (asked 2026-01-01) \u2014 user: "x". Size: small. Scratchpad: `docs/superpowers/scratchpads/%s.md`.\n' % (t, t.lower().replace(" ", "-"))
                for t in cols.get(sec, ())) + "\n"
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# P\n\nBoard: running\n\n%s## Backlog\n\n## Blocked\n\n## Shipped\n" % body)
        os.makedirs(os.path.join(d, ".claude"))
        with open(os.path.join(d, ".claude", "kanban.json"), "w", encoding="utf-8") as f:
            json.dump({"parallel": n}, f)
        os.makedirs(os.path.join(d, "docs/superpowers/scratchpads"))
        for ts in cols.values():
            for t in ts:
                with open(os.path.join(d, "docs/superpowers/scratchpads/%s.md" % t.lower().replace(" ", "-")), "w", encoding="utf-8") as f:
                    f.write(pad)
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        return d

    def status_out(d):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            run(["status"], d)
        return out.getvalue()

    try:
        d = repo(1, {"Doing": ["Card A"]})
        out = status_out(d)
        assert "In flight: 1/1 (Doing)" in out and "WARNING" not in out, out
        p = pane_data(Board(d))
        assert p["doing"]["title"] == "Card A" and [c["title"] for c in p["cards"]] == ["Card A"], p["cards"]
        assert p["cards"][0]["column"] == "Doing" and {k: v for k, v in p["cards"][0].items() if k != "column"} == p["doing"]
        d = repo(1, {})
        p = pane_data(Board(d))
        assert p["cards"] == [] and not p["doing"]
        d = repo(2, {"Doing": ["Card A"], "QA": ["Card B"]})
        out = status_out(d)
        assert "In flight: 2/2" in out and "WARNING" not in out, out
        assert "Card A" in out.split("In flight:")[1] and "Card B" in out.split("In flight:")[1], out
        assert [(c["title"], c["column"]) for c in pane_data(Board(d))["cards"]] == [("Card A", "Doing"), ("Card B", "QA")]
        assert pane_data(Board(d))["column"] == "Doing"
        assert "WARNING: more than one card in flight" in status_out(repo(1, {"Doing": ["Card A", "Card B"]}))
        assert "WARNING: more than one card in flight" in status_out(repo(2, {"Doing": ["A", "B"], "QA": ["C"]}))
        d = repo(2, {"Doing": ["Card A"], "QA": ["Card B"]})
        for line in ("Board: paused since 2026-01-01", 'Board: pausing after "Card A"'):
            with open(os.path.join(d, "backlog.md"), encoding="utf-8") as f:
                t = re.sub(r"Board: .*", line, f.read(), count=1)
            with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
                f.write(t)
            out = status_out(d)
            assert line.replace("Board: ", "Board: ").split(" since")[0].upper().split()[0] in out.upper() and "Card B" in out.split("In flight:")[1], out
            assert len(pane_data(Board(d))["cards"]) == 2
    finally:
        for x in dirs:
            shutil.rmtree(x, ignore_errors=True)


def selftest_parallel_web():
    """The web board at N=1 and N=2: pane cards and limit on /api/board, /api/start follows the limit, the page maps columns."""
    import shutil, urllib.error, urllib.request
    dirs = []

    def repo(n, state, cols):
        d = os.path.realpath(tempfile.mkdtemp())
        dirs.append(d)
        for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
            git(d, *a)
        body = "".join("## %s\n\n" % sec + "".join('- **%s** (asked 2026-01-01) \u2014 user: "x". Size: small.\n' % t for t in cols.get(sec, ())) + "\n"
                       for sec in ("Doing", "Ready for review", "QA"))
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# P\n\nBoard: %s\n\n%s## Backlog\n\n- **Next** (asked 2026-01-01) \u2014 user: \"y\". Size: small.\n\n## Blocked\n\n## Shipped\n" % (state, body))
        os.makedirs(os.path.join(d, ".claude"))
        with open(os.path.join(d, ".claude", "kanban.json"), "w", encoding="utf-8") as f:
            json.dump({"parallel": n, "steps": False, "ready": [], "done": []}, f)
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        return d

    def ask(d, path, body=None):
        srv, tok = make_server(d, False)
        threading.Thread(target=srv.serve_forever, args=(0.05,), daemon=True).start()
        try:
            req = urllib.request.Request("http://127.0.0.1:%d%s" % (srv.server_address[1], path),
                                         data=None if body is None else json.dumps(body).encode(), headers={"X-Token": tok})
            with urllib.request.urlopen(req) as r:
                return json.loads(r.read())
        finally:
            srv.shutdown()
            srv.server_close()

    try:
        one, two = {"Doing": ["Card A"]}, {"Doing": ["Card A"], "QA": ["Card B"]}
        for n in (1, 2):
            for state in ("running", "pausing", "paused"):
                for cols in ({}, one, two):
                    if len(cols and sum(cols.values(), [])) > n:
                        continue
                    count = len(sum(cols.values(), []))
                    d = repo(n, {"pausing": 'pausing after "Card A"', "paused": "paused since 2026-01-01"}.get(state, state), cols)
                    ctx = (n, state, count)
                    b = ask(d, "/api/board")
                    assert b["limit"] == n and [c["title"] for c in b["cards"]] == sum(cols.values(), []), (ctx, b)
                    r = ask(d, "/api/start", {})
                    if count and (count >= n or state != "running"):
                        assert r["ok"] is False and "A card is in " in r["message"] and "use Resume to continue it." in r["message"], (ctx, r)
                        assert r["state"] == state
                    else:
                        assert r["ok"] is True and r["state"] == ("pausing" if state == "pausing" else "running"), (ctx, r)
        d = repo(1, "running", one)
        assert ask(d, "/api/start", {})["message"] == "A card is in Doing: use Resume to continue it.", "N=1 keeps today's text"
        d = repo(2, "running", two)
        assert ask(d, "/api/start", {})["message"] == "A card is in Doing, QA: use Resume to continue it."
        # the page: one tile per card via textContent, and the column names it compares are the ones pane_data sends
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "web", "board.js"), encoding="utf-8") as f:
            js = f.read()
        assert "innerHTML" not in js
        m = re.search(r"var COL_ID = (\{[^}]*\});", js)
        assert m and json.loads(m.group(1)) == {v: k for k, v in COLUMN_ARGS.items()}, "the page maps every pane_data column to its id"
        assert "data.limit" in js or "data.limit" in js.replace("(data && data.limit)", "data.limit")
        assert 'c.column_id' not in js and "colId(c) === col" in js
    finally:
        for x in dirs:
            shutil.rmtree(x, ignore_errors=True)


def selftest_parallel_real_state():
    """This repo's own backlog, scratchpads, cards and lead file in a temp repo: N=1 behaves as before, N=2 fills a second card; events carry slugs."""
    import shutil, subprocess
    src = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if not os.path.isfile(os.path.join(src, "backlog.md")):
        return  # an installed plugin has no board of its own
    me = os.path.abspath(__file__)
    d = os.path.realpath(tempfile.mkdtemp())

    def run(*args):
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        p = subprocess.run([sys.executable, me] + list(args), cwd=d, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
        return p.returncode, p.stdout

    try:
        git(d, "init", "-q", "-b", "main")
        for k, v in (("user.email", "t@example.com"), ("user.name", "t"), ("commit.gpgsign", "false")):
            git(d, "config", k, v)
        shutil.copy(os.path.join(src, "backlog.md"), os.path.join(d, "backlog.md"))
        for rel in (os.path.join("docs", "superpowers", "scratchpads"), os.path.join("docs", "superpowers", "cards")):
            if os.path.isdir(os.path.join(src, rel)):
                shutil.copytree(os.path.join(src, rel), os.path.join(d, rel))
        for rel in (os.path.join(".claude", "kanban-lead"), os.path.join(".claude", "kanban.json")):
            if os.path.exists(os.path.join(src, rel)):
                os.makedirs(os.path.join(d, ".claude"), exist_ok=True)
                (shutil.copytree if os.path.isdir(os.path.join(src, rel)) else shutil.copy)(os.path.join(src, rel), os.path.join(d, rel))
        cfg = os.path.join(d, ".claude", "kanban.json")
        conf = json.load(open(cfg, encoding="utf-8")) if os.path.isfile(cfg) else {}
        conf.pop("parallel", None)
        os.makedirs(os.path.join(d, ".claude"), exist_ok=True)
        json.dump(conf, open(cfg, "w", encoding="utf-8"))
        git(d, "add", "-A")
        git(d, "commit", "-qm", "copy")
        # keep the copy's Backlog from being empty: top up with two plain cards when the real one is short
        bl = read_text(os.path.join(d, "backlog.md"))
        write_atomic(os.path.join(d, "backlog.md"), re.sub(r"(?m)^Board:.*$", "Board: running", bl, count=1))
        board = Board(d)
        assert board.limit == 1, "no parallel key means N=1"
        for k in range(len(board.cards("Backlog")) + len(board.inflight_all()), 3):
            text = read_text(os.path.join(d, "backlog.md"))
            text = text.replace("## Backlog\n", "## Backlog\n\n- **Filler %d** (asked 2026-01-01) \u2014 user: \"x\". Size: small. Phase: intake.\n" % k, 1)
            write_atomic(os.path.join(d, "backlog.md"), text)
        # N=1: the commands answer, pick fills one card, a second pick adds nothing
        for cmd in ("status", "json", "gate", "verify"):
            code, out = run(cmd)
            assert "Traceback" not in out and code in (0, 1), (cmd, code, out)
        json.loads(run("json")[1])
        inflight0 = len(Board(d).inflight_all())
        code, out = run("pick")
        assert "Traceback" not in out, out
        after1 = len(Board(d).inflight_all())
        assert after1 == max(inflight0, 1), ("N=1 fills one card, never more", inflight0, after1)
        assert run("pick")[0] in (0, 1) and len(Board(d).inflight_all()) == after1
        # the legacy kanban-lead file maps to the in-flight card it names
        first = Board(d).inflight_all()[0][0]
        with open(os.path.join(d, ".claude", "kanban-lead"), "w", encoding="utf-8") as f:
            json.dump({"card": first.title, "session": "legacy-s"}, f)
        assert [v["session"] for v in read_leads(d).values()] == ["legacy-s"], read_leads(d)
        os.remove(os.path.join(d, ".claude", "kanban-lead"))
        json.loads(run("json")[1])
        assert "Traceback" not in run("status")[1]
        # N=2: pick fills a second card, status lists both
        conf["parallel"] = 2
        json.dump(conf, open(cfg, "w", encoding="utf-8"))
        run("pick")
        flight = Board(d).inflight_all()
        assert len(flight) == max(inflight0, 2), (inflight0, [c.title for c, _ in flight])
        out = run("status")[1]
        assert all(c.title in out for c, _ in flight) and "Traceback" not in out, out
        assert len(json.loads(run("json")[1])["cards"]) == 2
        # events carry a slug
        assert run("notify", "shipped", "A Real Title", "--detail", "v1")[0] == 0
        assert run("notify", "blocked", "Other", "--slug", "other-slug")[0] == 0
        rows = [json.loads(l) for l in read_text(notify_log(d)).splitlines()]
        assert [r["slug"] for r in rows[-2:]] == ["a-real-title", "other-slug"], rows[-2:]
        assert all(e.get("slug") for e in digest(d, 0)["events"])
    finally:
        shutil.rmtree(d, ignore_errors=True)


def selftest_parallel_ship():
    """ship: rebase, retest on the rebased sha, version, CHANGELOG, release, archive; one at a time, in a throwaway repo."""
    import shutil, subprocess
    dirs = []
    me = os.path.abspath(__file__)

    def sh(cmd, cwd):
        return subprocess.run(cmd, shell=True, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)

    def board_py(d, *args):
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PROJECT_DIR"}
        return subprocess.Popen([sys.executable, me] + list(args), cwd=d, env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, universal_newlines=True)

    def run_cli(d, *args):
        p = board_py(d, *args)
        out = p.communicate()[0]
        return p.returncode, out

    def repo(cards, tests="true", plugin=None):
        """cards: (title, slug, branch, kind-field). Returns (root, tools, log, {slug: worktree})."""
        d = os.path.realpath(tempfile.mkdtemp())
        tools = os.path.realpath(tempfile.mkdtemp())
        dirs.extend([d, tools])
        for c in ("init -q -b main", "config user.email t@example.com", "config user.name t", "config commit.gpgsign false"):
            git(d, *c.split())
        qa = "".join('- **%s** (asked 2026-01-01) — user: "x". Size: small. Branch: %s. %sScratchpad: `docs/superpowers/scratchpads/%s.md`.\n'
                     % (t, b, k, s) for t, s, b, k in cards)
        for name, text in [("backlog.md", "# P\n\nBoard: running\n\n## Doing\n\n## QA\n\n%s\n## Backlog\n\n## Blocked\n\n## Shipped\n" % qa),
                           ("CHANGELOG.md", "# Changelog\n\n## [0.28.0] - 2026-01-01\n\n### Added\n- old\n"),
                           ("base.txt", "base\n")] + ([(".claude-plugin/plugin.json", json.dumps({"version": plugin}))] if plugin else []) + [(".claude/kanban.json", json.dumps({"parallel": 3, "steps": False, "tests": tests, "ready": [], "done": []}))]:
            os.makedirs(os.path.dirname(os.path.join(d, name)), exist_ok=True)
            with open(os.path.join(d, name), "w", encoding="utf-8") as f:
                f.write(text)
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        git(d, "tag", "-a", "v0.28.0", "-m", "v0.28.0")
        log = os.path.join(tools, "log")
        for name, body in (("tests.sh", 'echo "ts $(python3 -c "import time;print(time.time())") $(basename $PWD) $(git rev-parse HEAD)" >> %s\nsleep 0.05\n'
                                        'echo "te $(python3 -c "import time;print(time.time())")" >> %s\n' % (log, log)),
                           ("release.sh", 'echo "rs $(python3 -c "import time;print(time.time())") $1" >> %s\nsleep 0.05\n'
                                          'git tag -a "v$1" -m "v$1"\necho "re $(python3 -c "import time;print(time.time())")" >> %s\n' % (log, log))):
            with open(os.path.join(tools, name), "w") as f:
                f.write(body)
        wts = {}
        for t, s, b, k in cards:
            wts[s] = d + "-wt-" + s
            dirs.append(wts[s])
            assert git(d, "worktree", "add", "-q", "-b", b, wts[s], "main").returncode == 0
            with open(os.path.join(wts[s], s + ".txt"), "w") as f:
                f.write(s + "\n")
            os.makedirs(os.path.join(wts[s], "docs/superpowers/scratchpads"))
            with open(os.path.join(wts[s], "docs/superpowers/scratchpads/%s.md" % s), "w") as f:
                f.write("# Scratchpad: %s\n\n## Release\n\nDid the %s thing.\n" % (t, s))
            git(wts[s], "add", "-A")
            git(wts[s], "commit", "-qm", "work " + s)
        return d, tools, log, wts

    def ship_args(d, tools, slug, tests=None, release=None):
        return ["ship", slug, "--tests", tests or "sh " + os.path.join(tools, "tests.sh"),
                "--release", release or "sh " + os.path.join(tools, "release.sh")]

    def where(d, title):
        b = Board(d)
        return [n for n in b.sections if any(c.title == title for c in b.cards(n))]

    def events(log):
        with open(log) as f:
            return [l.split() for l in f.read().splitlines()]

    try:
        # versions: latest v* tag by version sort; fix/ or Kind: bug is a patch, anything else a minor, never major
        d, tools, log, wts = repo([("Fx", "fix-x", "fix/fix-x", ""), ("Fy", "feat-y", "feat/feat-y", ""), ("Bz", "bug-z", "feat/bug-z", "Kind: bug. ")], tests="")
        git(d, "tag", "-a", "v0.9.0", "-m", "x")
        git(d, "tag", "-a", "v0.10.0", "-m", "x")  # sorts after v0.9.0 only by version, not by name
        git(d, "tag", "-d", "v0.10.0")
        assert ship_version(d, "fix-x") == "0.28.1" and ship_version(d, "feat-y") == "0.29.0" and ship_version(d, "bug-z") == "0.28.1"
        git(d, "tag", "-a", "v0.100.0", "-m", "x")
        assert ship_version(d, "feat-y") == "0.101.0", ship_version(d, "feat-y")
        git(d, "tag", "-d", "v0.100.0")

        # an empty tests setting and no argument refuses before touching anything
        rc, out = run_cli(d, "ship", "feat-y", "--release", "true")
        assert rc != 0 and "no tests command" in out, (rc, out)
        assert where(d, "Fy") == ["QA"] and not os.path.exists(common_file(d, "kanban-shipping"))

        # the default done list on a real ship: evidence and Release are on main's pad only
        d, tools, log, wts = repo([("Dn", "dn", "feat/dn", "")])
        with open(os.path.join(d, ".claude", "kanban.json"), "w") as f:
            json.dump({"parallel": 3, "steps": False, "tests": "true"}, f)
        assert load_config(d)["done"] == ["tests", "checks", "release"]
        git(d, "commit", "-qam", "default lists")
        rc, out = run_cli(d, *ship_args(d, tools, "dn"))
        assert rc != 0 and "cannot ship: not done: tests: " in out and "release: " in out and where(d, "Dn") == ["QA"], (rc, out)
        mainpad = os.path.join(d, "docs/superpowers/scratchpads/dn.md")
        os.makedirs(os.path.dirname(mainpad), exist_ok=True)
        with open(mainpad, "w") as f:
            f.write("# Scratchpad: Dn\n\n## Evidence\n\n- Tests: `make test` -> 3 passed (on abc1234)\n- Diff: 1 file\n\n## Release\n\nDn works.\n")
        git(d, "add", "-A")
        git(d, "commit", "-qm", "evidence on main")
        git(wts["dn"], "reset", "-q", "--hard", "main")  # the branch is cut from main, which now holds the pad
        with open(os.path.join(wts["dn"], "dn.txt"), "w") as f:
            f.write("dn\n")
        git(wts["dn"], "add", "-A")
        git(wts["dn"], "commit", "-qm", "work dn")
        rc, out = run_cli(d, *ship_args(d, tools, "dn"))
        assert rc == 0 and "not done" not in out, (rc, out)

        # two ships started together: one after the other, distinct ascending versions, each retested on its rebased sha
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", ""), ("Bob", "bob", "feat/bob", "")])
        procs = [board_py(d, *ship_args(d, tools, s)) for s in ("ann", "bob")]
        outs = [p.communicate(timeout=60)[0] for p in procs]
        assert [p.returncode for p in procs] == [0, 0], outs
        ev = events(log)
        assert [e[0] for e in ev] == ["ts", "te", "rs", "re"] * 2, ev
        times = [float(e[1]) for e in ev]
        assert times == sorted(times), "two ships overlapped: %r" % ev
        versions = [e[2] for e in ev if e[0] == "rs"]
        assert versions == ["0.29.0", "0.30.0"], versions

        first, second = [e[2].rsplit("-wt-", 1)[1] for e in ev if e[0] == "ts"], [e[3] for e in ev if e[0] == "ts"]
        for slug, version in zip(first, versions):
            assert "Shipped %s as v%s" % (slug, version) in "".join(outs), outs
        second_sha = second[1]
        assert git(d, "rev-parse", "refs/heads/feat/" + first[1]).stdout.strip() == second_sha, "retest was not on the rebased tip"
        assert git(d, "merge-base", "--is-ancestor", "v0.29.0", second_sha).returncode == 0, "second ship was not rebased on the first's main"
        assert git(d, "merge-base", "--is-ancestor", second_sha, "main").returncode == 0
        tags = git(d, "tag", "--list", "v*").stdout.split()
        assert sorted(tags) == ["v0.28.0", "v0.29.0", "v0.30.0"], tags
        cl = read_text(os.path.join(d, "CHANGELOG.md"))
        assert "## [0.29.0]" in cl and "## [0.30.0]" in cl and cl.index("[0.30.0]") < cl.index("[0.29.0]") < cl.index("[0.28.0]"), cl
        assert "### Added" in cl and "Did the %s thing." % first[0] in cl and "Did the %s thing." % first[1] in cl, cl
        for s in ("ann", "bob"):
            assert os.path.exists(os.path.join(d, "docs/superpowers/cards/%s.md" % s)), s
            assert not os.path.exists(os.path.join(d, "docs/superpowers/scratchpads/%s.md" % s))
        assert where(d, "Ann") == ["QA"] and where(d, "Bob") == ["QA"], "backlog.md lost a card"
        assert not git(d, "status", "--porcelain").stdout.strip(), git(d, "status", "--porcelain").stdout
        assert not os.path.exists(common_file(d, "kanban-shipping"))

        # a red retest: back to Doing with a finding, rc != 0, the lock is free, the other ship takes version 0.29.0
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", ""), ("Bob", "bob", "feat/bob", ""), ("Cat", "cat", "feat/cat", "")])
        before = git(d, "rev-parse", "main").stdout.strip()
        rc, out = run_cli(d, *ship_args(d, tools, "ann", tests="false"))
        assert rc != 0 and "tests failed" in out, (rc, out)
        assert where(d, "Ann") == ["Doing"] and git(d, "rev-parse", "main").stdout.strip() != before  # the board move is a commit
        assert git(d, "diff", "--name-only", before, "main").stdout.split() == ["backlog.md"], "main moved beyond the card's move"
        assert "tests failed" in read_text(os.path.join(wts["ann"], "docs/superpowers/scratchpads/ann.md")), "no finding in the scratchpad"
        assert not os.path.exists(common_file(d, "kanban-shipping"))
        rc, out = run_cli(d, *ship_args(d, tools, "bob"))
        assert rc == 0 and "Shipped bob as v0.29.0" in out, (rc, out)

        # a rebase conflict: rebase aborted, card in Doing, the next ship unaffected
        with open(os.path.join(wts["cat"], "base.txt"), "w") as f:
            f.write("cat\n")
        git(wts["cat"], "commit", "-qam", "cat edits base")
        with open(os.path.join(d, "base.txt"), "w") as f:
            f.write("main\n")
        git(d, "commit", "-qam", "main edits base")
        rc, out = run_cli(d, *ship_args(d, tools, "cat"))
        assert rc != 0 and "rebase" in out, (rc, out)
        marker = git(wts["cat"], "rev-parse", "--git-path", "rebase-merge").stdout.strip()
        assert not os.path.exists(os.path.join(wts["cat"], marker)) and git(wts["cat"], "status", "--porcelain").stdout.split("\n")[0] == " M docs/superpowers/scratchpads/cat.md", "rebase not aborted"
        assert where(d, "Cat") == ["Doing"] and not os.path.exists(common_file(d, "kanban-shipping"))

        # the release fails after the merge: main is not reset, the half-done state is named, the card stays in QA
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", "")])
        rc, out = run_cli(d, *ship_args(d, tools, "ann", release="false"))
        assert rc != 0 and "half-done" in out and "0.29.0" in out, (rc, out)
        assert os.path.exists(os.path.join(d, "ann.txt")) and "## [0.29.0]" in read_text(os.path.join(d, "CHANGELOG.md")), "main was reset"
        assert where(d, "Ann") == ["QA"] and not os.path.exists(common_file(d, "kanban-shipping"))

        # fix round 1: the tested sha is what merges; a commit after the retest is refused
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", "")])
        before = git(d, "rev-parse", "main").stdout.strip()
        late = "sh -c 'sh %s; git commit -q --allow-empty -m late'" % os.path.join(tools, "tests.sh")
        rc, out = run_cli(d, *ship_args(d, tools, "ann", tests=late))
        assert rc != 0 and "moved after the retest" in out, (rc, out)
        assert git(d, "rev-parse", "main").stdout.strip() == before and "v0.29.0" not in git(d, "tag", "--list").stdout, "something merged"
        assert where(d, "Ann") == ["QA"] and not os.path.exists(common_file(d, "kanban-shipping"))

        # a release that failed before tagging blocks the next ship; no duplicate section
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", ""), ("Bob", "bob", "feat/bob", "")])
        rc, out = run_cli(d, *ship_args(d, tools, "ann", release="false"))
        assert rc != 0 and "half-done" in out, (rc, out)
        after = git(d, "rev-parse", "main").stdout.strip()
        rc, out = run_cli(d, *ship_args(d, tools, "bob"))
        assert rc != 0 and ("half-done release v0.29.0: finish it with scripts/release.sh 0.29.0 or remove that CHANGELOG section") in out, (rc, out)
        assert read_text(os.path.join(d, "CHANGELOG.md")).count("## [0.29.0]") == 1 and git(d, "rev-parse", "main").stdout.strip() == after
        assert where(d, "Bob") == ["QA"]

        # the version is bump(max(latest tag, plugin.json)), and the pre-flight keeps release.sh from refusing after the merge
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", ""), ("Fx", "fix-x", "fix/fix-x", "")], plugin="0.30.0")
        assert ship_version(d, "ann") == "0.31.0" and ship_version(d, "fix-x") == "0.30.1", (ship_version(d, "ann"), ship_version(d, "fix-x"))
        git(d, "tag", "-d", "v0.28.0")
        assert ship_version(d, "ann") == "0.31.0"
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", "")], plugin="0.28.0")
        git(d, "tag", "-d", "v0.28.0")
        assert ship_version(d, "ann") == "0.29.0", ship_version(d, "ann")

        # archive's preconditions run before the merge: nothing changes, the tests never ran
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", "")])
        os.makedirs(os.path.join(d, "docs/superpowers/cards"))
        with open(os.path.join(d, "docs/superpowers/cards/ann.md"), "w") as f:
            f.write("old\n")
        git(d, "add", "-A")
        git(d, "commit", "-qm", "story exists")
        before = git(d, "rev-parse", "main").stdout.strip()
        rc, out = run_cli(d, *ship_args(d, tools, "ann"))
        assert rc != 0 and "docs/superpowers/cards/ann.md already exists" in out, (rc, out)
        assert git(d, "rev-parse", "main").stdout.strip() == before and not os.path.exists(log), "ship went on past the archive check"

        # archive fails after a good release: say so, and a retry archives without releasing again
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", "")])
        with open(os.path.join(tools, "release_bad.sh"), "w") as f:
            f.write('git tag -a "v$1" -m "v$1"\nmkdir -p docs/superpowers/cards\necho x > docs/superpowers/cards/ann.md\n')
        rc, out = run_cli(d, *ship_args(d, tools, "ann", release="sh " + os.path.join(tools, "release_bad.sh")))
        assert rc != 0 and "released v0.29.0; archive failed" in out and "run board.py archive ann" in out, (rc, out)
        os.remove(os.path.join(d, "docs/superpowers/cards/ann.md"))
        rc, out = run_cli(d, *ship_args(d, tools, "ann"))
        assert rc == 0 and "Shipped ann as v0.29.0" in out, (rc, out)
        assert git(d, "tag", "--list", "v*").stdout.split() == ["v0.28.0", "v0.29.0"] and [e[0] for e in events(log)] == ["ts", "te"], "released twice"

        # more cards in flight than parallel: the ship's own reason still reaches the output
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", ""), ("Bob", "bob", "feat/bob", "")])
        with open(os.path.join(d, ".claude/kanban.json"), "w") as f:
            json.dump({"parallel": 1, "steps": False, "tests": "true", "ready": [], "done": []}, f)
        git(d, "commit", "-qam", "limit")
        rc, out = run_cli(d, *ship_args(d, tools, "bob", tests="false"))
        assert rc != 0 and "tests failed" in out and "could not go back to Doing" in out, (rc, out)

        # a mutator during a ship waits for it
        d, tools, log, wts = repo([("Ann", "ann", "feat/ann", ""), ("Bob", "bob", "feat/bob", "")])
        slow = "sh -c 'sleep 0.5; true'"
        p = board_py(d, *ship_args(d, tools, "ann", tests=slow))
        deadline = time.time() + 20
        while not shipping_title(common_file(d, "kanban-shipping")) and time.time() < deadline:
            time.sleep(0.02)
        rc, out = run_cli(d, "move", "bob", "doing")
        assert rc == 0 and "waiting: Ann is shipping" in out, (rc, out)
        assert "v0.29.0" in git(d, "tag", "--list").stdout, "the mutator finished before the ship"
        assert p.communicate(timeout=30)[0] and p.returncode == 0
    finally:
        for x in dirs:
            shutil.rmtree(x, ignore_errors=True)


def selftest_inflight():
    """The board model: Ready for review and QA sections, the in-flight accessor, old files without them."""
    old_text = "# Backlog\n\nBoard: RUNNING\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n"
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        def load(text):
            with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
                f.write(text)
            return Board(d)

        def with_card(text, sec, title):
            return text.replace("## %s\n" % sec, "## %s\n\n- **%s** (asked 2026-01-01) \u2014 user: \"x\". Size: small.\n" % (sec, title), 1)

        old = load(old_text)
        assert old.cards("QA") == [] and old.cards("Ready for review") == [], "old file: missing optional sections read as empty"
        try:
            old.cards("Nope")
            assert False, "an unknown section must raise"
        except BoardError:
            pass
        assert old.inflight() == (None, "") and old.inflight_all() == [] and old.doing is None
        new = load(SKELETON)
        assert list(new.sections)[:3] == ["Doing", "Ready for review", "QA"], list(new.sections)
        assert INFLIGHT == ("Doing", "Ready for review", "QA")
        for sec in INFLIGHT:
            b = load(with_card(SKELETON, sec, "T"))
            assert b.inflight()[1] == sec and b.doing.title == "T", sec
        two = load(with_card(with_card(SKELETON, "QA", "B"), "Doing", "A"))
        assert two.inflight()[1] == "Doing" and len(two.inflight_all()) == 2
    finally:
        import shutil
        shutil.rmtree(d, ignore_errors=True)


def selftest_move():
    """board.py move: the five transitions, refusals, old files, pause rules, the commit-failure restore, the archive guard."""
    import io, contextlib, shutil
    fields = ("  Phase: building. Branch: feat/a. Spec: `docs/s.md`. Plan: `docs/p.md`.\n"
              "  Notes: ~~struck~~ stays. Waits on nothing.\n")

    def card(title, slug):
        return ('- **%s** (asked 2026-01-01) — user: "x". Size: small. Scratchpad: `docs/superpowers/scratchpads/%s.md`.\n' % (title, slug)) + fields

    dirs = []

    def repo(text):
        d = os.path.realpath(tempfile.mkdtemp())
        dirs.append(d)
        git(d, "init", "-q", "-b", "main")
        git(d, "config", "user.email", "t@example.com")
        git(d, "config", "user.name", "t")
        git(d, "config", "commit.gpgsign", "false")
        with open(os.path.join(d, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(text)
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        return d

    def cap(args, r):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(list(args), r)
        return code, out.getvalue()

    def raw(d):
        with open(os.path.join(d, "backlog.md"), "rb") as f:
            return f.read()

    def where(d, title):
        b = Board(d)
        return [sec for sec in b.sections if sec in ("Doing", "Ready for review", "QA", "Backlog", "Blocked")
                and any(c.title == title for c in b.cards(sec))]

    def commits(d):
        return int(git(d, "rev-list", "--count", "HEAD").stdout.strip())

    def board_text(state, doing="", review=None, qa=None, backlog=""):
        parts = ["# P\n\nBoard: %s\n\n## Doing\n\n%s\n" % (state, doing)]
        if review is not None:
            parts.append("## Ready for review\n\n%s\n" % review)
        if qa is not None:
            parts.append("## QA\n\n%s\n" % qa)
        parts.append("## Backlog\n\n%s\n## Blocked\n\n## Shipped\n" % backlog)
        return "".join(parts)

    A, B = card("Alpha", "alpha"), card("Beta", "beta")
    try:
        assert COLUMN_ARGS == {"doing": "Doing", "review": "Ready for review", "qa": "QA"}
        assert TRANSITIONS == {("Doing", "Ready for review"), ("Ready for review", "QA"), ("Ready for review", "Doing"),
                               ("QA", "Doing"), ("Doing", "QA")}
        # the five legal transitions: one commit, backlog.md only, the card in the target alone, its lines intact
        for src, dst, arg in (("Doing", "Ready for review", "review"), ("Ready for review", "QA", "qa"),
                              ("Ready for review", "Doing", "doing"), ("QA", "Doing", "doing"), ("Doing", "QA", "qa")):
            text = board_text("running", A if src == "Doing" else "", A if src == "Ready for review" else "",
                              A if src == "QA" else "")
            d = repo(text)
            n = commits(d)
            code, out = cap(["move", "alpha", arg], d)
            assert code == 0, (src, dst, out)
            assert commits(d) == n + 1, "one commit"
            assert [l for l in git(d, "show", "--name-only", "--format=%s", "HEAD").stdout.split("\n") if l] == ['board: "Alpha" to ' + dst, "backlog.md"]
            assert where(d, "Alpha") == [dst], (src, dst, where(d, "Alpha"))
            assert fields in raw(d).decode(), "Phase/Branch/Spec/Plan and ~~strike~~ survive byte for byte"
            assert git(d, "status", "--porcelain").stdout.strip() == "", "tree clean after the commit"
        # the full column name is accepted too
        d = repo(board_text("running", A, "", ""))
        assert cap(["move", "alpha", "Ready for review"], d)[0] == 0 and where(d, "Alpha") == ["Ready for review"]
        # a moved card lands at the top of the target
        d = repo(board_text("running", A, B, ""))
        assert cap(["move", "alpha", "review"], d)[0] == 0
        assert [c.title for c in Board(d).cards("Ready for review")] == ["Alpha", "Beta"]
        # refused: same column, QA -> Ready for review, a Backlog slug, a Shipped slug, an unknown slug
        shipped = "- **Gamma** — v1.0.0 (2026-01-01): did it. Story: `docs/superpowers/cards/gamma.md`.\n"
        base = board_text("running", A, "", B, backlog=card("Delta", "delta")).replace("## Shipped\n", "## Shipped\n\n" + shipped)
        d = repo(base)
        before, n = raw(d), commits(d)
        for slug, arg in (("alpha", "doing"), ("beta", "review"), ("beta", "qa"), ("delta", "doing"), ("delta", "qa"),
                          ("gamma", "doing"), ("nope", "doing"), ("alpha", "bogus")):
            code, out = cap(["move", slug, arg], d)
            assert code == 1 and "ERROR" in out, (slug, arg, code, out)
            assert raw(d) == before, "file bytes unchanged: %s %s" % (slug, arg)
            assert commits(d) == n, "no commit: %s %s" % (slug, arg)
        # an old file: the first move adds ## Ready for review once, right after ## Doing; the second does not duplicate
        old = "# P\n\nBoard: running\n\n## Doing\n\n%s\n## Backlog\n\n## Blocked\n\n## Shipped\n" % A
        d = repo(old)
        assert cap(["move", "alpha", "review"], d)[0] == 0
        t = raw(d).decode()
        assert t.count("## Ready for review") == 1 and list(Board(d).sections)[:2] == ["Doing", "Ready for review"], t
        assert where(d, "Alpha") == ["Ready for review"]
        assert cap(["move", "alpha", "doing"], d)[0] == 0 and cap(["move", "alpha", "review"], d)[0] == 0
        assert raw(d).decode().count("## Ready for review") == 1, "no duplicate section"
        # an old file straight to QA: ## QA comes after the previous in-flight section (Doing here)
        d = repo(old)
        assert cap(["move", "alpha", "qa"], d)[0] == 0
        assert list(Board(d).sections)[:2] == ["Doing", "QA"] and where(d, "Alpha") == ["QA"], list(Board(d).sections)
        # a file with Ready for review but no QA: ## QA goes after Ready for review
        d = repo(board_text("running", "", A))
        assert cap(["move", "alpha", "qa"], d)[0] == 0
        assert list(Board(d).sections)[:3] == ["Doing", "Ready for review", "QA"], list(Board(d).sections)
        # pause rules: pausing lets the card go forward; paused refuses forward and allows back to Doing
        d = repo(board_text('pausing (2026-01-01) — after "Alpha"', A, "", ""))
        assert cap(["move", "alpha", "review"], d)[0] == 0 and where(d, "Alpha") == ["Ready for review"], "pausing: forward ok"
        d = repo(board_text("paused (2026-01-01)", A, "", ""))
        before, n = raw(d), commits(d)
        code, out = cap(["move", "alpha", "review"], d)
        assert code == 1 and "paused" in out, out
        assert raw(d) == before, "paused: file unchanged"
        assert commits(d) == n, "paused: no commit"
        d = repo(board_text("paused (2026-01-01)", "", A, ""))
        assert cap(["move", "alpha", "doing"], d)[0] == 0 and where(d, "Alpha") == ["Doing"], "paused: back to Doing ok"
        # a failing commit restores the original bytes
        d = repo(board_text("running", A, "", ""))
        hook = os.path.join(d, ".git", "hooks", "pre-commit")
        with open(hook, "w") as f:
            f.write("#!/bin/sh\nexit 1\n")
        os.chmod(hook, 0o755)
        before = raw(d)
        code, out = cap(["move", "alpha", "review"], d)
        assert code == 1 and "ERROR" in out, (code, out)
        assert raw(d) == before, "a failed commit leaves the original bytes"
        # archive: only from QA when no --from names a commit
        pad = "# Scratchpad: Alpha\n\n## Card\n\nx\n\n## Notes\n\nn\n"
        for sec, ok in (("Doing", False), ("Ready for review", False), ("QA", True)):
            d = repo(board_text("running", A if sec == "Doing" else "", A if sec == "Ready for review" else "", A if sec == "QA" else ""))
            os.makedirs(os.path.join(d, "docs/superpowers/scratchpads"))
            with open(os.path.join(d, "docs/superpowers/scratchpads/alpha.md"), "w", encoding="utf-8") as f:
                f.write(pad)
            code, out = cap(["archive", "alpha"], d)
            if ok:
                assert code == 0 and os.path.exists(os.path.join(d, "docs/superpowers/cards/alpha.md")), (sec, out)
            else:
                assert code == 1 and "move it first: board.py move alpha qa" in out, (sec, out)
                assert not os.path.exists(os.path.join(d, "docs/superpowers/cards/alpha.md")), sec
    finally:
        for d in dirs:
            shutil.rmtree(d, ignore_errors=True)


def selftest_tokens():
    """A /kanban:kanban session with two cards' agents and one mismatched model; the real transcripts, if any."""
    import shutil, io
    d = os.path.realpath(tempfile.mkdtemp())

    def write(path, rows):
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(rows) if isinstance(rows, dict) else "".join(json.dumps(r) + "\n" for r in rows))

    def turn(i, model, ctx, out):
        return {"type": "assistant", "message": {"id": "m%d" % i, "model": model, "content": [],
                "usage": {"input_tokens": ctx, "output_tokens": out}}}

    def capture(*a, **k):
        old, sys.stdout = sys.stdout, io.StringIO()
        try:
            tokens(*a, **k)
            return sys.stdout.getvalue()
        finally:
            sys.stdout = old

    try:
        session = os.path.join(d, "s.jsonl")
        write(session, [{"type": "user", "message": {"content": "<command-name>/kanban:kanban</command-name>"}},
                        turn(1, "claude-opus-5-5", 100000, 1000), turn(2, "claude-opus-5-5", 200000, 1000)])
        sub = os.path.join(d, "s", "subagents")
        os.makedirs(sub)
        for name, desc, ask, model, ctx in (("a1", "Card alpha: build", "sonnet", "claude-sonnet-5-5", 400000),
                                            ("a2", "card:beta: review", "opus", "claude-opus-5-5", 200000),
                                            ("a3", "Card alpha: fix", "sonnet", "claude-opus-5-5", 100000)):
            write(os.path.join(sub, name + ".jsonl"), [turn(1, model, ctx, 0)])
            write(os.path.join(sub, name + ".meta.json"), {"description": desc, "model": ask})
        out = capture(session, by_card=True)
        for want in ("average cached context per turn: 150k", "1 dispatch(es) ran on a different model"):
            assert want in out, "tokens --card missing %r in:\n%s" % (want, out)
        assert re.search(r"card alpha\s+2 agents  claude-sonnet-5-5 0.4M, claude-opus-5-5 0.1M\s+49%", out), out
        assert re.search(r"card beta\s+1 agents  claude-opus-5-5 0.2M\s+19%", out), out
        assert "total    1.0M" in out, out
        assert "card " not in capture(session)
        for text, slug in (("Card S fix wave: implement", "S"), ("Card J T3: x", "J"), ("card:slug: x", "slug"),
                           ("intake: size it", "intake"), ("misc", "other")):
            assert agent_card(text) == slug, (text, agent_card(text))
        # last_kanban_session reads the plugin form
        home = os.environ.get("HOME")
        os.environ["HOME"] = d
        try:
            root = os.path.join(d, "repo")
            folder = os.path.join(d, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", root))
            os.makedirs(folder)
            shutil.copy(session, os.path.join(folder, "s.jsonl"))
            assert last_kanban_session(root) == os.path.join(folder, "s.jsonl")
        finally:
            os.environ["HOME"] = home
    finally:
        shutil.rmtree(d, ignore_errors=True)


def selftest_paths():
    """Status, pane, pause/stop, lead lock, steps, add-card, approval and metrics all see the three in-flight columns."""
    import io, contextlib, shutil
    dirs = []

    def put(path, body):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(body)

    def repo(body, pad=True):
        d = os.path.realpath(tempfile.mkdtemp())
        dirs.append(d)
        git(d, "init", "-q", "-b", "main")
        git(d, "config", "user.email", "t@example.com")
        git(d, "config", "user.name", "t")
        git(d, "config", "commit.gpgsign", "false")
        put(os.path.join(d, "backlog.md"), body)
        if pad:
            put(os.path.join(d, "docs", "superpowers", "scratchpads", "t.md"), "# Scratchpad: T\n")
        git(d, "add", "-A")
        git(d, "commit", "-qm", "start")
        return d

    def cap(args, r):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(list(args), r)
        return code, out.getvalue()

    def card(title="T"):
        return ('- **%s** (asked 2026-01-01) — user: "x". Size: small. Phase: build. '
                'Scratchpad: `docs/superpowers/scratchpads/t.md`.\n  Accept: it works.\n' % title)

    def board(sec, title="T", state="running", backlog="", shipped=""):
        secs = {"Doing": "", "Ready for review": "", "QA": ""}
        if sec:
            secs[sec] = card(title)
        return ("# P\n\nBoard: %s\n\n" % state + "".join("## %s\n\n%s\n" % kv for kv in secs.items())
                + "## Backlog\n\n%s\n## Blocked\n\n## Shipped\n\n%s" % (backlog, shipped))

    def status_text(d, width):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status(Board(d), width=width)
        return out.getvalue()

    try:
        qa = repo(board("QA"))
        for width in (80, 120):
            out = status_text(qa, width)
            assert "In flight: 1/1 (QA)" in out and "REVIEW 0" in out and "QA 1" in out and "DOING 0" in out, (width, out)
            assert max(len(l) for l in out.split("\n")) <= width, (width, out)
        words = "alpha bravo charlie delta echo foxtrot golf hotel india juliet kilo".split()
        long = " ".join(words)
        out = status_text(repo(board("Ready for review", long)), 80)
        assert max(len(l) for l in out.split("\n")) <= 80 and "REVIEW 1" in out and "…" not in out, out
        assert all(w in out for w in words), "wrapped, not truncated"
        assert "In flight: 0/1" in status_text(repo(board("")), 120)
        assert "In flight: 1/1 (Doing)" in status_text(repo(board("Doing")), 120)
        assert "Scratchpad: docs/superpowers/scratchpads/t.md" in status_text(qa, 120), "scratchpad line follows the in-flight card"
        assert pane_data(Board(qa))["column"] == "QA" and pane_data(Board(repo(board(""))))["column"] == ""
        assert pane_data(Board(qa))["doing"]["title"] == "T"
        assert json.loads(cap(["json"], repo(board("Ready for review")))[1])["column"] == "Ready for review"
        two = repo(board("QA").replace("## Doing\n", "## Doing\n\n" + card("A"), 1))
        assert "more than one card in flight" in status_text(two, 120)
        code, out = cap(["gate"], two)
        assert "more than one card in flight" in out, out
        code, out = cap(["move", "t-2", "doing"], two)
        assert code != 0 and "more than one card in flight" in out and [c.title for c in Board(two).cards("QA")] == ["T"], out

        # gate and the messages that say where the card is
        code, out = cap(["gate"], qa)
        assert code == 0 and "Go on." in out and "QA" in out, out
        nopad = repo(board("QA").replace(" Scratchpad: `docs/superpowers/scratchpads/t.md`.", ""), pad=False)
        assert "is in QA without a scratchpad" in Board(nopad).pad_reason(), Board(nopad).pad_reason()
        for sec in INFLIGHT:
            d = repo(board(sec))
            code, out = cap(["pause"], d)
            assert 'Pausing after "T"' in out and Board(d).state == "pausing", (sec, out)
            assert Board(d).stop_reason() == "", (sec, "the card is still in flight")
            assert cap(["pick"], d)[0] == 0, sec
            code, out = cap(["pause", "now"], d)
            assert '"T" is in %s' % sec in out, (sec, out)
        d = repo(board("QA", "Other", state='pausing (2026-01-01) — after "T"'))
        assert "no longer in flight (Doing, Ready for review or QA)" in Board(d).stop_reason(), Board(d).stop_reason()
        code, out = cap(["pick"], d)
        assert code == 1 and '"Other" is now in QA' in out, out

        # the lead lock is held across a move
        d = repo(board("Doing"))
        write_lead(d, "T", "s1")
        lock = os.path.join(d, ".claude", "kanban-lead.d", "t")
        with open(lock, "rb") as f:
            before = f.read()
        assert cap(["move", "t", "qa"], d)[0] == 0
        with open(lock, "rb") as f:
            assert f.read() == before, "move leaves the lock alone"
        denied = lead_reason(d, Board(d), {"session_id": "s2"})
        assert denied and "owns the in-flight card" in denied and "(QA)" in denied, denied
        assert lead_reason(d, Board(d), {"session_id": "s1"}) is None

        # steps lookup and the add-card duplicate check see every in-flight column
        for sec in INFLIGHT:
            d = repo(board(sec))
            found = _steps_card(d, "t")
            assert found is not None and found.title == "T", sec
            try:
                add_card(d, "T", "words")
                assert False, "duplicate of a card in %s" % sec
            except BoardError as e:
                assert e.args[0] == "Another card already has that title.", e

        # remove_card_any, then approval to Blocked from each column and approve back to Backlog
        for sec in INFLIGHT:
            d = repo(board(sec, backlog=card("Next")))
            lines, gone, raw_block = remove_card_any(Board(d), "t")
            assert raw_block[0].startswith("- **T**"), raw_block
            assert gone.title == "T" and "**T**" not in lines and "**Next**" in lines, (sec, lines)
            try:
                remove_card_any(Board(d), "nope")
                assert False, "no such card"
            except BoardError:
                pass
            put(os.path.join(d, ".claude", "kanban.json"), json.dumps({"gates": ["ship"], "done": []}))
            code, out = cap(["approval", "t", "ship"], d)
            b = Board(d)
            assert code == 1 and "Blocked: T" in out, (sec, out)
            assert [c.title for c in b.cards("Blocked")] == ["T"] and b.inflight() == (None, ""), sec
            assert cap(["approve", "t", "ship"], d)[0] == 0, sec
            b = Board(d)
            top = b.cards("Backlog")[0]
            assert [c.title for c in b.cards("Backlog")] == ["T", "Next"] and top.field("Phase") == "build", sec
            assert "Approved (you" in top.text and not b.cards("Blocked"), sec
            # a blank line inside the card survives Blocked and approve
            d = repo(board(sec).replace("t.md`.\n", "t.md`.\n  Prompt: P.\n\n  More: Q.\n", 1))
            put(os.path.join(d, ".claude", "kanban.json"), json.dumps({"gates": ["ship"], "done": []}))
            assert cap(["approval", "t", "ship"], d)[0] == 1 and "P.\n\n  More: Q." in open(os.path.join(d, "backlog.md"), encoding="utf-8").read(), sec
            assert cap(["approve", "t", "ship"], d)[0] == 0 and "P.\n\n  More: Q." in open(os.path.join(d, "backlog.md"), encoding="utf-8").read(), sec
        code, out = cap(["approval", "other", "ship"], d)
        assert code == 2 and "not the card in flight" in out, (code, out)

        # metrics: Doing to Shipped is unchanged; a trip through Review and QA is still one span
        T0 = 1793491200
        ship = "- **T** — v0.1.0 (2026-11-02): done. Story: `docs/superpowers/cards/t.md`.\n"

        def commit(d, hours, body):
            put(os.path.join(d, "backlog.md"), body)
            env = dict(os.environ, GIT_AUTHOR_DATE="%d +0000" % (T0 + hours * 3600), GIT_COMMITTER_DATE="%d +0000" % (T0 + hours * 3600))
            subprocess.run(["git", "-C", d, "add", "-A"], check=True, env=env)
            subprocess.run(["git", "-C", d, "commit", "-q", "--allow-empty", "-m", "board"], check=True, env=env)

        for trail in (("Doing",), ("Doing", "QA", "Doing"), ("Doing", "Ready for review", "QA")):
            m = repo(board("", backlog=card("T")), pad=False)
            for hours, sec in enumerate(trail, 1):
                commit(m, hours, board(sec))
            commit(m, 12, board("", shipped=ship))
            w = flow_metrics(m, 30, now=T0 + 40 * 3600)["window"]
            assert w["shipped"]["n"] == 1 and w["cycle"]["n"] == 1 and w["cycle"]["median"] == 11 * 3600, (trail, w)
        assert METRICS_COLS == ("Backlog", "Doing", "Ready for review", "QA", "Blocked", "Shipped")
    finally:
        for d in dirs:
            shutil.rmtree(d, ignore_errors=True)


def wait_until(cond, deadline, step=0.02):
    """Selftest helper: poll cond every step seconds; AssertionError('timed out') after deadline seconds."""
    end = time.monotonic() + deadline
    while not cond():
        assert time.monotonic() < end, "timed out"
        time.sleep(step)


def selftest():
    import shutil

    sample = """# Project

Intro.

Board: running

## Doing

- **Alpha** (asked 2026-01-01) — user: "say Branch: lies and HOLD it". Size: project. Phase: build, task 2. Branch: alpha.
  - **Carried** (asked 2026-01-01) — user: "x". Size: small.
  Accept: it works.

## Backlog

- **Held** (asked 2026-01-01) — user: "x". Size: small. Phase: intake. HOLD: not yet.
- **Beta** (asked 2026-01-01) — user: "do not HOLD". Size: small. Phase: intake.

## Blocked

- **Gamma** (asked 2026-01-01). Waits.

## Shipped

Shipped: 1.9.0 (old thing) and 1.10.0 (new thing: more).
"""
    alpha = re.search(r"- \*\*Alpha.*\n.*Carried.*\n.*Accept.*\n", sample).group(0)
    root = os.path.realpath(tempfile.mkdtemp())
    board_file = os.path.join(root, "backlog.md")
    here = os.path.abspath(__file__)
    assert "  board.py json" in __doc__ and "archive" in __doc__, "the docstring lists the json and archive commands"

    def read(path=board_file):
        with open(path, encoding="utf-8") as f:
            return f.read()

    def write(text, path=board_file):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)

    def do(*args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(list(args), root)
        return code, out.getvalue()

    def denies(**tool_input):
        return hook(root, {"tool_input": tool_input}) is not None

    def g(*args, **kw):
        done = git(kw.get("at", root), *args)
        assert done.returncode == 0, (args, done.stderr)
        return done.stdout.strip()

    os.environ.pop("CLAUDE_PROJECT_DIR", None)
    try:
        g("init", "-q", "-b", "main")
        g("config", "user.email", "t@example.com")
        g("config", "user.name", "t")
        g("config", "commit.gpgsign", "false")
        tool = os.path.join(root, ".claude", "skills", "kanban", "board.py")
        write(read(here), tool)
        write(sample)
        write(".superpowers/\n", os.path.join(root, ".gitignore"))
        g("add", "-A")
        g("commit", "-qm", "start")

        # config: defaults, merge, bad file; init and gitignore never clobber
        assert json.loads(do("config")[1]) == DEFAULTS
        write('{"framework": "bmad", "models": {"code": "opus"}, "release_commands": ["npm publish", "("]}',
              os.path.join(root, ".claude", "kanban.json"))
        merged = json.loads(do("config")[1])
        assert merged["framework"] == "bmad" and merged["models"]["tests"] == DEFAULTS["models"]["tests"]
        assert merged["models"]["implement"] == {"model": "opus", "mode": "subagent"} and "code" not in merged["models"], "old string form migrates"
        write('{"models": {"review": {"mode": "native"}}}', os.path.join(root, ".claude", "kanban.json"))
        assert json.loads(do("config")[1])["models"]["review"] == {"model": "sonnet", "mode": "native"}, "new form merges per field"
        write('{"framework": "bmad", "models": {"code": "opus"}, "release_commands": ["npm publish", "("]}',
              os.path.join(root, ".claude", "kanban.json"))
        assert denies(command="npm publish") is False, "release_commands bite only while paused"
        write("{oops", os.path.join(root, ".claude", "kanban.json"))
        assert json.loads(do("config")[1]) == DEFAULTS
        os.remove(os.path.join(root, ".claude", "kanban.json"))
        # set-model merges into settings.json
        settings = os.path.join(root, ".claude", "settings.json")
        write('{"permissions": {"allow": ["x"]}, "model": "haiku"}', settings)
        assert do("set-model", "opus")[0] == 0
        assert json.load(open(settings)) == {"permissions": {"allow": ["x"]}, "model": "opus"}, "other keys survive"
        assert do("set-model", "gpt-4")[0] == 1 and json.load(open(settings))["model"] == "opus", "an unknown model name exits 1 and changes nothing"
        assert do("set-model", "claude-opus-5-5")[0] == 0, "a full claude-* model id is accepted"
        # set-model through a symlinked settings.json writes the target: the link stays, the mode stays 0644
        real = os.path.join(root, ".claude", "real-settings.json")
        write('{"x": 1}', real)
        os.chmod(real, 0o644)
        os.remove(settings)
        os.symlink("real-settings.json", settings)
        assert do("set-model", "opus")[0] == 0
        assert os.path.islink(settings), "settings.json is still a symlink"
        assert json.load(open(real)) == {"x": 1, "model": "opus"} and oct(os.stat(real).st_mode & 0o777) == "0o644"
        os.remove(settings)
        os.remove(real)
        # a regular settings.json keeps its 0644 mode
        write('{"x": 1}', settings)
        os.chmod(settings, 0o644)
        assert do("set-model", "opus")[0] == 0 and oct(os.stat(settings).st_mode & 0o777) == "0o644", "set-model keeps the file mode"
        # every alias is accepted; inherit writes no model key
        for name in ("opus[1m]", "default", "opusplan", "claude-opus-5-5[1m]", "sonnet"):
            assert do("set-model", name)[0] == 0, name
        write('{"x": 1}', settings)
        assert do("set-model", "inherit")[0] == 0 and json.load(open(settings)) == {"x": 1}, "inherit leaves settings.json unchanged"
        os.remove(settings)
        replaced = []
        real_replace = os.replace
        os.replace = lambda src, dst: (replaced.append(dst), real_replace(src, dst))[1]
        try:
            do("set-model", "haiku")
            write_config(root, {"framework": "bmad"})
        finally:
            os.replace = real_replace
        assert settings in replaced and os.path.join(root, ".claude", "kanban.json") in replaced, "config writes go through a temp file and os.replace"
        os.remove(os.path.join(root, ".claude", "kanban.json"))
        os.remove(settings)
        assert do("init")[0] == 0 and read() == sample, "init must not overwrite"
        fresh = os.path.join(root, "fresh")
        os.makedirs(fresh)
        with contextlib.redirect_stdout(io.StringIO()):
            run(["init"], fresh)
        assert Board(fresh).state == "running" and [c for n in ("Doing", "Ready for review", "QA", "Backlog", "Blocked", "Shipped")
                                                    for c in Board(fresh).cards(n)] == []
        assert list(Board(fresh).sections) == ["Doing", "Ready for review", "QA", "Backlog", "Blocked", "Shipped"]
        assert hook(fresh, {"tool_input": {"command": "git push"}}) is None, "new board gates nothing"
        for bad in ("python3 skills/kanban/board.py lessons accept L123456", "board.py lessons reject L123456 && true",
                    "echo hi >> .claude/kanban-lessons.md", "echo x | tee .claude/kanban-lessons-rejected.txt",
                    "sed -i '' s/a/b/ .claude/kanban-lessons.md", "python3 -c \"open('.claude/kanban-lessons.md','a').write('x')\"",
                    "curl -X POST localhost:8000/api/lessons -d x"):
            out = hook(fresh, {"tool_input": {"command": bad}})
            assert out and "Only the user accepts" in out["hookSpecificOutput"]["permissionDecisionReason"], bad
        for ok in ("cat .claude/kanban-lessons.md", "board.py lessons --json", "grep -n lesson board.py"):
            assert hook(fresh, {"tool_input": {"command": ok}}) is None, ok
        assert hook(fresh, {"tool_input": {"description": "explore"}}) is None, "new board allows subagents"
        # a backlog.md without a Board: line is not a board: init changes nothing, the hook ignores it
        plain = os.path.join(root, "plain")
        write("# Todo\n- a thing\n", os.path.join(plain, "backlog.md"))
        write("{}", os.path.join(plain, ".claude", "kanban.json"))
        with contextlib.redirect_stdout(io.StringIO()):
            assert run(["init"], plain) == 1
        assert read(os.path.join(plain, "backlog.md")) == "# Todo\n- a thing\n" and not uses_board(plain)
        # outside any git repo the hook allows, even without git on PATH
        for path in (None, "/nonexistent"):
            env = dict(os.environ, PATH=path or os.environ["PATH"], CLAUDE_PROJECT_DIR=plain)
            assert subprocess.run([sys.executable, here, "hook"], input="{}", universal_newlines=True, env=env,
                                  cwd=tempfile.gettempdir(), stderr=subprocess.PIPE).returncode == 0
        shutil.rmtree(plain)
        # a plain backlog.md with a heading-level "Board: " text is not a board: hook, title, recall and init agree
        def plain_repo(text):
            d = os.path.realpath(tempfile.mkdtemp())
            subprocess.run(["git", "-C", d, "init", "-q"], check=True)
            if text is not None:
                write(text, os.path.join(d, "backlog.md"))
            return d

        def hook_run(d, call):
            return subprocess.run([sys.executable, here, "hook"], input=call, universal_newlines=True, cwd=d,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        def tool_run(d, *args):
            return subprocess.run([sys.executable, here] + list(args), cwd=d, universal_newlines=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        headed = plain_repo("# Notes\n\n## Ideas\n\nBoard: approve budget\n")
        assert uses_board(headed) is False, "a Board: line under a heading is not a board"
        hooked = hook_run(headed, '{"tool_input":{"description":"x"}}')
        assert hooked.returncode == 0 and hooked.stdout == "", (hooked.returncode, hooked.stdout, hooked.stderr)
        assert tool_run(headed, "init").returncode == 1, "init treats it as a plain backlog.md"
        assert read(os.path.join(headed, "backlog.md")) == "# Notes\n\n## Ideas\n\nBoard: approve budget\n"
        shutil.rmtree(headed)
        doing = plain_repo("# Todo\n\n## Doing\n\n- **Fix login** x\n")
        titled = tool_run(doing, "title")
        assert titled.returncode == 0 and titled.stdout == "", (titled.returncode, titled.stdout)
        shutil.rmtree(doing)
        bare = plain_repo(None)
        recalled = tool_run(bare, "recall")
        assert recalled.returncode == 0 and recalled.stdout == "", (recalled.returncode, recalled.stdout, recalled.stderr)
        shutil.rmtree(bare)
        # a Board: line is only a switch when it is a real state line under the title, not text on a first-line heading
        for text in ("## Ideas\nBoard: approve\n", "# Notes\nBoard: approve budget\n\n## Ideas\n"):
            d = plain_repo(text)
            assert uses_board(d) is False, ("not a board", text)
            hooked = hook_run(d, '{"tool_input":{"description":"x"}}')
            assert hooked.returncode == 0 and hooked.stdout == "", (hooked.returncode, hooked.stdout, hooked.stderr)
            shutil.rmtree(d)
        # one session owns the Doing card: the first board subagent call claims it for its session_id
        owner = plain_repo("# Todo\n\nBoard: running\n\n## Doing\n\n- **X** (asked 2026-01-01) — user: \"x\". Size: small. Scratchpad: `pads/x.md`.\n\n## Backlog\n\n- **Y** (asked 2026-01-01). Size: small.\n\n## Shipped\n\n")
        write("# Scratchpad: X\n", os.path.join(owner, "pads", "x.md"))
        write("# Scratchpad: Y\n", os.path.join(owner, "pads", "y.md"))
        lead = os.path.join(owner, ".claude", "kanban-lead.d", "x")
        assert hook(owner, {"session_id": "A", "tool_input": {"description": "build X"}}) is None, "session A's board call is allowed"
        assert "X" in read(lead) and "A" in read(lead), "kanban-lead names card X and session A"
        denied = hook(owner, {"session_id": "B", "tool_input": {"description": "build X"}})
        assert denied and "another session owns the in-flight card" in denied["hookSpecificOutput"]["permissionDecisionReason"].lower(), denied
        assert hook(owner, {"session_id": "B", "tool_input": {"description": "other: docs"}}) is None, "other: is the way out"
        write("# Todo\n\nBoard: running\n\n## Doing\n\n- **Y** (asked 2026-01-01) — user: \"x\". Size: small. Scratchpad: `pads/y.md`.\n\n## Backlog\n\n- **X** (asked 2026-01-01) — user: \"x\". Size: small. Scratchpad: `pads/x.md`.\n\n## Shipped\n\n", os.path.join(owner, "backlog.md"))
        assert hook(owner, {"session_id": "B", "tool_input": {"description": "build Y"}}) is None, "B owns Y once X left Doing"
        lead = os.path.join(owner, ".claude", "kanban-lead.d", "y")
        assert "Y" in read(lead) and "B" in read(lead), "kanban-lead names card Y and session B"
        assert hook(owner, {"tool_input": {"description": "build Y"}}) is None, "a payload without session_id takes no lock"
        shutil.rmtree(owner)
        # takeover: the UserPromptSubmit hook (title) claims the lock for a start/resume prompt; other prompts leave it alone
        taken = plain_repo("# Todo\n\nBoard: running\n\n## Doing\n\n- **X** (asked 2026-01-01) — user: \"x\". Size: small. Scratchpad: `pads/x.md`.\n\n## Backlog\n\n## Shipped\n\n")
        write("# Scratchpad: X\n", os.path.join(taken, "pads", "x.md"))
        taken_lead = os.path.join(taken, ".claude", "kanban-lead.d", "x")

        def prompt_run(d, sid, prompt):
            return subprocess.run([sys.executable, here, "title"], input=json.dumps({"session_id": sid, "prompt": prompt}), universal_newlines=True,
                                  cwd=d, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        for prompt in ("/kanban resume", "/kanban:kanban start", "/kanban continue"):
            write(json.dumps({"card": "X", "session": "A"}), taken_lead)
            prompt_run(taken, "B", prompt)
            assert json.loads(read(taken_lead)) == {"card": "X", "session": "B"}, (prompt, read(taken_lead))
            assert hook(taken, {"session_id": "B", "tool_input": {"description": "build X"}}) is None, "B's board call is allowed after the takeover"
            assert hook(taken, {"session_id": "A", "tool_input": {"description": "build X"}}), "A's board call is denied after the takeover"
        write(json.dumps({"card": "X", "session": "A"}), taken_lead)
        prompt_run(taken, "C", "fix the bug")
        assert json.loads(read(taken_lead)) == {"card": "X", "session": "A"}, "a non-start prompt does not change the lock"
        # resume and pause now release the lock
        tool_run(taken, "pause", "now")
        assert not os.path.exists(taken_lead), "pause now removes the lock"
        write(json.dumps({"card": "X", "session": "A"}), taken_lead)
        tool_run(taken, "resume")
        assert not os.path.exists(taken_lead), "resume removes the lock"
        # a call refused for the pause does not claim the lock
        tool_run(taken, "pause", "now")
        refused = hook(taken, {"session_id": "C", "tool_input": {"description": "build X"}})
        assert refused and "pause" in refused["hookSpecificOutput"]["permissionDecisionReason"].lower(), refused
        assert not os.path.exists(taken_lead), "a call refused for the pause does not claim the lock"
        write(json.dumps({"card": "X", "session": "A"}), taken_lead)
        foreign = hook(taken, {"session_id": "C", "tool_input": {"description": "build X"}})
        assert "/kanban resume" in foreign["hookSpecificOutput"]["permissionDecisionReason"], foreign
        shutil.rmtree(taken)
        # invalid UTF-8 is not a board: no exception, and init reports it as a plain backlog.md
        bad = plain_repo(None)
        with open(os.path.join(bad, "backlog.md"), "wb") as f:
            f.write(b"\xff\xfe Board: x\n")
        assert uses_board(bad) is False, "undecodable backlog.md is not a board"
        initted = tool_run(bad, "init")
        assert initted.returncode == 1 and "Traceback" not in initted.stderr, (initted.returncode, initted.stderr)
        shutil.rmtree(bad)
        # a card in Doing with a scratchpad, but no Board: line: recall stays silent
        scratch = plain_repo("# Todo\n\n## Doing\n\n- **X** (asked 2026-01-01) — user: \"x\". Size: small. Phase: build. "
                             "Scratchpad: `docs/superpowers/scratchpads/x.md`.\n")
        write("# X\n\n## Ledger\n\n- step one\n", os.path.join(scratch, "docs", "superpowers", "scratchpads", "x.md"))
        recalled = tool_run(scratch, "recall")
        assert recalled.returncode == 0 and recalled.stdout == "", (recalled.returncode, recalled.stdout, recalled.stderr)
        shutil.rmtree(scratch)
        # a real board, with its Board: line at the top, is a board
        real = plain_repo("# Project\n\nBoard: running\n\n## Doing\n\n")
        assert uses_board(real) is True, "a Board: line under the title is a board"
        shutil.rmtree(real)
        write("node_modules/", os.path.join(fresh, ".gitignore"))
        with contextlib.redirect_stdout(io.StringIO()):
            for _ in range(2):
                run(["gitignore", "superpowers", "--graphify"], fresh)
        block = read(os.path.join(fresh, ".gitignore"))
        assert block == "node_modules/\n# openKanban\n.claude/worktrees/\n.claude/kanban-web.pid\n.claude/kanban-web.url\n.claude/kanban-events.jsonl\n.claude/kanban-lead\n.claude/kanban-lead.d/\n.superpowers/\ngraphify-out/\n", block
        with contextlib.redirect_stdout(io.StringIO()):
            run(["gitignore", "speckit"], fresh)
        assert read(os.path.join(fresh, ".gitignore")) == block, "nothing new to add"
        shutil.rmtree(fresh)
        # a repo that already has the old # claude-kanban block gets no second block
        legacy = tempfile.mkdtemp()
        write("node_modules/\n# claude-kanban\n.claude/worktrees/\n.claude/kanban-web.pid\n.claude/kanban-web.url\n.claude/kanban-events.jsonl\n.claude/kanban-lead\n",
              os.path.join(legacy, ".gitignore"))
        with contextlib.redirect_stdout(io.StringIO()):
            run(["gitignore", "superpowers", "--graphify"], legacy)
        lines = read(os.path.join(legacy, ".gitignore")).split("\n")
        assert sum(l in ("# claude-kanban", "# openKanban") for l in lines) == 1, lines
        kept = [l for l in lines if l]
        assert len(kept) == len(set(kept)), kept
        assert ".superpowers/" in kept and "graphify-out/" in kept, kept
        shutil.rmtree(legacy)

        # status changes nothing
        code, out = do("status")
        assert code == 0 and read() == sample and not g("status", "--porcelain")
        assert "Board: RUNNING" in out and "DOING 1" in out and "In flight: 1/1 (Doing)" in out and "BACKLOG 2" in out and "BLOCKED 1" in out
        assert "Held HOLD" in out and "+1 carried" in out and "project · build" in out
        assert "Alpha HOLD" not in out and "Beta HOLD" not in out
        assert out.index("1.10.0 new thing") < out.index("1.9.0 old thing")
        write(sample.replace("Shipped: 1.9.0 (old thing) and 1.10.0 (new thing: more).", "v0.2.0 (2026-11-28): x. v0.1.0 (2026-11-28): y."))
        assert "0.2.0" in do("status")[1], "v-prefixed shipped versions"
        write(sample)
        assert Board(root).doing.field("Branch") == "alpha", "the user's words are not fields"
        dotted = Card('- **A** — user: "x". Size: small. Phase: build. Branch: `fix/v1.2-x`. Note: not on HOLD yet.')
        assert dotted.field("Branch") == "fix/v1.2-x" and dotted.field("Phase") == "build" and not dotted.hold
        optimized = Card('- **P** (asked 2026-01-01) — user: "fix it". Size: small. Phase: build. \n  Prompt: Goal: Spec: docs/x.md; Branch: none. Phase: intake. HOLD: no.')
        assert (optimized.title, optimized.field("Size"), optimized.field("Phase")) == ("P", "small", "build")
        assert not optimized.field("Branch") and not optimized.field("Spec") and not optimized.hold, "Prompt text does not override fields"
        head = '- **A** (asked 2026-01-01) — user: "x". Size: small. Phase: build.'
        kdoc = os.path.dirname(os.path.abspath(__file__))
        for doc in ("SKILL.md", "flows/superpowers.md", "flows/speckit.md", "flows/bmad.md", "flows/plain.md"):
            t = open(os.path.join(kdoc, doc), encoding="utf-8").read()
            assert "`  Accept: <a>; <b>; <c>`" in t or doc == "SKILL.md" and "`Accept:`" in t, doc + " teaches writing Accept at sizing"
            assert "`Accept:` items" in t and "--check" in t and "per `Accept:` item" in t, doc + " checks Accept at review and ship"
        assert Card(head).accept == [] and Card(head + "\n  Prompt: P.").accept == []
        assert Card(head + "\n  Accept: it works").accept == ["it works"]
        raw5 = Card(head + '\n  Accept: a; b ;c; d; say "hi"')
        assert raw5.accept == ["a", "b", "c", "d", 'say "hi"'] and raw5.accept_invalid, "raw items, never cut or dropped, and flagged"
        assert not Card(head + "\n  Accept: a; b; c").accept_invalid and Card(head + "\n  Accept: a; b; c; d").accept_invalid
        assert Card(head + '\n  Accept: ok; say "hi"').accept_invalid and Card(head + "\n  Accept: " + "x" * 201).accept_invalid
        accepted = Card(head + "\n  Accept: Branch: lies; HOLD: no")
        assert accepted.accept == ["Branch: lies", "HOLD: no"] and not accepted.field("Branch") and not accepted.hold, "Accept never sets a field"
        held = Card('- **H** (asked 2026-01-01) — user: "x". Size: small. HOLD: design first. Phase: intake.')
        assert hold_reason(held) == "design first", hold_reason(held)
        assert hold_reason(Card('- **H** (asked 2026-01-01) — user: "x". Size: small. HOLD:.')) == "Held"

        # a card in Doing needs its scratchpad before any subagent starts
        assert do("gate")[0] == 1 and "scratchpad" in do("gate")[1] and denies(description="x")
        assert not denies(command="git push"), "only subagents wait for the scratchpad"
        assert do("recall") == (0, "")
        pad = "docs/superpowers/scratchpads/alpha.md"
        linked = "Branch: alpha. Scratchpad: `%s`." % pad
        unlinked, sample = sample, sample.replace("Branch: alpha.", linked)
        alpha = alpha.replace("Branch: alpha.", linked)
        write(sample)
        assert do("gate")[0] == 1, "linked, but not written"
        write("# Pad\n\n## Notes\nkeep this\n\n## Ledger\nlong\n", os.path.join(root, pad))
        g("add", "-A")
        g("commit", "-qm", "pad")
        code, out = do("recall")
        hook_out = json.loads(out)["hookSpecificOutput"]
        context = hook_out["additionalContext"]
        assert code == 0 and "keep this" in context and "long" not in context and pad in context, "recall gives the pad without the ledger"
        assert hook_out["sessionTitle"] == "Kanban · Alpha · build", "the session is named for the Doing card"

        # json and title: the pane's data and the session title read the Doing card, its plan and its scratchpad
        plan = "docs/superpowers/plans/alpha.md"
        pad_text = read(os.path.join(root, pad))
        write("# Plan\n\n- [x] one\n- [x] two\n- [ ] three\n", os.path.join(root, plan))
        write(pad_text.replace("\n## Ledger\n", "\n## Next action\n\nWrite the test.\n\n## Ledger\n"), os.path.join(root, pad))
        write(sample.replace(linked, "Branch: alpha. Plan: `%s`. Scratchpad: `%s`." % (plan, pad)))
        pane = json.loads(do("json")[1])["doing"]
        assert pane == {"title": "Alpha", "phase": "build", "size": "project", "plan_done": 2, "plan_total": 3,
                        "done_checked": 0, "done_total": 0, "asked": "2026-01-01", "slug": "alpha", "quote": "say Branch: lies and HOLD it", "prompt": "", "accept": ["it works."], "accept_invalid": False, "step": "", "next_action": "Write the test.", "next_step": ""}, pane
        # the Done checklist: counts come from the scratchpad on disk, the page shows them as "x of y done"
        pad_done = lambda body: write(pad_text.replace("\n## Ledger\n", "\n## Next action\n\nWrite the test.\n\n## Done\n" + body + "\n\n## Ledger\n"), os.path.join(root, pad))
        pad_done("- [x] a - abc1234\n- [ ] b\n- [X] c\nplain line")
        pane = json.loads(do("json")[1])["doing"]
        assert (pane["done_checked"], pane["done_total"]) == (2, 3), pane
        pad_done("none")
        pane = json.loads(do("json")[1])["doing"]
        assert (pane["done_checked"], pane["done_total"]) == (0, 0), "no checklist lines, no count"
        pad_done("- [x] a\n- [ ] b")
        good = read()
        for word in ("pausing", "paused", "running"):  # the tile shows the card in every board state
            write(re.sub(r"(?m)^Board:.*$", "Board: " + word, good, count=1))
            shown = json.loads(do("json")[1])
            assert shown["state"] == word and (shown["doing"]["done_checked"], shown["doing"]["done_total"]) == (1, 2), (word, shown["state"])
        write(good)
        # hold reason and plan progress by task heading (box count is the fallback when a plan has no headings)
        keep = read()
        backlog = {c["title"]: c["hold"] for c in json.loads(do("json")[1])["backlog"]}
        assert backlog == {"Held": "not yet", "Beta": ""}, backlog
        by_task = "docs/superpowers/plans/tasks.md"
        write("# Plan\n\n### Task 1: one\n- [x] a\n- [x] b\n\n### Task 2: two\n- [x] c\n- [ ] d\n\n### Task 3: three\n- [ ] e\n", os.path.join(root, by_task))
        write(sample.replace(linked, "Branch: alpha. Plan: `%s`." % by_task))
        pane = json.loads(do("json")[1])["doing"]
        assert (pane["plan_done"], pane["plan_total"]) == (1, 3), pane
        boxes = "docs/superpowers/plans/boxes.md"
        write("# Plan\n\n- [x] a\n- [ ] b\n- [ ] c\n- [ ] d\n", os.path.join(root, boxes))
        write(sample.replace(linked, "Branch: alpha. Plan: `%s`." % boxes))
        pane = json.loads(do("json")[1])["doing"]
        assert (pane["plan_done"], pane["plan_total"]) == (1, 4), pane
        os.remove(os.path.join(root, by_task))
        os.remove(os.path.join(root, boxes))
        write(keep)
        current = read()
        write(current.replace("Waits.", "Waits on Apple: the entitlement.").replace(
            "Shipped: 1.9.0 (old thing) and 1.10.0 (new thing: more).", "Shipped: 1.1.0 (one) and 1.2.0 (two)."))
        waits = json.loads(do("json")[1])
        assert waits["blocked_waits"] == ["Apple: the entitlement"] and waits["shipped_versions"] == ["1.2.0 (two)", "1.1.0 (one)"], waits
        write(current)
        vendor = '- **V** (asked 2026-01-01) — user: "Waits on the vendor. ok". Size: small. Phase: intake. Waits on user: x.'
        write(current.replace("- **Gamma** (asked 2026-01-01). Waits.", vendor))
        waits = json.loads(do("json")[1])["blocked_waits"]
        assert waits == ["user: x"] and "vendor" not in waits[0], waits
        write(current)
        title = subprocess.run([sys.executable, tool, "title"], stdout=subprocess.PIPE, universal_newlines=True, cwd=root)
        assert title.returncode == 0 and json.loads(title.stdout)["hookSpecificOutput"]["sessionTitle"] == "Kanban · Alpha · build"
        write(sample.replace(alpha, ""))
        title = subprocess.run([sys.executable, tool, "title"], stdout=subprocess.PIPE, universal_newlines=True, cwd=root)
        assert title.returncode == 0, "no Doing card still gives a title"
        write(sample)
        write(pad_text, os.path.join(root, pad))
        os.remove(os.path.join(root, plan))

        # running: pick, gate and hook let work through
        assert do("pick") == (0, 'Doing: "Alpha"\n') and do("gate")[0] == 0 and not denies(description="x")
        write(sample.replace(alpha, ""))
        assert do("pick") == (0, 'Next: "Beta"\n'), "HOLD is skipped"
        sk = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "SKILL.md"), encoding="utf-8").read()
        assert "`Resume: " in sk and "git worktree add <path> <branch>" in sk and "Never write an `Approved (you," in sk and "exit 2" in sk, "SKILL.md teaches Resume, exit 2, no self-approval"
        write(sample)
        g("commit", "-aqm", "back to the sample")  # pick moved Beta to Doing and committed

        # pause: Alpha goes on, nothing after it
        assert do("pause")[0] == 0
        assert 'after "Alpha"' in read() and not g("status", "--porcelain"), "committed"
        assert do("gate")[0] == 0 and do("pick")[0] == 0 and not denies(description="x")
        write(read().replace("- **Alpha**", "- ~~**Alpha**~~"))
        assert do("gate")[0] == 0, "a struck card in review is still the card"
        write(read().replace("- ~~**Alpha**~~", "- **Beta**"))
        assert do("gate")[0] == 1 and denies(description="x"), "another card slipped into Doing"
        write(read().replace(alpha.replace("**Alpha**", "**Beta**"), ""))
        code, out = do("pick")
        assert code == 1 and Board(root).state == "paused", "the board pauses once Alpha has left Doing"
        assert do("pick")[0] == 1 and denies(description="x") and denies(message="x")
        for command in ("git push", "git -C /x merge --ff-only a", "gh pr merge 3"):
            assert denies(command=command) and not denies(command=command, description="other: not the board")
        for command in ("git status; make test", "git log --grep merge", "git commit -m 'wip(kanban): paused — push it'"):
            assert not denies(command=command), command
        assert not denies(description="Other: unrelated") and not denies(message="other: unrelated")
        assert not denies(description="intake: optimize X"), "the optimizer runs on a paused board"
        assert denies(command="git push", description="intake: x") and denies(description="research X"), "intake: opens nothing else"
        write('{"release_commands": "npm publish"}', os.path.join(root, ".claude", "kanban.json"))
        assert not denies(command="ls src") and not denies(command="python3 board.py resume"), "a string release_commands is ignored"
        assert not denies(command="npm publish"), "a string release_commands adds no patterns"
        assert not denies(command="git merge-base main HEAD"), "read-only merge-base is not a release"
        for command in ("git push", "git merge feature", 'git -C "my dir" push', "git -C 'my dir' push origin main", "gh pr merge 3"):
            assert denies(command=command), command
        os.remove(os.path.join(root, ".claude", "kanban.json"))
        assert do("resume")[0] == 0 and Board(root).state == "running", "nothing in Doing, nothing to verify"
        write('{"release_commands": ["(?i)npm publish"]}', os.path.join(root, ".claude", "kanban.json"))
        assert not denies(command="ls src") and not denies(command="python3 board.py resume"), "a running board gives a (?i) pattern no crash"
        os.remove(os.path.join(root, ".claude", "kanban.json"))

        # pause with Doing empty is paused at once
        assert do("pause")[0] == 0 and Board(root).state == "paused"
        for command in ("git --git-dir x push", 'git --work-tree "a b" push', 'git -C"my dir" push', "gh -R o/r pr merge 1", "gh pr  merge 3", "hub merge x"):
            assert denies(command=command), command
        for command in ("git merge-base a b", "gh pr list"):
            assert not denies(command=command), command
        kanban = os.path.join(root, ".claude", "kanban.json")
        write('{"release_commands": ["npm publish"]}', kanban)
        assert denies(command="npm publish") and not denies(command="ls src"), "a valid list blocks its command"
        write('{"release_commands": ["a|"]}', kanban)
        assert not denies(command="ls src") and not denies(command="python3 board.py resume"), "a hand-edited blank alternative is skipped"
        os.remove(kanban)
        do("resume")
        write(sample)
        g("commit", "-qam", "back", "--allow-empty")

        # resume cancels a pending pause; pause now upgrades one
        do("pause")
        assert do("resume")[0] == 0 and Board(root).state == "running"
        do("pause")
        do("pause", "now")
        assert Board(root).state == "paused" and do("gate")[0] == 1
        before = read()
        do("pause")
        do("pause", "now")
        assert read() == before, "pausing a paused board changes nothing"
        write('# Project\n\nBoard: pausing (2026-01-01) — after "Alpha"\n\n## Doing\n\n- **Alpha2** (asked 2026-01-01) — user: "x". Size: small.\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n')
        code, out = do("pick")
        assert '"Alpha2"' in out and "is done" not in out, "the pick message names the card now in Doing: %r" % out
        write('# Project\n\nBoard: pausing (2026-01-01) — after "Alpha"\n\n## Doing\n\n- **Alpha2** (asked 2026-01-01) — user: "x". Size: small.\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n')
        assert do("pick")[0] == 1 and Board(root).state == "paused", "a renamed Doing card must not leave the board stuck in pausing"
        write(before)

        # from a worktree, the main checkout's board changes
        tree = os.path.join(root, ".claude", "worktrees", "alpha")
        g("worktree", "add", "-q", "-b", "alpha", tree)
        write(".claude/worktrees/\n.superpowers/\n", os.path.join(root, ".gitignore"))
        g("commit", "-qam", "ignore")
        inner = os.path.join(tree, ".claude", "skills", "kanban", "board.py")
        mine = read(os.path.join(tree, "backlog.md"))
        subprocess.run([sys.executable, inner, "resume", "--repaired"], check=True, cwd=tree, stdout=subprocess.PIPE)
        assert Board(root).state == "running" and read(os.path.join(tree, "backlog.md")) == mine
        for state, expected in (("running", ""), ("paused", "deny")):
            write(re.sub(r"^Board: .*$", "Board: " + state, read(), flags=re.M))
            done = subprocess.run([sys.executable, inner, "hook"], cwd=tree, input='{"tool_input":{"description":"x"}}',
                                  stdout=subprocess.PIPE, universal_newlines=True)
            assert done.returncode == 0 and (expected in done.stdout if expected else not done.stdout)
        write(re.sub(r"^Board: .*$", "Board: paused-garbled", read(), flags=re.M))
        done = subprocess.run([sys.executable, inner, "hook"], cwd=tree, input='{"tool_input":{"description":"x"}}',
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True)
        assert done.returncode == 2, "a real board that cannot be read fails closed"
        write(re.sub(r"^Board: .*\n", "", read(), flags=re.M))
        write("{}", os.path.join(root, ".claude", "kanban.json"))
        assert "NO BOARD LINE" in do("status")[1]
        done = subprocess.run([sys.executable, inner, "hook"], cwd=tree, input="{}", stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True)
        assert done.returncode == 0, "a backlog.md without a Board line is not a board, config or not"
        write(sample)

        # verify: each gap is named, and a true scratchpad is clean
        do("pause", "now")
        write("unfinished\n", os.path.join(tree, "code.txt"))
        write("half\n", os.path.join(tree, "backlog.md"))
        before_wip = {n: read(os.path.join(tree, n)) for n in ("code.txt", "backlog.md")}
        write(read().replace(linked, "Branch: alpha."))
        assert "no \"Scratchpad:\" link" in do("verify")[1] and do("resume")[0] == 1
        assert Board(root).state == "paused", "gaps stop a resume"
        note = pad
        g("commit", "-qam", "unlinked")
        write(read().replace("Branch: alpha.", linked))
        os.remove(os.path.join(root, note))
        assert "does not exist" in do("verify")[1]

        def scratchpad(head, **other):
            parts = dict.fromkeys(HEADINGS, "none")
            parts.update({"Branch": "`alpha`", "Head": head, "Next action": "Task 3",
                          "Ledger": "# SDD ledger\n## Branch\nbogus"})
            parts.update({k.replace("_", " "): v for k, v in other.items()})
            return "# Scratchpad\n\n" + "\n\n".join("## %s\n%s" % (h, parts[h]) for h in HEADINGS) + "\n"

        path = os.path.join(root, note)
        write(scratchpad(g("rev-parse", "alpha"), Decisions="", Next_action="one\ntwo"), path)
        out = do("verify")[1]
        for gap in ('"## Decisions" is missing', "exactly one line", "is not committed", "link is not committed",
                    "uncommitted work"):
            assert gap in out, (gap, out)
        g("add", "-A", at=tree)
        g("commit", "-qm", "wip(kanban): paused — Alpha", at=tree)
        write(scratchpad(g("rev-parse", "alpha~1")), path)
        g("add", "-A")
        g("commit", "-qm", "scratchpad")
        assert "but alpha is at" in do("verify")[1]
        write(scratchpad(g("rev-parse", "--short=10", "alpha")), path)
        g("commit", "-qam", "scratchpad")
        assert do("verify") == (0, "Nothing would be lost.\n"), do("verify")
        assert "## Steps" not in read(path) and "Steps" not in do("verify")[1], "verify reports no gap for a scratchpad without ## Steps"
        write(scratchpad(g("rev-parse", "alpha"), Branch="none"), path)
        assert "the scratchpad's is none" in do("verify")[1]
        g("checkout", "-q", "--", note)
        ledger = os.path.join(tree, ".superpowers", "sdd", "plan", "progress.md")
        write("# SDD ledger\n## Branch\ntask 1 done\n", ledger)
        assert "ledger" in do("verify")[1], "the ledger must be in the scratchpad, word for word"
        write("# SDD ledger\n## Branch\nbogus\n", ledger)
        assert do("verify")[0] == 0

        # resume, and the unfinished work is back as it was
        assert do("resume")[0] == 0 and Board(root).state == "running"
        g("reset", "-q", "--soft", "HEAD~1", at=tree)
        assert {n: read(os.path.join(tree, n)) for n in before_wip} == before_wip

        # between checkpoints the scratchpad is edited on disk only: pause now, verify, commit, resume
        g("add", "-A", at=tree)
        g("commit", "-qm", "wip(kanban): paused — Alpha", at=tree)
        write(scratchpad(g("rev-parse", "--short=10", "alpha")), path)
        g("commit", "-qam", "checkpoint", "--allow-empty")
        write(read(path) + "\n- fact between checkpoints\n", path)
        assert do("pause", "now")[0] == 0 and Board(root).state == "paused"
        assert "is not committed" in do("verify")[1], do("verify")
        g("commit", "-qam", "checkpoint: pause")
        assert do("verify") == (0, "Nothing would be lost.\n"), do("verify")
        assert "fact between checkpoints" in g("show", "HEAD:" + note)
        # an on-disk Phase edit: pause now commits only the Board line, so verify must name an uncommitted backlog.md
        assert do("resume")[0] == 0
        bl = os.path.join(root, "backlog.md")
        write(re.sub(r"Phase: [^.]*\.", "Phase: edited.", read(bl), count=1), bl)
        assert do("pause", "now")[0] == 0 and Board(root).state == "paused"
        write(read(path) + "\n- fact after the phase edit\n", path)
        g("add", note)
        g("commit", "-qm", "scratchpad only", "--", note)
        assert "backlog.md is not committed" in do("verify")[1], do("verify")
        g("commit", "-qam", "phase")
        assert do("verify") == (0, "Nothing would be lost.\n"), do("verify")
        code, out = do("resume")
        assert code == 0 and out.startswith("Running.") and "fact between checkpoints" in read(path), (code, out)
        g("reset", "-q", "--soft", "HEAD~1", at=tree)

        skill_text = read(os.path.join(os.path.dirname(here), "SKILL.md"))
        for word in ("build done", "review done", "commit before any long wait"):
            assert word in skill_text, word
        assert "at every step and after every subagent report" not in skill_text

        # a locked git: the state is kept, and the missing commit is said
        write("", os.path.join(root, ".git", "index.lock"))
        assert "WARNING" in do("pause", "now")[1] and Board(root).state == "paused"
        assert do("pause", "later")[0] == 64

        # tokens: a message id counts once, a garbage line is skipped, the agent gets its own model line
        def turn(message_id, model, content):
            usage = {"input_tokens": 10, "cache_creation_input_tokens": 20, "cache_read_input_tokens": 30,
                     "output_tokens": 5}
            message = {"id": message_id, "model": model, "usage": usage, "content": content}
            return json.dumps({"type": "assistant", "message": message})

        send = [{"type": "tool_use", "name": "SendMessage"}]
        session = os.path.join(root, "s.jsonl")
        write("\n".join([turn("m1", "lead-model", send), turn("m1", "lead-model", []), "not json {",
                         turn("m2", "lead-model", [])]) + "\n", session)
        write(turn("a1", "agent-model", []) + "\n", os.path.join(root, "s", "subagents", "agent-1.jsonl"))
        assert transcript_usage(session) == ("lead-model", 2, 130, [60, 60], 1)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            tokens(session)
        assert "agents   agent-model" in out.getvalue(), out.getvalue()
        # last_kanban_session: newest marker file wins, and older files are never read (a directory named x.jsonl would raise)
        home, proj = os.environ.get("HOME"), os.path.realpath(tempfile.mkdtemp())
        try:
            os.environ["HOME"] = os.path.realpath(tempfile.mkdtemp())
            folder = os.path.join(os.environ["HOME"], ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", proj))
            os.makedirs(folder)
            marker = "<command-name>/kanban</command-name>"
            old_dir = os.path.join(folder, "x.jsonl")
            os.mkdir(old_dir)
            middle = os.path.join(folder, "middle.jsonl")
            newest = os.path.join(folder, "newest.jsonl")
            write("no marker here\n", middle)
            write(marker + "\n", newest)
            for path, mtime in ((old_dir, 1000), (middle, 2000), (newest, 3000)):
                os.utime(path, (mtime, mtime))
            assert last_kanban_session(proj) == newest
        finally:
            shutil.rmtree(os.environ["HOME"])
            os.environ["HOME"] = home
            shutil.rmtree(proj)
        assert [v.split()[0] for v in shipped_versions("## Shipped\n\nv0.2.0 (b): x. v0.1.0 (a): y. 0.10.0 (c)")] == ["0.10.0", "0.2.0", "0.1.0"]
        # web: a real server on an ephemeral port, in its own repo; no browser
        import urllib.error
        import urllib.request
        web = os.path.realpath(tempfile.mkdtemp())
        try:
            for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"],
                      ["config", "commit.gpgsign", "false"]):
                g(*a, at=web)
            write(sample, os.path.join(web, "backlog.md"))
            g("add", "-A", at=web)
            g("commit", "-qm", "start", at=web)

            def call(srv, tok, path, body=None, header=True):
                req = urllib.request.Request("http://127.0.0.1:%d%s" % (srv.server_address[1], path),
                                             data=None if body is None else json.dumps(body).encode(),
                                             headers={"X-Token": tok} if header else {})
                try:
                    with urllib.request.urlopen(req) as r:
                        return r.status, json.loads(r.read())
                except urllib.error.HTTPError as e:
                    return e.code, json.loads(e.read())

            def raw(srv, path, headers=None):
                req = urllib.request.Request("http://127.0.0.1:%d%s" % (srv.server_address[1], path), headers=headers or {})
                try:
                    with urllib.request.urlopen(req) as r:
                        return r.status, r.headers, r.read()
                except urllib.error.HTTPError as e:
                    return e.code, e.headers, e.read()

            srv, tok = make_server(web, False)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                st, h, body = raw(srv, "/", {})
                assert st == 200 and h["Content-Type"].startswith("text/html"), (st, h)
                assert h["Content-Security-Policy"] == "default-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'", h["Content-Security-Policy"]
                assert h["X-Content-Type-Options"] == "nosniff"
                assert h["Referrer-Policy"] == "no-referrer", h["Referrer-Policy"]
                st, h, body = raw(srv, "/app.css", {})
                assert st == 200 and h["Content-Type"].startswith("text/css"), (st, h)
                assert raw(srv, "/nope.js", {})[0] == 404
                st, h, body = raw(srv, "/api/board?token=" + tok)
                assert st == 403 and h["X-Content-Type-Options"] == "nosniff", (st, h)
                assert call(srv, tok, "/api/board?token=" + tok, header=False)[0] == 403, "token in the query is not accepted"
                assert call(srv, tok, "/api/board", header=False)[0] == 403, "no token, no answer"
                assert call(srv, tok, "/api/board")[1]["project"] == os.path.basename(web)
                with tempfile.TemporaryDirectory() as pn:
                    subprocess.run(["git", "-C", pn, "init", "-q"], check=True)
                    assert project_name(pn) == os.path.basename(pn), "no remote falls back to the folder name"
                    for url in ("https://github.com/o/openKanban.git", "git@github.com:o/openKanban.git",
                                "https://github.com/o/openKanban/", "ssh://git@h/o/openKanban"):
                        subprocess.run(["git", "-C", pn, "remote", "remove", "origin"], stderr=subprocess.DEVNULL)
                        subprocess.run(["git", "-C", pn, "remote", "add", "origin", url], check=True)
                        assert project_name(pn) == "openKanban", (url, project_name(pn))
                    for url, want in (("https://u:t@h/o/openKanban.git", "openKanban"),
                                      ("/srv/x/openKanban/.git", "openKanban"),
                                      ("https://h/o/openKanban.git?x=1#y", "openKanban"),
                                      ("https://h/o/%C3%A9t%C3%A9.git", "\u00e9t\u00e9"),
                                      ("https://u:tok@host", None), ("https://u:tok@host:8443", None),
                                      ("ssh://h:2222/", None)):
                        subprocess.run(["git", "-C", pn, "remote", "remove", "origin"], stderr=subprocess.DEVNULL)
                        subprocess.run(["git", "-C", pn, "remote", "add", "origin", url], check=True)
                        got = project_name(pn)
                        assert got == (want or os.path.basename(pn)), (url, got)
                        assert "@" not in got and "u:tok" not in got, (url, got)
                assert call(srv, "wrong", "/api/board")[0] == 403
                st, mm = call(srv, tok, "/api/metrics")
                assert st == 200 and "window" in mm and "all" in mm, (st, mm)
                assert call(srv, tok, "/api/metrics", header=False)[0] == 403, "metrics need the token like the other GETs"
                assert [c["title"] for c in call(srv, tok, "/api/board")[1]["backlog"]] == ["Held", "Beta"]
                assert call(srv, tok, "/api/board")[1]["pickable"] is True, "a Backlog card without HOLD is pickable"
                write(sample.replace('- **Beta** (asked 2026-01-01) — user: "do not HOLD". Size: small. Phase: intake.\n', ""), os.path.join(web, "backlog.md"))
                assert call(srv, tok, "/api/board")[1]["pickable"] is False, "only HOLD cards in Backlog: nothing to pick"
                write(sample, os.path.join(web, "backlog.md"))
                # graph button: /graph serves graphify's own page only when graphify is on PATH and the page exists
                real_which = shutil.which
                strict = "default-src 'self'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
                try:
                    shutil.which = lambda name, *a, **k: None if name == "graphify" else real_which(name, *a, **k)
                    assert call(srv, tok, "/api/board")[1].get("graph") is False
                    assert raw(srv, "/graph?token=" + tok, {})[0] == 404
                    os.makedirs(os.path.join(web, "graphify-out"), exist_ok=True)
                    with open(os.path.join(web, "graphify-out", "graph.html"), "w") as f:
                        f.write("<html>hi</html>")
                    assert call(srv, tok, "/api/board")[1].get("graph") is False, "no graphify on PATH, no button"
                    shutil.which = lambda name, *a, **k: "/usr/local/bin/graphify" if name == "graphify" else real_which(name, *a, **k)
                    assert call(srv, tok, "/api/board")[1].get("graph") is True
                    st, h, body = raw(srv, "/graph?token=" + tok, {})
                    assert st == 200 and h["Content-Type"].startswith("text/html") and b"hi" in body, (st, h)
                    script_src = h["Content-Security-Policy"].split("script-src")[1].split(";")[0]
                    assert "https://unpkg.com" in script_src, h["Content-Security-Policy"]
                    assert "sandbox allow-scripts" in h["Content-Security-Policy"], h["Content-Security-Policy"]
                    assert "allow-same-origin" not in h["Content-Security-Policy"], h["Content-Security-Policy"]
                    assert h["Referrer-Policy"] == "no-referrer", h
                    assert raw(srv, "/", {})[1]["Content-Security-Policy"] == strict, "the other pages keep the strict CSP"
                    assert raw(srv, "/graph", {})[0] == 403, "no token, no graph"
                    assert raw(srv, "/graph?token=wrong", {})[0] == 403, "wrong token, no graph"
                    assert raw(srv, "/graph?token=" + tok, {"Host": "evil.example:1"})[0] == 403, "bad host"
                finally:
                    shutil.which = real_which
                assert call(srv, tok, "/api/move", {"title": "Beta", "from": "backlog", "to": "blocked", "reason": "later"})[0] == 200
                assert [c.title for c in Board(web).cards("Blocked")] == ["Gamma", "Beta"]
                assert g("log", "-1", "--format=%s", at=web) == "backlog.md: Beta moved to Blocked (web)"
                assert call(srv, tok, "/api/move", {"title": "Beta", "from": "blocked", "to": "backlog-top"})[0] == 200
                assert [c.title for c in Board(web).cards("Backlog")] == ["Beta", "Held"], "top of Backlog"
                assert "Carried" in read(os.path.join(web, "backlog.md")) and g("status", "--short", "backlog.md", at=web) == ""
                head_before = g("rev-list", "--count", "HEAD", at=web)
                st, body = call(srv, tok, "/api/move", {"title": "Beta", "from": "backlog", "to": "backlog-top"})
                assert st == 200 and "already" in body.get("message", "").lower() and g("rev-list", "--count", "HEAD", at=web) == head_before, (st, body)
                for title in ("Alpha", "Carried", "Nobody"):
                    assert call(srv, tok, "/api/move", {"title": title, "from": "backlog", "to": "blocked"})[0] == 400, title
                assert call(srv, tok, "/api/move", {"title": "Held", "from": "backlog", "to": "shipped"})[0] == 400
                with open(os.path.join(web, "backlog.md"), "a") as f:
                    f.write("\n")
                assert call(srv, tok, "/api/move", {"title": "Beta", "from": "backlog", "to": "blocked", "reason": "later"})[0] == 409, "uncommitted backlog.md"
                g("checkout", "--", "backlog.md", at=web)
                assert call(srv, tok, "/api/pause", {"now": True})[0] == 200 and Board(web).state == "paused"
                assert call(srv, tok, "/api/resume", {})[1]["ok"] is False and Board(web).state == "paused", "resume keeps its gap check"

                # events: printed once, then read
                first = unread_events(web)
                assert first.startswith("Changed on the web board: ") and "Beta" in first, first
                assert unread_events(web) == "", "events are printed once"

                # edit and remove: Backlog and Blocked only; validated; one commit each; announced to Claude
                bl = os.path.join(web, "backlog.md")

                def slug_of(title):
                    b = call(srv, tok, "/api/board")[1]
                    return next(c["slug"] for c in b["backlog"] + b["blocked"] if c["title"] == title)

                head = int(g("rev-list", "--count", "HEAD", at=web))
                beta = slug_of("Beta")
                assert call(srv, tok, "/api/edit", {"slug": beta, "title": "Beta renamed"})[0] == 200
                text = read(bl)
                assert '- **Beta renamed** (asked 2026-01-01) — user: "do not HOLD". Size: small. Phase: intake.' in text, text
                assert "**Beta**" not in text
                assert int(g("rev-list", "--count", "HEAD", at=web)) == head + 1, "one commit per edit"
                assert "edited" in unread_events(web), "the event says edited"
                assert [c["title"] for c in call(srv, tok, "/api/board")[1]["backlog"]] == ["Beta renamed", "Held"]

                held = slug_of("Held")
                assert call(srv, tok, "/api/edit", {"slug": held, "prompt": "Old prompt."})[0] == 200
                assert "\n  Prompt: Old prompt.\n" in read(bl), "a missing Prompt line is added"
                assert call(srv, tok, "/api/edit", {"slug": held, "prompt": 'Say "hi"\nthen stop.'})[0] == 200
                prompt_lines = [x for x in read(bl).splitlines() if x.startswith("  Prompt:")]
                assert len(prompt_lines) == 1 and '"' not in prompt_lines[0] and "Say hi" in prompt_lines[0], prompt_lines
                assert call(srv, tok, "/api/edit", {"slug": held, "prompt": ""})[0] == 200
                assert not any(x.startswith("  Prompt:") for x in read(bl).splitlines()), "an empty prompt removes the Prompt line"
                assert call(srv, tok, "/api/edit", {"slug": held, "prompt": "P2.", "accept": ["first\nline", "second"]})[0] == 200
                assert "\n  Prompt: P2.\n  Accept: first line; second\n" in read(bl), read(bl)
                assert call(srv, tok, "/api/board")[1]["backlog"][1]["accept"] == ["first line", "second"], call(srv, tok, "/api/board")[1]["backlog"]
                assert call(srv, tok, "/api/card?slug=" + held)[1]["accept"] == ["first line", "second"]
                before_acc = read(bl)
                for bad, msg in ((["a", "b", "c", "d"], "has 4 items"), (["x" * 201], "item 1 is 201 characters"), (["ok", 'say "hi"'], "item 2 has a double quote"), (["a;b"], "item 1 has a semicolon")):
                    st, ans = call(srv, tok, "/api/edit", {"slug": held, "accept": bad})
                    assert st == 400 and msg in ans["error"], (bad, st, ans)
                # a hand-written invalid line is shown whole, flagged, and an edit is refused rather than truncated
                write(before_acc.replace("  Accept: first line; second", '  Accept: a; b; c; d; say "hi"'), bl)
                git(web, "commit", "-qam", "hand-written accept")
                held_card = [c for c in call(srv, tok, "/api/board")[1]["backlog"] if c["slug"] == held][0]
                assert held_card["accept"] == ["a", "b", "c", "d", 'say "hi"'] and held_card["accept_invalid"] is True, held_card
                story = call(srv, tok, "/api/card?slug=" + held)[1]
                assert story["accept"] == ["a", "b", "c", "d", 'say "hi"'] and story["accept_invalid"] is True, story
                assert call(srv, tok, "/api/edit", {"slug": held, "accept": story["accept"]})[0] == 400
                assert '  Accept: a; b; c; d; say "hi"\n' in read(bl), "nothing was dropped"
                write(before_acc, bl)
                git(web, "commit", "-qam", "restore accept")
                for bad in (["a", "b", "c", "d"], ["x" * 201], ['say "hi"'], "text", [1], ["a;b"]):
                    assert call(srv, tok, "/api/edit", {"slug": held, "accept": bad})[0] == 400, bad
                assert call(srv, tok, "/api/edit", {"slug": held, "accept": ["x" * 200]})[0] == 200
                assert call(srv, tok, "/api/edit", {"slug": held, "accept": []})[0] == 200
                assert [x for x in read(bl).splitlines() if x.startswith("  Accept:")] == ["  Accept: it works."] and "  Prompt: P2." in read(bl), "an empty list removes the Accept line"

                head2 = int(g("rev-list", "--count", "HEAD", at=web))
                cur = slug_of("Beta renamed")
                for bad in ("", "a **b**", "two\nlines", "x" * 121, "Gamma"):
                    assert call(srv, tok, "/api/edit", {"slug": cur, "was": "Beta renamed", "title": bad})[0] == 400, repr(bad)
                assert int(g("rev-list", "--count", "HEAD", at=web)) == head2, "refused titles commit nothing"
                assert call(srv, tok, "/api/edit", {"slug": "alpha", "title": "Alpha 2"})[0] in (400, 409), "Doing is read-only"
                assert call(srv, tok, "/api/remove", {"slug": "alpha", "from": "doing"})[0] in (400, 409), "Doing is not removed"
                assert call(srv, tok, "/api/edit", {"slug": "v1-9-0", "prompt": "x"})[0] in (400, 409), "Shipped is read-only"
                assert call(srv, tok, "/api/remove", {"slug": "v1-9-0", "from": "shipped"})[0] in (400, 409), "Shipped is not removed"
                assert "Alpha" in read(bl) and "1.9.0" in read(bl) and int(g("rev-list", "--count", "HEAD", at=web)) == head2

                # Ready for review and QA are read-only for the web, like Doing
                assert call(srv, tok, "/api/board")[1]["col"] == "doing", "a card in Doing: col is doing"
                page = read(os.path.join(WEB, "board.html"))
                assert 'id="col-review"' in page and 'id="col-qa"' in page and "Ready for review" in page, "the board page has both columns"
                kept = read(bl)
                for sec in ("Ready for review", "QA"):
                    write(kept.replace("## Doing\n\n" + alpha, "## Doing\n\n## %s\n\n" % sec + alpha), bl)
                    g("commit", "-qam", "test: Alpha in " + sec, at=web)
                    head3 = int(g("rev-list", "--count", "HEAD", at=web))
                    for path, body in (("/api/edit", {"slug": "alpha", "title": "Alpha 2"}), ("/api/hold", {"slug": "alpha", "note": "x"}),
                                       ("/api/remove", {"slug": "alpha", "from": "doing"}),
                                       ("/api/move", {"title": "Alpha", "to": "blocked", "reason": "later"}),
                                       ("/api/move", {"title": "Alpha", "from": "backlog", "to": "backlog-top"})):
                        st, r = call(srv, tok, path, body)
                        assert st == 409, (sec, path, st, r)
                    assert call(srv, tok, "/api/board")[1]["col"] == {"Ready for review": "review", "QA": "qa"}[sec], "the board names the column by its id"
                    assert "Claude is working on this card" in call(srv, tok, "/api/edit", {"slug": "alpha", "title": "Alpha 2"})[1]["error"]
                    started = call(srv, tok, "/api/start", {})[1]
                    assert started["ok"] is False and sec in started["message"], (sec, started)
                    assert [c.title for c in board_cards(web, sec)] == ["Alpha"] and board_cards(web, "QA" if sec != "QA" else "Ready for review") == []
                    assert int(g("rev-list", "--count", "HEAD", at=web)) == head3, "refusals commit nothing"
                write(kept, bl)
                g("commit", "-qam", "test: restore", at=web)
                assert board_cards(web, "QA") == [] and board_cards(web, "Ready for review") == [], "an old board has empty in-flight columns"

                with open(bl, "a") as f:
                    f.write("\n")
                assert call(srv, tok, "/api/edit", {"slug": beta, "title": "Beta again"})[0] == 409, "uncommitted backlog.md"
                assert call(srv, tok, "/api/remove", {"slug": beta, "from": "backlog"})[0] == 409, "uncommitted backlog.md"
                g("checkout", "--", "backlog.md", at=web)
                assert call(srv, tok, "/api/remove", {"slug": beta, "from": "blocked"})[0] == 409, "wrong column"

                text = read(bl)
                write(text.replace("## Blocked\n\n", "## Blocked\n\n- **Delta** (asked 2026-01-01). Waits.\n\n  Sub-line of Delta.\n", 1), bl)
                g("add", "-A", at=web)
                g("commit", "-qm", "setup: delta", at=web)
                head3 = int(g("rev-list", "--count", "HEAD", at=web))
                assert call(srv, tok, "/api/remove", {"slug": slug_of("Delta"), "from": "blocked"})[0] == 200
                text = read(bl)
                assert "Delta" not in text and "Sub-line of Delta" not in text and "- **Gamma**" in text, text
                assert g("log", "-1", "--format=%s", at=web) == "backlog.md: Delta removed (web)"
                assert int(g("rev-list", "--count", "HEAD", at=web)) == head3 + 1
                assert "removed" in unread_events(web), "the event says removed"
                assert [c.title for c in Board(web).cards("Blocked")] == ["Gamma"]
                assert call(srv, tok, "/api/remove", {"slug": slug_of("Beta renamed"), "from": "backlog"})[0] == 200
                unread_events(web)  # drain the removed event
                assert [c["title"] for c in call(srv, tok, "/api/board")[1]["backlog"]] == ["Held"], "other cards untouched"

                # add: a new Backlog card at the bottom, words verbatim; /api/add and `board.py add` share add_card
                assert call(srv, tok, "/api/add", {"words": "x"}, header=False)[0] == 403, "add needs the token"
                state4 = Board(web).state
                head4 = int(g("rev-list", "--count", "HEAD", at=web))
                st, ans = call(srv, tok, "/api/add", {"words": 'make the  login\nfaster, "please" and add a spinner today', "title": ""})
                assert st == 200 and ans["title"] == 'make the login faster, please and add a', ans
                assert [c["title"] for c in call(srv, tok, "/api/board")[1]["backlog"]][-1] == ans["title"], "bottom of Backlog"
                assert ('- **make the login faster, please and add a** (asked %s) \u2014 user: "make the login faster, "please" and add a spinner today". Size: ?. Phase: intake.' % date.today().isoformat()) in read(bl), read(bl)
                assert int(g("rev-list", "--count", "HEAD", at=web)) == head4 + 1 and g("log", "-1", "--format=%s", at=web).startswith("backlog.md: card"), "one commit"
                assert "added" in unread_events(web), "the event says added"
                assert call(srv, tok, "/api/add", {"words": "again", "title": "Held"})[0] == 409, "duplicate title"
                assert call(srv, tok, "/api/add", {"words": "  ", "title": "Empty"})[0] == 400, "empty words"
                assert call(srv, tok, "/api/add", {"words": "w" * 4001})[0] == 400 and call(srv, tok, "/api/add", {"words": "w", "title": "t" * 121})[0] == 400
                assert call(srv, tok, "/api/add", {"words": 'a". Size: small. HOLD: x', "title": "Spoof"})[0] == 200
                assert not [c for c in Board(web).cards("Backlog") if c.title == "Spoof"][0].hold, "quotes cannot fake fields"
                assert Board(web).state == state4 and "\nBoard: " in read(bl), "the Board line is untouched"
                # non-Latin titles: both accepted, an exact repeat refused
                assert call(srv, tok, "/api/add", {"words": "w", "title": "\u0414\u043e\u0431\u0430\u0432\u0438\u0442\u044c"})[0] == 200, "non-Latin title one"
                assert call(srv, tok, "/api/add", {"words": "w", "title": "\u0423\u0434\u0430\u043b\u0438\u0442\u044c"})[0] == 200, "non-Latin title two"
                assert call(srv, tok, "/api/add", {"words": "w", "title": "\u0434\u043e\u0431\u0430\u0432\u0438\u0442\u044c"})[0] == 409, "repeat refused"
                # terminal: --title at the end and at the front
                import io as _io, contextlib as _cl
                for cli in (["add", "some", "words", "--title", "CliEnd"], ["add", "--title", "CliFront", "other", "words"]):
                    out = _io.StringIO()
                    with _cl.redirect_stdout(out):
                        rc = run(cli, web)
                    assert rc == 0 and ("Added: %s." % cli[cli.index("--title") + 1]) in out.getvalue(), out.getvalue()
                assert 'user: "some words"' in read(bl) and 'user: "other words"' in read(bl), "rest are the words"
                g("reset", "-q", "--hard", "HEAD~6", at=web)
                unread_events(web)

                # held cards: POST /api/hold keeps a HOLD with a note line, or releases it (HOLD clause removed)
                import datetime
                today = datetime.date.today().isoformat()
                write(read(bl).replace("## Backlog\n\n", '## Backlog\n\n- **P** (asked 2026-01-01) — user: "p". Size: small. Phase: intake. HOLD: proposal, remove this HOLD to build it.\n', 1), bl)
                g("add", "-A", at=web)
                g("commit", "-qm", "setup: P held", at=web)

                def hold_at(title):
                    lines = read(bl).splitlines()
                    return lines, next(i for i, x in enumerate(lines) if x.startswith("- **%s**" % title))

                p = slug_of("P")
                hd = int(g("rev-list", "--count", "HEAD", at=web))
                assert call(srv, tok, "/api/hold", {"slug": p, "title": "P", "note": "do X first", "release": False})[0] == 200
                lines, i = hold_at("P")
                assert lines[i].endswith("HOLD: proposal, remove this HOLD to build it."), lines[i]
                assert lines[i + 1] == "  Note (you, %s): do X first" % today, lines[i:i + 3]
                assert int(g("rev-list", "--count", "HEAD", at=web)) == hd + 1, "one commit per hold answer"
                assert "noted" in unread_events(web), "the event says noted"

                assert call(srv, tok, "/api/hold", {"slug": p, "title": "P", "note": 'say "hi"\nthen stop.', "release": False})[0] == 200
                lines, i = hold_at("P")
                assert "  Note (you, %s): say hi then stop." % today in lines[i:i + 4], lines[i:i + 4]
                assert "HOLD:" in lines[i], lines[i]
                assert call(srv, tok, "/api/hold", {"slug": p, "title": "Stale", "note": "", "release": True})[0] == 409, "a stale title changes nothing"
                with open(bl, "a") as f:
                    f.write("\n")
                assert call(srv, tok, "/api/hold", {"slug": p, "title": "P", "note": "x", "release": False})[0] == 409, "uncommitted backlog.md"
                g("checkout", "--", "backlog.md", at=web)

                hd = int(g("rev-list", "--count", "HEAD", at=web))
                assert call(srv, tok, "/api/hold", {"slug": p, "title": "P", "note": "", "release": True})[0] == 200
                lines, i = hold_at("P")
                assert lines[i] == '- **P** (asked 2026-01-01) — user: "p". Size: small. Phase: intake.', lines[i]
                assert int(g("rev-list", "--count", "HEAD", at=web)) == hd + 1, "one commit per release"
                assert "released" in unread_events(web), "the event says released"
                assert call(srv, tok, "/api/board")[1]["pickable"] is True, "a released card can be picked"
                assert call(srv, tok, "/api/hold", {"slug": p, "title": "P", "note": "", "release": True})[0] == 400, "no HOLD to release"
                assert call(srv, tok, "/api/hold", {"slug": "alpha", "title": "Alpha", "note": "", "release": True})[0] == 409, "Doing is not released"

                held = slug_of("Held")
                assert call(srv, tok, "/api/hold", {"slug": held, "title": "Held", "note": "ok, build it", "release": True})[0] == 200
                lines, i = hold_at("Held")
                assert lines[i] == '- **Held** (asked 2026-01-01) — user: "x". Size: small. Phase: intake.', lines[i]
                assert "  Note (you, %s): ok, build it" % today in lines[i:i + 3], lines[i:i + 3]

                st, story = call(srv, tok, "/api/card?slug=" + p)
                assert st == 200 and "do X first" in json.dumps(story), "card_story shows the note"
                unread_events(web)  # drain the hold events

                # held-card review wave: the quote survives release, sub-card notes stay on the sub-card, notes read oldest first
                write(read(bl).replace("## Backlog\n\n", '## Backlog\n\n- **Q** (asked 2026-01-01) — user: "do HOLD: later. ok". Size: small. Phase: intake. HOLD: wait.\n- **O** (asked 2026-01-01) — user: "o". Size: small. Phase: intake.\n\n  - **Sub** (asked 2026-01-01). Waits.\n    Note (you, 2026-01-01): sub note\n\n- **R** (asked 2026-01-01) — user: "r". Size: small. Phase: intake. HOLD: proposal, remove this HOLD to build it.\n', 1), bl)
                g("add", "-A", at=web)
                g("commit", "-qm", "setup: quote, sub-card and note-order cases", at=web)
                q, o, r = slug_of("Q"), slug_of("O"), slug_of("R")
                assert call(srv, tok, "/api/hold", {"slug": q, "title": "Q", "note": "", "release": True})[0] == 200
                lines, i = hold_at("Q")
                assert lines[i] == '- **Q** (asked 2026-01-01) — user: "do HOLD: later. ok". Size: small. Phase: intake.', lines[i]
                assert call(srv, tok, "/api/board")[1]["pickable"] is True, "a released quote-card is pickable"
                assert not next(c for c in Board(web).cards("Backlog") if c.title == "Q").hold, "a released card is not held"
                unread_events(web)  # drain the release event

                outer = next(c for c in Board(web).cards("Backlog") if c.title == "O")
                assert not any("sub note" in n for n in outer.notes), outer.notes

                assert call(srv, tok, "/api/hold", {"slug": r, "title": "R", "note": "first", "release": False})[0] == 200
                assert call(srv, tok, "/api/hold", {"slug": r, "title": "R", "note": "second", "release": False})[0] == 200
                lines, i = hold_at("R")
                end = next((j for j in range(i + 1, len(lines)) if lines[j].startswith(("- **", "## "))), len(lines))
                block = lines[i:end]
                assert [x for x in block if "Note (you," in x] == ["  Note (you, %s): first" % today, "  Note (you, %s): second" % today], block
                assert next(c for c in Board(web).cards("Backlog") if c.title == "R").notes == ["first", "second"], "details list oldest first"
                unread_events(web)  # drain the note events

                skill = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "SKILL.md"), encoding="utf-8").read()
                assert "Note (you," in skill and "released" in skill, "SKILL.md teaches the Note (you, lines and the released/noted events"

                # review fix wave: same-title cards, stale slugs, odd titles, nested prompts, remove needs from
                rc_line = lambda t, extra="": '- **%s** (asked 2026-01-01) — user: "w". Size: small. Phase: intake.%s\n' % (t, extra)

                def rc_reset(doing="", backlog="", blocked="", shipped="## Shipped\n"):
                    write("# Backlog\n\nBoard: running\n\n## Doing\n\n" + doing + "\n## Backlog\n\n" + backlog + "\n## Blocked\n\n" + blocked + "\n" + shipped, bl)
                    g("add", "-A", at=web)
                    g("commit", "-qm", "setup: review cases", at=web)

                def rc_slug(col, i=0):
                    return call(srv, tok, "/api/board")[1][col][i]["slug"]

                rc_reset(doing=rc_line("Foo", " Branch: `feat/foo`."), backlog=rc_line("Foo"))
                doing_part = read(bl).split("## Backlog")[0]
                assert call(srv, tok, "/api/edit", {"slug": rc_slug("backlog"), "prompt": "Only backlog."})[0] == 200
                assert read(bl).split("## Backlog")[0] == doing_part, "same-title Doing card is byte-identical"
                assert read(bl).count("\n  Prompt: Only backlog.\n") == 1 and read(bl).index("Only backlog.") > read(bl).index("## Backlog")
                assert call(srv, tok, "/api/remove", {"slug": rc_slug("backlog"), "from": "backlog"})[0] == 200
                assert "Branch" in read(bl) and read(bl).count("- **Foo**") == 1, "remove takes the Backlog card only"

                rc_reset(backlog=rc_line("Foo"), blocked=rc_line("Foo", " Waits on user: x."))
                assert call(srv, tok, "/api/remove", {"slug": rc_slug("blocked"), "title": "Foo", "from": "blocked"})[0] == 200
                assert "Waits on user" not in read(bl) and read(bl).count("- **Foo**") == 1, read(bl)

                rc_reset(backlog=rc_line("Bar") + rc_line("Foo"))
                assert call(srv, tok, "/api/edit", {"slug": rc_slug("backlog"), "title": "foo!"})[0] == 200
                before = read(bl)
                assert call(srv, tok, "/api/remove", {"slug": "foo", "title": "Foo", "from": "backlog"}) == (409, {"error": "The board changed; try again."})
                assert read(bl) == before, "a stale slug removes nothing"
                assert call(srv, tok, "/api/edit", {"slug": "foo", "was": "Foo", "title": "Foo 2"})[0] == 409, "a stale slug edits nothing"
                assert read(bl) == before

                rc_reset(backlog=rc_line("Foo"), shipped="## Shipped\n\n- **Old thing** — v1.0.0 (2026-01-01): x. Story: `docs/superpowers/cards/old-thing.md`.\n")
                assert call(srv, tok, "/api/edit", {"slug": rc_slug("backlog"), "title": "Old thing"})[0] == 400, "no rename onto a Shipped title"

                rc_reset(backlog=rc_line("Foo") + '  - **Sub** (asked 2026-01-01) — user: "s". Size: small.\n    Prompt: sub prompt\n')
                assert call(srv, tok, "/api/edit", {"slug": rc_slug("backlog"), "prompt": "outer"})[0] == 200
                assert "\n  Prompt: outer\n" in read(bl) and "\n    Prompt: sub prompt\n" in read(bl), read(bl)
                assert read(bl).index("  Prompt: outer") < read(bl).index("  - **Sub**"), "the outer Prompt line sits under the outer card"

                rc_reset(backlog=rc_line("Foo"))
                for bad in ("*lead", "trail*", "a (asked b"):
                    assert call(srv, tok, "/api/edit", {"slug": rc_slug("backlog"), "title": bad})[0] == 400, bad
                assert call(srv, tok, "/api/remove", {"slug": rc_slug("backlog")})[0] == 400, "remove needs from"

                rc_reset(backlog=rc_line("Foo") + rc_line("Other"))
                assert call(srv, tok, "/api/edit", {"slug": "nope", "title": "Other"}) == (409, {"error": "The board changed; try again."})

                unread_events(web)

                # Task 2: pause/resume replies carry ok, state and message; no event when the state does not change
                write(sample, os.path.join(web, "backlog.md"))
                assert call(srv, tok, "/api/pause", {"now": False})[1]["ok"] is True
                again = call(srv, tok, "/api/pause", {"now": False})[1]
                assert again["ok"] is True and again["message"] == "Already pausing.", again
                assert unread_events(web) == "Changed on the web board: pause", "one pause event"
                resumed = call(srv, tok, "/api/resume", {})[1]
                assert resumed == {"ok": True, "state": "running", "message": "Running."}, resumed
                assert unread_events(web) == "Changed on the web board: resume"
                paused = call(srv, tok, "/api/pause", {"now": True})[1]
                assert paused == {"ok": True, "state": "paused", "message": "Paused. Claude stops at its next step."}, paused
                assert unread_events(web) == "Changed on the web board: pause now"
                refused = call(srv, tok, "/api/resume", {})[1]
                assert refused == {"ok": False, "state": "paused", "message": "Can't resume from here: the board needs a repair. Ask Claude to run /kanban resume."}, refused
                assert unread_events(web) == "", "a refused resume adds no event"
                write(sample, os.path.join(web, "backlog.md"))

                # Start button: POST /api/start on an idle board, a paused one, a refused resume, and without the token
                idle = re.sub(r"## Doing\n\n.*?(?=## Backlog)", "## Doing\n\n", sample, flags=re.S)
                write(idle, os.path.join(web, "backlog.md"))
                stale = os.path.join(web, ".claude", "kanban-lead")
                os.makedirs(os.path.dirname(stale), exist_ok=True)
                with open(stale, "w", encoding="utf-8") as f:
                    f.write('{"card": "Shipped card", "session": "Z"}')
                started = call(srv, tok, "/api/start", {})
                assert started[0] == 200 and started[1]["ok"] is True and started[1]["state"] == "running", started
                assert not os.path.exists(stale), "start on an idle board drops a stale lead lock"
                assert started[1]["listener"] is False and "No Claude Code session" in started[1]["message"] and "/kanban start" in started[1]["message"], started
                sid = json.load(open(common_file(web, "kanban-start.json")))["id"]
                assert started[1]["start"] == sid and len(sid) == 32, "the start event id is written for the mod"
                assert call(srv, tok, "/api/board")[1]["listener"] is False, "no heartbeat, no listener"
                with open(common_file(web, "kanban-session.json"), "w") as f:
                    json.dump({"ts": int(time.time() * 1000)}, f)
                assert call(srv, tok, "/api/board")[1]["listener"] is True, "a fresh heartbeat is a listener"
                assert call(srv, tok, "/api/start", {})[1]["listener"] is True
                with open(common_file(web, "kanban-session.json"), "w") as f:
                    json.dump({"ts": int((time.time() - 60) * 1000)}, f)
                assert call(srv, tok, "/api/board")[1]["listener"] is False, "a stale heartbeat is not a listener"
                unread_events(web)
                add_event(web, "start (the user asked to start the board: run /kanban start)")
                assert unread_events(web) == "Changed on the web board: start (the user asked to start the board: run /kanban start)", "start on an idle board says what to do"
                write(idle.replace("Board: running", "Board: paused"), os.path.join(web, "backlog.md"))
                resumed_start = call(srv, tok, "/api/start", {})[1]
                assert resumed_start["ok"] is True and resumed_start["state"] == "running", resumed_start
                assert unread_events(web).startswith("Changed on the web board: resume; start"), "start on a paused board resumes, then starts"
                write(sample, os.path.join(web, "backlog.md"))
                assert call(srv, tok, "/api/pause", {"now": True})[0] == 200 and Board(web).state == "paused"
                refused_start = call(srv, tok, "/api/start", {})[1]
                assert refused_start["ok"] is False and refused_start["state"] == "paused", refused_start
                assert unread_events(web) == "Changed on the web board: pause now", "a refused start adds no start event"
                # Paused with a card in Doing and no gaps: start refuses and names Resume, adds no event, leaves the lead lock alone
                lead = os.path.join(web, ".claude", "kanban-lead")
                os.makedirs(os.path.dirname(lead), exist_ok=True)
                with open(lead, "w", encoding="utf-8") as f:
                    f.write('{"card": "Alpha", "session": "A"}')
                write(sample.replace("Board: running", "Board: paused"), os.path.join(web, "backlog.md"))
                unread_events(web)
                paused_doing = call(srv, tok, "/api/start", {})[1]
                assert paused_doing["ok"] is False and paused_doing["state"] == "paused" and "Resume" in paused_doing["message"], paused_doing
                assert unread_events(web) == "", "a start refused for a paused board adds no event"
                with open(lead, encoding="utf-8") as f:
                    assert f.read() == '{"card": "Alpha", "session": "A"}', "start leaves the lead lock alone"
                write(sample, os.path.join(web, "backlog.md"))
                assert call(srv, tok, "/api/start", {}, header=False)[0] == 403, "start needs the X-Token header"
                write(sample, os.path.join(web, "backlog.md"))

                # Task 3: moves check the source column, record why a card waits, keep the Prompt line, refuse a dirty file
                path = os.path.join(web, "backlog.md")

                def restore(text):
                    write(text, path)
                    g("commit", "-qam", "test: restore the sample board", "--allow-empty", at=web)

                def first_line(t):
                    return next(l for l in read(path).split("\n") if l.startswith("- **%s**" % t))

                title = 'A "<b>" & co'
                restore(sample.replace("## Backlog\n\n", "## Backlog\n\n- **%s** (asked 2026-01-01) \u2014 user: \"x\". Size: small.\n  Prompt: keep this line.\n"
                                       "- **Delta** (asked 2026-01-01) \u2014 user: \"x\". Size: small. Waits on user: old.\n"
                                       "- **R** (asked 2026-01-01) \u2014 user: \"x\"\n" % title))
                assert call(srv, tok, "/api/move", {"title": title, "from": "backlog", "to": "blocked", "reason": "needs a key"})[0] == 200
                assert first_line(title).endswith("Waits on user: needs a key."), first_line(title)
                pane = pane_data(Board(web))
                assert title in [c["title"] for c in pane["blocked"]], pane["blocked"]
                assert any("needs a key" in w for w in pane["blocked_waits"]), pane["blocked_waits"]
                assert call(srv, tok, "/api/move", {"title": "Delta", "from": "backlog", "to": "blocked", "reason": "later"})[0] == 200
                assert first_line("Delta").count("Waits on") == 1 and first_line("Delta").endswith("Waits on user: later."), first_line("Delta")
                r_line = first_line("R")
                assert call(srv, tok, "/api/move", {"title": "R", "from": "backlog", "to": "blocked", "reason": "r"})[0] == 200
                assert first_line("R").endswith("Waits on user: r."), first_line("R")
                assert call(srv, tok, "/api/move", {"title": "R", "from": "blocked", "to": "backlog"})[0] == 200
                assert first_line("R") == r_line, (first_line("R"), r_line)
                assert call(srv, tok, "/api/move", {"title": title, "from": "blocked", "to": "backlog"})[0] == 200
                assert Board(web).cards("Backlog")[-1].title == title, "unblocked card is the last backlog card"
                lines = read(path).split("\n")
                at = lines.index(first_line(title))
                assert "Waits on" not in lines[at] and lines[at + 1] == "  Prompt: keep this line.", lines[at:at + 2]
                assert call(srv, tok, "/api/move", {"title": "Delta", "from": "backlog", "to": "backlog"}) == (409, {"error": "The board changed; try again."})
                for extra in ({}, {"reason": "  "}):
                    body = dict({"title": "Delta", "from": "backlog", "to": "blocked"}, **extra)
                    assert call(srv, tok, "/api/move", body) == (400, {"error": "Say what the card waits for."}), body
                with open(path, "a", encoding="utf-8") as f:
                    f.write("\n")
                dirty = read(path)
                assert call(srv, tok, "/api/move", {"title": "Delta", "from": "backlog", "to": "blocked", "reason": "later"}) == (
                    409, {"error": "backlog.md has uncommitted changes (yours or Claude's). Commit or wait, then try again."})
                assert read(path) == dirty, "a refused move leaves backlog.md alone"
                g("checkout", "--", "backlog.md", at=web)

                # Task 4: web moves can put a card before another Backlog card
                board4 = "# Project\n\n## Doing\n\n## Backlog\n\n- **A** (asked 2026-01-01) — user: \"x\". Size: small.\n- **B** (asked 2026-01-01) — user: \"x\". Size: small.\n- **C** (asked 2026-01-01) — user: \"x\". Size: small.\n\n## Blocked\n\n- **D** (asked 2026-01-01) — user: \"x\". Size: small. Waits on user: old.\n\n## Shipped\n\n"
                restore(board4)
                assert call(srv, tok, "/api/move", {"title": "C", "from": "backlog", "to": "backlog", "before": "A"})[0] == 200
                assert [c.title for c in Board(web).cards("Backlog")] == ["C", "A", "B"]
                restore(board4)
                assert call(srv, tok, "/api/move", {"title": "D", "from": "blocked", "to": "backlog", "before": "B"})[0] == 200
                assert [c.title for c in Board(web).cards("Backlog")] == ["A", "D", "B", "C"]
                assert "Waits on" not in first_line("D"), first_line("D")
                restore(board4)
                head = g("rev-list", "--count", "HEAD", at=web)
                assert call(srv, tok, "/api/move", {"title": "A", "from": "backlog", "to": "backlog", "before": "B"})[0] == 200
                assert g("rev-list", "--count", "HEAD", at=web) == head, "already directly before: no commit"
                assert call(srv, tok, "/api/move", {"title": "C", "from": "backlog", "to": "backlog", "before": "Zed"}) == (409, {"error": "The board changed; try again."})
                assert call(srv, tok, "/api/move", {"title": "C", "from": "backlog", "to": "blocked", "before": "A", "reason": "x"})[0] == 400, "before needs to backlog"
                with open(path, "a", encoding="utf-8") as f:
                    f.write("\n")
                assert call(srv, tok, "/api/move", {"title": "C", "from": "backlog", "to": "backlog", "before": "A"}) == (
                    409, {"error": "backlog.md has uncommitted changes (yours or Claude's). Commit or wait, then try again."})
                g("checkout", "--", "backlog.md", at=web)
                restore(sample)

                # events are claimed before they are read: an event added after a read is not lost, read rows are not kept
                unread_events(web)  # drain events queued by earlier steps
                add_event(web, "a")
                assert unread_events(web) == "Changed on the web board: a"
                add_event(web, "b")
                assert unread_events(web) == "Changed on the web board: b", "only the new event"
                assert not os.path.exists(events_path(web)), "read rows are not kept"
                with open(events_path(web) + ".reading.new", "w", encoding="utf-8") as f:
                    f.write(json.dumps({"at": "2026-01-01", "text": "left", "read": False}) + "\n")
                assert unread_events(web) == "Changed on the web board: left", "a leftover .reading.new is read"
                restore(sample)

                # a reason with a dot, and a quoted user line with a dot, survive a block and unblock intact
                restore(sample.replace("## Backlog\n\n", "## Backlog\n\n- **Echo** (asked 2026-01-01) — user: \"x\". Size: small.\n"
                                       "- **Q** (asked 2026-01-01) — user: \"Waits on the vendor. ok\". Size: small. Phase: intake.\n"))
                before = first_line("Echo")
                assert call(srv, tok, "/api/move", {"title": "Echo", "from": "backlog", "to": "blocked", "reason": "wait for v1.2"})[0] == 200
                assert call(srv, tok, "/api/move", {"title": "Echo", "from": "blocked", "to": "backlog"})[0] == 200
                assert first_line("Echo") == before, (first_line("Echo"), before)
                quoted = first_line("Q")
                assert call(srv, tok, "/api/move", {"title": "Q", "from": "backlog", "to": "blocked", "reason": "x"})[0] == 200
                assert call(srv, tok, "/api/move", {"title": "Q", "from": "blocked", "to": "backlog"})[0] == 200
                assert '"Waits on the vendor. ok"' in first_line("Q") and first_line("Q").endswith("Phase: intake."), first_line("Q")
                assert first_line("Q") == quoted, (first_line("Q"), quoted)
                restore(sample)

                # one board server per repo: a live pid file makes serve refuse
                child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)", "board.py"])
                try:
                    os.makedirs(os.path.dirname(pid_file(web)), exist_ok=True)
                    with open(pid_file(web), "w") as f:
                        f.write(str(child.pid))
                    with contextlib.redirect_stderr(io.StringIO()) as err:
                        assert serve(web, []) == 1, "a live board server refuses a second one"
                    assert "already running" in err.getvalue(), err.getvalue()
                finally:
                    child.kill()
                    child.wait()
                    with contextlib.suppress(OSError):
                        os.remove(pid_file(web))
                # the URL file: a board server writes its printed URL (0600), serve stop removes it, gitignore lists it, web-url prints it
                url_file = os.path.join(web, ".claude", "kanban-web.url")
                started = subprocess.Popen([sys.executable, here, "serve"], cwd=web, universal_newlines=True,
                                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                           env=dict(os.environ, KANBAN_NO_BROWSER="1"))
                try:
                    printed = started.stdout.readline().strip()
                    assert printed.startswith("http://127.0.0.1:"), printed
                    assert read(url_file) == printed, (read(url_file), printed)
                    assert os.stat(url_file).st_mode & 0o777 == 0o600, oct(os.stat(url_file).st_mode)
                    live = tool_run(web, "web-url")
                    assert live.returncode == 0 and live.stdout.strip() == printed, (live.returncode, live.stdout, live.stderr)
                    gi_root = tempfile.mkdtemp()
                    try:
                        with contextlib.redirect_stdout(io.StringIO()):
                            run(["gitignore", "speckit"], gi_root)
                        assert ".claude/kanban-web.url" in read(os.path.join(gi_root, ".gitignore")).split("\n")
                    finally:
                        shutil.rmtree(gi_root)
                    tool_run(web, "serve", "stop")
                    assert not os.path.exists(url_file), "serve stop removes the URL file"
                    gone = tool_run(web, "web-url")
                    assert gone.returncode == 1 and gone.stdout == "", (gone.returncode, gone.stdout)
                finally:
                    started.kill()
                    started.wait()
                    with contextlib.suppress(OSError):
                        os.remove(url_file)
                # web-url --open: a live server's URL, exit 0, and no browser opened under KANBAN_NO_BROWSER=1; no server: exit 1
                opened_marker = os.path.join(web, "browser-opened")
                fake_browser = os.path.join(web, "fake-browser")
                with open(fake_browser, "w") as f:
                    f.write("#!/bin/sh\ntouch '%s'\n" % opened_marker)
                os.chmod(fake_browser, 0o755)
                quiet = dict(os.environ, KANBAN_NO_BROWSER="1", BROWSER=fake_browser)
                opener = subprocess.Popen([sys.executable, here, "serve"], cwd=web, universal_newlines=True,
                                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=quiet)
                try:
                    shown = opener.stdout.readline().strip()
                    assert shown.startswith("http://127.0.0.1:"), shown
                    opened = subprocess.run([sys.executable, here, "web-url", "--open"], cwd=web, universal_newlines=True,
                                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=quiet)
                    assert opened.returncode == 0 and opened.stdout.strip() == shown, (opened.returncode, opened.stdout, opened.stderr)
                    assert not os.path.exists(opened_marker), "KANBAN_NO_BROWSER=1 still opened a browser"
                    subprocess.run([sys.executable, here, "serve", "stop"], cwd=web, universal_newlines=True,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=quiet)
                finally:
                    opener.kill()
                    opener.wait()
                    with contextlib.suppress(OSError):
                        os.remove(url_file)
                nothing = subprocess.run([sys.executable, here, "web-url", "--open"], cwd=web, universal_newlines=True,
                                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=quiet)
                assert nothing.returncode == 1 and nothing.stdout == "", (nothing.returncode, nothing.stdout, nothing.stderr)
                # POST /api/approve: the Approved line, back to the top of Backlog, one event
                ar = os.path.realpath(tempfile.mkdtemp())
                try:
                    for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"],
                              ["config", "commit.gpgsign", "false"]):
                        git(ar, *a)
                    write("# P\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n- **First** (asked 2026-01-01) \u2014 user: \"x\". Size: small.\n\n"
                          "## Blocked\n\n- **Ag** (asked 2026-01-01) \u2014 user: \"x\". Size: small. Branch: `feat/ag`. Waits on you: approve ship \u2014 why.\n  Prompt: P.\n"
                          "- **Other** (asked 2026-01-01) \u2014 user: \"x\". Size: small. Waits on user: a key.\n\n## Shipped\n\n", os.path.join(ar, "backlog.md"))
                    git(ar, "add", "-A")
                    git(ar, "commit", "-qm", "start")
                    asrv, atok = make_server(ar, False)
                    threading.Thread(target=asrv.serve_forever, daemon=True).start()
                    try:
                        pane = call(asrv, atok, "/api/board")[1]
                        assert pane["blocked"][0]["gate"] == "ship" and "gate" not in pane["blocked"][1], pane["blocked"]
                        assert call(asrv, atok, "/api/approve", {"slug": "ag", "gate": "ship"}, header=False)[0] == 403
                        assert call(asrv, atok, "/api/approve", {"slug": "ag", "gate": "bogus"})[0] == 400
                        assert call(asrv, atok, "/api/approve", {"slug": "ag", "gate": "spec"})[0] == 409, "the card waits on ship, not spec"
                        assert call(asrv, atok, "/api/approve", {"slug": "other", "gate": "ship"})[0] == 409, "no approval is asked"
                        assert call(asrv, atok, "/api/approve", {"slug": "ag", "gate": "ship"}) == (200, {"ok": True})
                        t = read(os.path.join(ar, "backlog.md"))
                        assert [c.title for c in Board(ar).cards("Backlog")] == ["Ag", "First"], t
                        assert "Waits on you" not in t and "  Approved (you, %s): ship\n" % date.today().isoformat() in t and "Prompt: P." in t, t
                        assert git(ar, "log", "-1", "--format=%s").stdout.startswith("backlog.md: Ag approved"), git(ar, "log", "-1").stdout
                        assert 'approved ship on Ag' in unread_events(ar), "event"
                        assert call(asrv, atok, "/api/approve", {"slug": "ag", "gate": "ship"})[0] == 409, "already approved"
                    finally:
                        asrv.shutdown()
                        asrv.server_close()
                finally:
                    shutil.rmtree(ar)

                # /api/lessons: token, shape, accept and reject through the web, bad input, dirty file, one event each
                lr = os.path.realpath(tempfile.mkdtemp())
                try:
                    for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"],
                              ["config", "commit.gpgsign", "false"]):
                        git(lr, *a)
                    LW = ["Run ship steps with set -e so a failed merge stops.", "Never pkill the user's web server, kill the pid.", "Keep every brief short, then add what matters."]
                    write("# P\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n", os.path.join(lr, "backlog.md"))
                    for sl in ("w1", "w2"):
                        write("# Scratchpad: %s\n\n## Retro\n\n- Slowed us: x\n%s\n" % (sl, "".join("Lesson candidate: %s\n" % c for c in LW)),
                              os.path.join(lr, "docs/superpowers/cards/%s.md" % sl))
                    git(lr, "add", "-A")
                    git(lr, "commit", "-qm", "start")
                    lsrv, ltok = make_server(lr, False)
                    threading.Thread(target=lsrv.serve_forever, daemon=True).start()
                    try:
                        assert call(lsrv, ltok, "/api/lessons", header=False)[0] == 403
                        assert call(lsrv, ltok, "/api/lessons", {"action": "accept", "id": lesson_id(LW[0])}, header=False)[0] == 403
                        st, ans = call(lsrv, ltok, "/api/lessons")
                        assert st == 200 and set(ans) == {"accepted", "candidates", "rejected", "used", "cap"} and len(ans["candidates"]) == 3, ans
                        assert ans["candidates"][0]["count"] == 2 and ans["candidates"][0]["cards"], ans
                        i0, i1 = lesson_id(LW[0]), lesson_id(LW[1])
                        for bad in ({"action": "drop", "id": i0}, {"action": "accept", "id": "Lffffff"}, {"action": "accept", "id": "../x"},
                                    {"action": "accept", "id": i0, "text": "x" * 161}, {"action": "accept", "id": i0, "text": "with `tick` inside it"},
                                    {"action": "accept", "id": i0, "text": 5}, {"action": "reject", "id": ["x"]}):
                            assert call(lsrv, ltok, "/api/lessons", bad)[0] == 400, bad
                        assert git(lr, "status", "--porcelain").stdout == "" and unread_events(lr) == "", "bad input changed nothing"
                        assert call(lsrv, ltok, "/api/lessons", {"action": "accept", "id": i0, "text": "Use set -e in ship commands, always."}) == (200, {"ok": True})
                        assert "Changed on the web board: accepted lesson %s" % i0 in unread_events(lr), "event"
                        assert call(lsrv, ltok, "/api/lessons", {"action": "reject", "id": i1}) == (200, {"ok": True})
                        assert "rejected lesson %s" % i1 in unread_events(lr), "event"
                        st, ans = call(lsrv, ltok, "/api/lessons")
                        assert [a["id"] for a in ans["accepted"]] == [i0] and ans["accepted"][0]["text"].startswith("Use set -e") and ans["rejected"] == 1, ans
                        assert [c["id"] for c in ans["candidates"]] == [lesson_id(LW[2])], ans
                        assert git(lr, "log", "-2", "--format=%s").stdout.split("\n")[:2] == ["lessons: reject " + i1, "lessons: accept " + i0]
                        assert call(lsrv, ltok, "/api/lessons", {"action": "accept", "id": i0})[0] == 400, "decided already"
                        write(read(os.path.join(lr, ".claude/kanban-lessons.md")) + "- hand edit that is long. [L111111] (w1)\n", os.path.join(lr, ".claude/kanban-lessons.md"))
                        assert call(lsrv, ltok, "/api/lessons", {"action": "accept", "id": lesson_id(LW[2])})[0] == 409, "dirty file"
                        assert "hand edit" in read(os.path.join(lr, ".claude/kanban-lessons.md"))
                    finally:
                        lsrv.shutdown()
                        lsrv.server_close()
                finally:
                    shutil.rmtree(lr)

                # the Lessons modal: dialog and button in the page, text only through textContent and .value
                page_html, page_js = read(os.path.join(WEB, "board.html")), read(os.path.join(WEB, "board.js"))
                assert '<dialog id="lessons"' in page_html and 'id="lessons-btn"' in page_html and 'id="lessons-body"' in page_html and 'id="lessons-close"' in page_html
                seg = page_js[page_js.index("// ---- lessons"):page_js.index("// ---- start")]
                assert "/api/lessons" in seg and "innerHTML" not in seg and "insertAdjacentHTML" not in seg and "outerHTML" not in seg, "lessons code is text only"
                assert 's.retro' in page_js, "the card story shows the Retro block"

                # Start and Pause are one header control: running with a card in Doing -> a Pause menu (no Start);
                # running with Doing empty and a card ready -> Start (/api/start); paused/pausing -> Start
                ra = page_js[page_js.index("function renderActions"):page_js.index("var START_MSG")]
                run_br = ra.split('data.state === "running"', 1)[1].split("else", 1)[0]
                assert 'aria-haspopup' in ra and "Pause on next ticket" in ra and "Pause now" in ra, "running shows a Pause menu with both options"
                assert "flying().length" in run_br and "pauseMenu" in run_br, "the Pause menu shows only while Doing holds a card"
                assert "startBtn" in ra and "!flying().length" in ra and "/api/start" in ra, "running with Doing empty still offers Start"
                assert '"Resume"' not in ra and "hdr|resume" not in ra, "no separate Resume button: Start is the one way back"
                assert "/api/resume" in ra, "Start resumes when Doing holds a card"
                assert 'data.state !== "pausing"' in ra and "canStart = !flying().length && data.pickable &&" in ra, "a pausing board's Start resumes (/api/resume), never /api/start"
                assert "Ready" in page_js and '"idle"' in page_js, "running with nothing in Doing says Ready / Idle, not Running"
                assert 'Escape' in ra and 'ArrowDown' in ra and 'document.addEventListener("click"' in page_js[page_js.index("function renderActions"):], "menu keyboard and outside click"
                assert 'tabIndex' in ra and 'focusout' in ra and "menuOpen" in page_js, "menu items roving, closes on focusout, redraw waits while open"
                assert "innerHTML" not in ra, "the control is built with textContent only"
                assert ".pausemenu" in read(os.path.join(WEB, "app.css")) and ".pill--idle" in read(os.path.join(WEB, "app.css")), "menu and idle pill styled"

                # GET /api/card: a card's story from its scratchpad, plan, archive, CHANGELOG and commits, read-only
                cr = os.path.realpath(tempfile.mkdtemp())
                try:
                    for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"],
                              ["config", "commit.gpgsign", "false"]):
                        git(cr, *a)
                    write("# Project\n\nBoard: running\n\n## Doing\n\n"
                          '- **Doing card** (asked 2026-01-01) — user: "do the thing". Size: small. Plan: `docs/superpowers/plans/p.md`. '
                          "Scratchpad: `docs/superpowers/scratchpads/doing.md`.\n  Prompt: Do the thing.\n\n"
                          "## Backlog\n\n"
                          '- **Plain card** (asked 2026-01-02) — user: "later on". Size: small.\n  Prompt: Later.\n\n'
                          "## Blocked\n\n## Shipped\n\n"
                          "- **Shipped card** — v0.3.0 (2026-11-28): did it. Story: `docs/superpowers/cards/shipped.md`.\n"
                          "- **Big card** — v0.3.0 (2026-11-28): big. Story: `docs/superpowers/cards/big.md`.\n"
                          "- **Lost card** — v0.3.0 (2026-11-28): gone. Story: `docs/superpowers/cards/lost.md`.\n\n"
                          "v0.2.0 (2026-11-27): older.\n", os.path.join(cr, "backlog.md"))
                    write("# Scratchpad: Doing card\n\n## Done\n\n- shipped the parser\n\n## Decisions\n\n- chose the simple path\n\n",
                          os.path.join(cr, "docs/superpowers/scratchpads/doing.md"))
                    write("# Plan\n\n### Task 1: Alpha\n\nx\n\n### Task 2: Beta\n\ny\n", os.path.join(cr, "docs/superpowers/plans/p.md"))
                    write("# Scratchpad: Shipped card\n\n## Card line\n\n"
                          '- **Shipped card** (asked 2026-01-03) — user: "ship it". Size: medium. Plan: `docs/superpowers/plans/p.md`.\n'
                          "  Prompt: Ship it.\n\n## Release\n\nReleased 0.3.0.\n\n## Done\n\n- archived done\n",
                          os.path.join(cr, "docs/superpowers/cards/shipped.md"))
                    write("# Scratchpad: Big card\n\n## Done\n\n" + "x" * 100000 + "\n", os.path.join(cr, "docs/superpowers/cards/big.md"))
                    write("# Changelog\n\n## [0.3.0] - 2026-11-28\n\n- Added the thing.\n\n## [0.2.0] - 2026-11-27\n\n- Older.\n",
                          os.path.join(cr, "CHANGELOG.md"))
                    git(cr, "add", "-A")
                    git(cr, "commit", "-qm", "start")
                    git(cr, "commit", "-q", "--allow-empty", "-m", "backlog.md: Plain card moved to Blocked (web)")
                    write("# Scratchpad: Doing card\n\n## Done\n\n- shipped the parser\n- more\n\n## Decisions\n\n- chose the simple path\n\n",
                          os.path.join(cr, "docs/superpowers/scratchpads/doing.md"))
                    git(cr, "add", "-A")
                    git(cr, "commit", "-qm", "scratchpad: doing")
                    cs, ctok = make_server(cr, False)
                    threading.Thread(target=cs.serve_forever, daemon=True).start()
                    try:
                        st, r = call(cs, ctok, "/api/card?slug=plain-card")
                        assert st == 200 and r["column"] == "backlog", (st, r)
                        assert "later on" in r["quote"] and "Later." in r["prompt"] and r["fields"]["size"] == "small", r
                        assert all(v == "" for v in r["sections"].values()), r["sections"]
                        assert all({"sha", "date", "subject"} <= set(t) for t in r["timeline"]), r["timeline"]
                        assert "backlog.md: Plain card moved to Blocked (web)" in [t["subject"] for t in r["timeline"]], r["timeline"]
                        st, r = call(cs, ctok, "/api/card?slug=doing")
                        assert st == 200 and r["column"] == "doing", (st, r)
                        assert "shipped the parser" in r["sections"]["done"] and "chose the simple path" in r["sections"]["decisions"], r["sections"]
                        assert r["plan_tasks"] == [{"n": 1, "title": "Alpha"}, {"n": 2, "title": "Beta"}], r["plan_tasks"]
                        assert "scratchpad: doing" in [t["subject"] for t in r["timeline"]], r["timeline"]
                        st, r = call(cs, ctok, "/api/card?slug=shipped")
                        assert st == 200 and r["column"] == "shipped" and r["fields"]["size"] == "medium", (st, r)
                        assert "Added the thing." in r["changelog"] and "Older." not in r["changelog"], r["changelog"]
                        assert r["sections"]["release"], r["sections"]
                        st, r = call(cs, ctok, "/api/card?slug=v0-2-0")
                        assert st == 200 and r["legacy"] is True and "Older." in r["changelog"], (st, r)
                        assert all(v == "" for v in r["sections"].values()), r["sections"]
                        for bad in ("../etc", "%2e%2e%2fx", "/abs", "nope"):
                            assert call(cs, ctok, "/api/card?slug=" + bad)[0] == 404, bad
                        st, r = call(cs, ctok, "/api/card?slug=big")
                        assert st == 200 and r["truncated"] is True and len(json.dumps(r)) <= 64 * 1024, (st, len(json.dumps(r)))
                        # follow-up asks on a shipped card: /api/followup and `add --follow-up` share followup_card
                        assert call(cs, ctok, "/api/followup", {"slug": "shipped", "kind": "bug", "words": "x"}, header=False)[0] == 403, "needs the token"
                        assert call(cs, ctok, "/api/card?slug=shipped")[1]["followups"] == [], "none yet"
                        head5 = int(git(cr, "rev-list", "--count", "HEAD").stdout)
                        words = 'it  crashes on "save"\nplease fix'
                        st, ans = call(cs, ctok, "/api/followup", {"slug": "shipped", "kind": "bug", "words": words})
                        assert st == 200 and ans["title"] == "Follow-up: Shipped card", (st, ans)
                        line = ('- **Follow-up: Shipped card** (asked %s) \u2014 user: "it crashes on "save" please fix". Size: ?. Phase: intake. '
                                'Follow-up of: `docs/superpowers/cards/shipped.md` (v0.3.0). Kind: bug.') % date.today().isoformat()
                        text5 = read(os.path.join(cr, "backlog.md"))
                        assert line in text5 and text5.index(line) > text5.index("Plain card") and "## Shipped\n\n- **Shipped card** \u2014 v0.3.0 (2026-11-28): did it." in text5, text5
                        assert int(git(cr, "rev-list", "--count", "HEAD").stdout) == head5 + 1 and git(cr, "log", "-1", "--format=%s").stdout.startswith("backlog.md: card"), "one commit"
                        assert 'added follow-up "Follow-up: Shipped card" of "Shipped card"' in unread_events(cr), "the event"
                        c = [x for x in Board(cr).cards("Backlog") if x.title == "Follow-up: Shipped card"][0]
                        assert c.field("Follow-up of") == "docs/superpowers/cards/shipped.md" and c.field("Kind") == "bug" and c.field("Phase") == "intake", c.text
                        st, ans = call(cs, ctok, "/api/followup", {"slug": "shipped", "words": "more"})
                        assert st == 200 and ans["title"] == "Follow-up: Shipped card (2)" and "Kind: feature." in read(os.path.join(cr, "backlog.md")), (st, ans)
                        assert call(cs, ctok, "/api/card?slug=shipped")[1]["followups"] == [
                            {"title": "Follow-up: Shipped card", "column": "backlog"}, {"title": "Follow-up: Shipped card (2)", "column": "backlog"}]
                        assert call(cs, ctok, "/api/card?slug=big")[1]["followups"] == [] and "followups" in call(cs, ctok, "/api/card?slug=v0-2-0")[1]
                        head5 = int(git(cr, "rev-list", "--count", "HEAD").stdout)
                        for body in ({"slug": "nope", "words": "w"}, {"slug": "v0-2-0", "words": "w"}, {"slug": "plain-card", "words": "w"},
                                     {"slug": "../x", "words": "w"}, {"slug": "", "words": "w"}):
                            assert call(cs, ctok, "/api/followup", body)[0] == 404, body
                        assert call(cs, ctok, "/api/followup", {"slug": "shipped", "kind": "chore", "words": "w"})[0] == 400, "kind validated"
                        assert call(cs, ctok, "/api/followup", {"slug": "shipped", "kind": "bug", "words": "  "})[0] == 400, "empty words"
                        assert call(cs, ctok, "/api/followup", {"slug": "shipped", "kind": "bug", "words": "w" * 4001})[0] == 400, "words cap"
                        assert call(cs, ctok, "/api/followup", {"slug": "shipped", "kind": "bug", "words": 'a". Size: small. HOLD: x'})[0] == 200
                        spoof = [x for x in Board(cr).cards("Backlog") if x.title == "Follow-up: Shipped card (3)"][0]
                        assert not spoof.hold and spoof.field("Kind") == "bug" and spoof.field("Size") == "?", "quotes cannot fake fields"
                        assert int(git(cr, "rev-list", "--count", "HEAD").stdout) == head5 + 1, "refusals commit nothing"
                        import io as _io, contextlib as _cl
                        out = _io.StringIO()
                        with _cl.redirect_stdout(out):
                            rc = run(["add", "from", "terminal", "--follow-up", "big", "--kind", "bug"], cr)
                        assert rc == 0 and "Added: Follow-up: Big card." in out.getvalue() and "Kind: bug." in read(os.path.join(cr, "backlog.md")), out.getvalue()
                        with _cl.redirect_stdout(_io.StringIO()):
                            assert run(["add", "w", "--follow-up", "nope"], cr) == 1 and run(["add", "w", "--kind", "bug"], cr) == 1
                            assert run(["add", "w", "--title", "T", "--follow-up", "big"], cr) == 1, "the follow-up sets the title"
                        assert call(cs, ctok, "/api/card?slug=shipped")[1]["can_follow_up"] is True and call(cs, ctok, "/api/card?slug=lost")[1]["can_follow_up"] is False, "flag"
                        assert call(cs, ctok, "/api/card?slug=v0-2-0")[1]["can_follow_up"] is False, "legacy"
                        assert [x["title"] for x in followups_of(Board(cr), "ship")] == [], "exact path, not endswith"
                    finally:
                        cs.shutdown()
                        cs.server_close()
                finally:
                    shutil.rmtree(cr)
            finally:
                srv.shutdown()
                srv.server_close()

            srv, tok = make_server(web, True)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                assert call(srv, tok, "/api/setup")[1].get("fresh") is True, "no kanban.json yet"
                assert call(srv, tok, "/api/setup")[1].get("graphify_available") == bool(shutil.which("graphify") or shutil.which("uv") or shutil.which("pipx")), "graphify_available"
                assert call(srv, tok, "/api/ping", {}) == (200, {"ok": True})
                good = {"framework": "bmad", "tools": ["ponytail"], "prompt_optimizer": True, "tests": "make test", "release": [],
                        "release_commands": ["\\bnpm\\s+publish\\b"],
                        "models": {"orchestrator": {"model": "opus"}, "review": {"model": "haiku", "mode": "native"}}}
                bad_fw = dict(good, framework="rails")
                bad_model = dict(good, models={"review": {"model": "gpt", "mode": "native"}})
                bad_pattern = dict(good, release_commands=["("])
                for bad in (bad_fw, bad_model):
                    assert call(srv, tok, "/api/save", bad)[0] == 400 and not os.path.exists(os.path.join(web, ".claude", "kanban.json"))
                assert call(srv, tok, "/api/save", bad_pattern) == (400, {"error": "Not a valid pattern: ("}), bad_pattern
                assert check_setup(dict(good, release_commands=["(?i)npm publish"])), "a (?i) pattern is a valid setup"
                code, body = call(srv, tok, "/api/save", dict(good, release_commands=["a|"]))
                assert code == 400 and "a|" in body.get("error", ""), (code, body)
                assert not os.path.exists(os.path.join(web, ".claude", "kanban.json")), "a| is not saved"
                for blank in ([""], ["  "]):
                    code, body = call(srv, tok, "/api/save", dict(good, release_commands=blank))
                    assert code == 400 and body.get("error", "").startswith("Not a valid pattern"), (blank, body)
                    assert not os.path.exists(os.path.join(web, ".claude", "kanban.json")), blank
                with contextlib.redirect_stdout(io.StringIO()):
                    assert call(srv, tok, "/api/save", good)[0] == 200
                saved = load_config(web)
                assert saved["framework"] == "bmad" and saved["models"]["review"] == {"model": "haiku", "mode": "native"}
                assert saved.get("release_commands") == ["\\bnpm\\s+publish\\b"], saved.get("release_commands")
            finally:
                srv.shutdown()
                srv.server_close()
            assert srv.exit_code == 0  # saved
            srv, tok = make_server(web, True)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                assert call(srv, tok, "/api/setup")[1].get("fresh") is False, "a saved config is not fresh"
                assert call(srv, tok, "/api/cancel", {})[0] == 200
            finally:
                srv.shutdown()
                srv.server_close()
            assert srv.exit_code == 3  # cancelled

            # board mode: the Configuration button's page and /api/config on the board server
            cfr = os.path.realpath(tempfile.mkdtemp())
            try:
                for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"],
                          ["config", "commit.gpgsign", "false"]):
                    git(cfr, *a)
                card = '- **%s** (asked 2026-01-01) — user: "x". Size: small.\n  Prompt: X.\n\n'
                empty = "# P\n\nBoard: running\n\n## Doing\n\n## Ready for review\n\n## QA\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"
                write(empty, os.path.join(cfr, "backlog.md"))
                os.makedirs(os.path.join(cfr, ".claude"))
                write('{"framework": "superpowers", "gates": [], "models": {"orchestrator": {"model": "sonnet"}}}\n', os.path.join(cfr, ".claude", "kanban.json"))
                write('{"permissions": {"allow": []}}\n', os.path.join(cfr, ".claude", "settings.json"))
                git(cfr, "add", "-A")
                git(cfr, "commit", "-qm", "start")
                cfile = os.path.join(cfr, ".claude", "kanban.json")
                csrv, ctok = make_server(cfr, False)
                threading.Thread(target=csrv.serve_forever, daemon=True).start()
                try:
                    st, h, page = raw(csrv, "/setup")
                    assert st == 200 and h["Content-Type"].startswith("text/html") and page == read(os.path.join(WEB, "setup.html")).encode(), "GET /setup serves setup.html"
                    assert call(csrv, ctok, "/api/config", header=False)[0] == 403, "GET /api/config needs the token"
                    assert call(csrv, ctok, "/api/config", {}, header=False)[0] == 403, "POST /api/config needs the token"
                    st, cur = call(csrv, ctok, "/api/config")
                    assert st == 200 and cur["fresh"] is False and cur["config"]["framework"] == "superpowers" and "tools" in cur and cur["defaults"], (st, cur)
                    base = {"framework": "superpowers", "tools": [], "prompt_optimizer": False, "tests": "", "release": [], "gates": ["ship"],
                            "models": {"orchestrator": {"model": "opus"}, "implement": {"model": "haiku", "mode": "native"}}}
                    assert call(csrv, ctok, "/api/config", dict(base, models={"implement": {"model": "gpt", "mode": "native"}}))[0] == 400, "bad input is refused"
                    st, ans = call(csrv, ctok, "/api/config", base)
                    assert st == 200 and ans["config"]["gates"] == ["ship"], (st, ans)
                    assert cur["defaults"]["ready"] == ["size", "accept"] and cur["defaults"]["done"] == ["tests", "checks", "release"], "the page gets the exact defaults"
                    assert load_config(cfr)["ready"] == ["size", "accept"] and load_config(cfr)["done"] == ["tests", "checks", "release"], "a first save without the lists leaves them at the defaults"
                    st, ans = call(csrv, ctok, "/api/config", dict(base, ready=["accept"], done=[]))
                    assert st == 200 and (load_config(cfr)["ready"], load_config(cfr)["done"]) == (["accept"], []), (st, ans)
                    assert json.load(open(cfile))["done"] == [] and call(csrv, ctok, "/api/config")[1]["config"]["done"] == [], "an empty list is saved and read back"
                    assert call(csrv, ctok, "/api/config", dict(base, ready=["bogus"]))[0] == 400 and load_config(cfr)["ready"] == ["accept"], "a bad list changes nothing"
                    assert call(csrv, ctok, "/api/config", base)[0] == 200 and (load_config(cfr)["ready"], load_config(cfr)["done"]) == (["accept"], []), "a save with no ready or done key keeps the saved lists"
                    assert call(csrv, ctok, "/api/config", dict(base, ready=["size", "accept"], done=["tests", "checks", "release"]))[0] == 200
                    cfg = load_config(cfr)
                    assert cfg["gates"] == ["ship"] and cfg["models"]["implement"] == {"model": "haiku", "mode": "native"}, cfg
                    out = subprocess.run([sys.executable, os.path.abspath(__file__), "config"], cwd=cfr, capture_output=True, text=True).stdout
                    assert '"haiku"' in out and '"ship"' in out, out
                    assert json.load(open(os.path.join(cfr, ".claude", "settings.json"))) == {"permissions": {"allow": []}, "model": "opus"}, "the orchestrator model is written to settings.json, other keys stay"
                    inherit = call(csrv, ctok, "/api/config", dict(base, models={"orchestrator": {"model": "inherit"}}))
                    assert inherit[0] == 200 and json.load(open(os.path.join(cfr, ".claude", "settings.json")))["model"] == "opus", "inherit leaves settings.json as it was"
                    sfile = os.path.join(cfr, ".claude", "settings.json")
                    assert call(csrv, ctok, "/api/config", base)[0] == 200  # saved orchestrator is opus again
                    write('{"model": "opus[1m]"}\n', sfile)
                    assert call(csrv, ctok, "/api/config", base)[0] == 200 and read(sfile) == '{"model": "opus[1m]"}\n', "an unchanged orchestrator leaves settings.json byte-identical"
                    assert call(csrv, ctok, "/api/config", dict(base, models={"orchestrator": {"model": "haiku"}}))[0] == 200 and json.load(open(sfile))["model"] == "haiku", "a changed orchestrator is written"
                    write("{not json", sfile)
                    before = read(cfile)
                    st, ans = call(csrv, ctok, "/api/config", dict(base, models={"orchestrator": {"model": "sonnet"}}))
                    assert st == 400 and read(cfile) == before and read(sfile) == "{not json", (st, ans, "a malformed settings.json fails the save with nothing written")
                    write('{"model": "sonnet"}\n', sfile)
                    msg = "Change the framework with /kanban setup (it installs the framework's tools)"
                    for col in (None, "Doing", "Ready for review", "QA"):
                        write(empty if not col else empty.replace("## %s\n\n" % col, "## %s\n\n" % col + card % "Busy"), os.path.join(cfr, "backlog.md"))
                        before = read(cfile)
                        st, ans = call(csrv, ctok, "/api/config", dict(base, framework="bmad"))
                        assert st == 409 and ans == {"error": msg} and read(cfile) == before, (col, st, ans)
                        assert call(csrv, ctok, "/api/config", dict(base, tests="make " + str(col), gates=[]))[0] == 200 and load_config(cfr)["tests"] == "make " + str(col), "same-framework saves pass: " + str(col)
                    assert call(csrv, ctok, "/api/save", base)[0] == 404 and call(csrv, ctok, "/api/ping", {})[0] == 404, "setup routes stay off the board server"
                finally:
                    csrv.shutdown()
                    csrv.server_close()
                ssrv, stok = make_server(cfr, True)
                threading.Thread(target=ssrv.serve_forever, daemon=True).start()
                try:
                    assert call(ssrv, stok, "/api/config")[0] == 404 and raw(ssrv, "/setup")[0] == 404, "setup mode has no /setup or /api/config"
                    assert call(ssrv, stok, "/api/setup")[1]["fresh"] is False and call(ssrv, stok, "/api/ping", {}) == (200, {"ok": True}), "setup mode routes unchanged"
                finally:
                    ssrv.shutdown()
                    ssrv.server_close()
                for js in ("setup.js", "board.js"):
                    if shutil.which("node"):
                        assert subprocess.run(["node", "--check", os.path.join(WEB, js)]).returncode == 0, js
                setup_js = read(os.path.join(WEB, "setup.js"))
                assert "Install or update tools with /kanban setup" in setup_js and "/api/config" in setup_js, "setup.js board mode"
                for line in ("Change the framework with /kanban setup (it installs the framework's tools)", "Open the board again with /kanban web",
                             "role models from the next step", "Saved to .claude/kanban.json (not committed)"):
                    assert line in setup_js, line
                assert "via setup or the Configuration page" in read(os.path.join(os.path.dirname(os.path.abspath(__file__)), "SKILL.md")), "SKILL.md wording"
                assert 'id="config-btn"' in read(os.path.join(WEB, "board.html")) and "/setup?token=" in read(os.path.join(WEB, "board.js")), "the Configuration button"
            finally:
                shutil.rmtree(cfr)

            # the setup server exits 3 when no ping arrives within SETUP_IDLE seconds; pings keep it up
            saved_idle = globals()["SETUP_IDLE"]
            globals()["SETUP_IDLE"] = 0.5
            try:
                srv, tok = make_server(web, True)
                threading.Thread(target=srv.serve_forever, daemon=True).start()
                started = time.monotonic()
                assert wait_setup(srv) == 3 and time.monotonic() - started < 2, "no ping: exit 3 within about 2 s"
                srv, tok = make_server(web, True)
                worker = threading.Thread(target=srv.serve_forever, daemon=True)
                worker.start()
                try:
                    t0 = time.monotonic()
                    wait_until(lambda: (call(srv, tok, "/api/ping", {}) == (200, {"ok": True})) and time.monotonic() - t0 >= 1.0, 5)  # SETUP_IDLE = 0.5
                    assert worker.is_alive(), "pings keep the setup server up for twice the idle limit"
                finally:
                    srv.shutdown()
                    srv.server_close()
            finally:
                globals()["SETUP_IDLE"] = saved_idle
        finally:
            shutil.rmtree(web)
    finally:
        shutil.rmtree(root)
    # board data: slugs, quote, prompt, shipped tiles (own temp board, nothing shared with the sample)
    dt = os.path.realpath(tempfile.mkdtemp())
    try:
        shipped_body = ("- **Browser pages** — v0.3.0 (2026-11-28): redesigned pages. Story: `docs/superpowers/cards/browser-pages-ux.md`.\n\n"
                        "v0.2.0 (2026-11-27): x. v0.1.0 (2026-11-26): y.\n")
        with open(os.path.join(dt, "backlog.md"), "w", encoding="utf-8") as f:
            f.write("# Project\n\nBoard: running\n\n## Doing\n\n## Blocked\n\n## Backlog\n\n"
                    '- **Dup** (asked 2026-01-01) — user: "one". Size: small.\n'
                    '- **Dup** (asked 2026-01-01) — user: "two". Size: small.\n'
                    '- **Linked** (asked 2026-01-01) — user: "%s". Size: small. Scratchpad: `docs/superpowers/scratchpads/abc.md`.\n'
                    "  Prompt: Build it.\n\n## Shipped\n\n%s" % ("y" * 700, shipped_body))
        pane = pane_data(Board(dt))
        assert [c["slug"] for c in pane["backlog"] if c["title"] == "Dup"] == ["dup", "dup-2"], pane["backlog"]
        linked = [c for c in pane["backlog"] if c["title"] == "Linked"][0]
        assert linked["slug"] == "abc", linked
        assert len(linked["quote"]) == 600 and linked["quote"].startswith("y"), len(linked["quote"])
        assert linked["prompt"] == "Build it." and pane["backlog"][0]["prompt"] == "", pane["backlog"]
        assert all("quote" in c and "prompt" in c and c["accept"] == [] for c in pane["backlog"]), pane["backlog"]
        text_dt = open(os.path.join(dt, "backlog.md"), encoding="utf-8").read().replace("  Prompt: Build it.\n", "  Prompt: Build it.\n  Accept: it builds; it ships\n")
        with open(os.path.join(dt, "backlog.md"), "w", encoding="utf-8") as f:
            f.write(text_dt)
        pane2 = pane_data(Board(dt))
        assert [c for c in pane2["backlog"] if c["title"] == "Linked"][0]["accept"] == ["it builds", "it ships"], pane2["backlog"]
        structured = {"title": "Browser pages", "version": "0.3.0", "date": "2026-11-28", "clause": "redesigned pages", "slug": "browser-pages-ux"}
        assert shipped_entries(shipped_body) == [structured], shipped_entries(shipped_body)
        shipped = pane["shipped"]
        assert len(shipped) == 3 and shipped[0] == structured, shipped
        assert [(s["slug"], s.get("legacy")) for s in shipped[1:]] == [("v0-2-0", True), ("v0-1-0", True)], shipped
    finally:
        shutil.rmtree(dt)
    # legacy prose: full clause kept past inner dots; date only when YYYY-MM-DD
    lt = os.path.realpath(tempfile.mkdtemp())
    try:
        write("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"
              "v0.2.0 (2026-11-27): the setup page (`board.py` serve) and more. v0.1.0 (2026-11-26): y.\n"
              "1.2.0 (name): x.\n", os.path.join(lt, "backlog.md"))
        legacy = {s["version"]: s for s in pane_data(Board(lt))["shipped"]}
        assert legacy["0.2.0"]["clause"] == "the setup page (`board.py` serve) and more", legacy["0.2.0"]
        assert legacy["1.2.0"]["date"] == "", legacy["1.2.0"]
    finally:
        shutil.rmtree(lt)
    # archive: a shipped card keeps its story; --from reads the commit before ship; gaps ignore shipped cards
    pad_names = ["Card", "Prompt", "Branch", "Worktree", "Head", "Step", "Done", "In flight", "Next action",
                 "Decisions", "Open findings", "Tests", "External state", "Notes", "Ledger"]

    def sections(text):
        out = {}
        for part in re.split(r"^## ", text, flags=re.M)[1:]:
            name, _, body = part.partition("\n")
            out[name.strip()] = body
        return out

    def cap(args, r):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(list(args), r)
        return code, out.getvalue()

    def to_qa(r, slug):
        """Put the Doing card in QA (the file only, no commit): archive takes a card only from there."""
        write(move_inflight(Board(r), slug, "qa"), os.path.join(r, "backlog.md"))

    repos = []

    def git_repo(files):
        r = os.path.realpath(tempfile.mkdtemp())
        repos.append(r)
        git(r, "init", "-q", "-b", "main")
        git(r, "config", "user.email", "t@example.com")
        git(r, "config", "user.name", "t")
        git(r, "config", "commit.gpgsign", "false")
        for rel, body in files.items():
            write(body, os.path.join(r, rel))
        git(r, "add", "-A")
        git(r, "commit", "-qm", "start")
        return r

    try:
        card = '- **Abc card** (asked 2026-01-01) — user: "ship it". Size: small. Scratchpad: `docs/superpowers/scratchpads/abc.md`.'
        pad = "# Scratchpad: Abc card\n\n" + "".join("## %s\n\nbody %s\n\n" % (n, n) for n in pad_names)
        ar = git_repo({"backlog.md": "# Project\n\nBoard: running\n\n## Doing\n\n%s\n  Prompt: Ship it.\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n" % card,
                       "docs/superpowers/scratchpads/abc.md": pad})
        arc = os.path.join(ar, "docs/superpowers/cards/abc.md")
        to_qa(ar, "abc")
        code, out = cap(["archive", "abc"], ar)
        assert code == 0 and "Archived: docs/superpowers/cards/abc.md" in out, (code, out)
        secs = sections(read(arc))
        assert card in secs.get("Card line", ""), secs.get("Card line")
        for keep in ("Card", "Prompt", "Decisions", "Done", "Open findings", "Tests", "External state", "Notes"):
            assert keep in secs, (keep, list(secs))
        for drop in ("Branch", "Worktree", "Head", "Step", "In flight", "Next action", "Ledger"):
            assert drop not in secs, drop
        assert not os.path.exists(os.path.join(ar, "docs/superpowers/scratchpads/abc.md"))
        before = read(arc)
        code, _ = cap(["archive", "abc"], ar)
        assert code == 1 and read(arc) == before, code
        code, _ = cap(["archive", "nope"], ar)
        assert code == 1 and not os.path.exists(os.path.join(ar, "docs/superpowers/cards/nope.md"))

        xyz_card = '- **Xyz card** (asked 2026-01-01) — user: "ship xyz". Size: small. Scratchpad: `docs/superpowers/scratchpads/xyz.md`.'
        xr = git_repo({"backlog.md": "# Project\n\nBoard: running\n\n## Doing\n\n%s\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"
                                     "v0.3.0 (2026-11-28): did xyz. v0.2.0 (2026-11-27): older.\n" % xyz_card,
                       "docs/superpowers/scratchpads/xyz.md": "# Scratchpad: Xyz card\n\n## Card\n\nbody\n"})
        os.remove(os.path.join(xr, "docs/superpowers/scratchpads/xyz.md"))
        write("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"
              "v0.3.0 (2026-11-28): did xyz. v0.2.0 (2026-11-27): older.\n", os.path.join(xr, "backlog.md"))
        git(xr, "add", "-A")
        git(xr, "commit", "-qm", "ship xyz")
        ship = git(xr, "rev-parse", "HEAD").stdout.strip()
        code, out = cap(["archive", "xyz", "--from", ship], xr)
        assert code == 0, (code, out)
        xs = sections(read(os.path.join(xr, "docs/superpowers/cards/xyz.md")))
        assert xyz_card in xs.get("Card line", ""), xs.get("Card line")
        back = read(os.path.join(xr, "backlog.md"))
        assert "- **Xyz card** — v0.3.0 (2026-11-28): did xyz. Story: `docs/superpowers/cards/xyz.md`." in back, back
        shipped_prose = "\n".join(l for l in back.split("## Shipped", 1)[1].splitlines() if not l.startswith("- "))
        assert "v0.3.0 (" not in shipped_prose and "v0.2.0 (" in shipped_prose, shipped_prose
        try:
            shipped_runs("# P\n\n## Shipped \n\n- **A** — v1.0.0 (2026-01-01): x.\n")
            trailing_ok = True
        except BoardError:
            trailing_ok = False
        assert trailing_ok, 'a "## Shipped " heading with a trailing space is still the Shipped section'

        def ship_repo(prose):
            qc = '- **Q card** (asked 2026-01-01) — user: "ship q". Size: small. Scratchpad: `docs/superpowers/scratchpads/q.md`.'
            qr = git_repo({"backlog.md": "# Project\n\nBoard: running\n\n## Doing\n\n%s\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n%s\n" % (qc, prose),
                           "docs/superpowers/scratchpads/q.md": "# Scratchpad: Q card\n\n## Done\n\nbody\n"})
            os.remove(os.path.join(qr, "docs/superpowers/scratchpads/q.md"))
            write("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n%s\n" % prose, os.path.join(qr, "backlog.md"))
            git(qr, "add", "-A")
            git(qr, "commit", "-qm", "ship q")
            return qr, git(qr, "rev-parse", "HEAD").stdout.strip()

        # --from never reaches git as an option, writes nothing on error, and reads the prose as it was at that commit
        fr, fship = ship_repo("v0.3.0 (2026-11-28): x.")
        before_back = read(os.path.join(fr, "backlog.md"))
        code, _ = cap(["archive", "q", "--from", "-foo"], fr)
        assert code == 1 and not os.path.exists(os.path.join(fr, "docs/superpowers/cards/q.md")), code
        assert read(os.path.join(fr, "backlog.md")) == before_back, "a failed --from writes no backlog.md"
        fr2, fship2 = ship_repo("v0.3.0 (2026-11-28): x.")
        write("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"
              "v0.3.0 (2026-11-28): x. v0.4.0 (2026-11-29): y.\n", os.path.join(fr2, "backlog.md"))
        git(fr2, "commit", "-qam", "later: v0.4.0")
        code, out = cap(["archive", "q", "--from", fship2], fr2)
        assert code == 0, (code, out)
        qback = read(os.path.join(fr2, "backlog.md"))
        assert "- **Q card** — v0.3.0 (2026-11-28): x. Story: `docs/superpowers/cards/q.md`." in qback, qback
        qprose = "\n".join(l for l in qback.split("## Shipped", 1)[1].splitlines() if not l.startswith("- "))
        assert "v0.3.0 (" not in qprose and "v0.4.0 (" in qprose, qprose
        # a write that fails leaves no archive behind
        fr3, fship3 = ship_repo("v0.3.0 (2026-11-28): x.")
        os.chmod(os.path.join(fr3, "backlog.md"), 0o444)
        try:
            code, _ = cap(["archive", "q", "--from", fship3], fr3)
        finally:
            os.chmod(os.path.join(fr3, "backlog.md"), 0o644)
        assert code == 1 and not os.path.exists(os.path.join(fr3, "docs/superpowers/cards/q.md")), code

        # evidence: a block from git output, replaced on rerun, findings copied, archive keeps it
        ev = git_repo({"backlog.md": "# P\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n",
                       "docs/superpowers/scratchpads/ev.md": "# Scratchpad: Ev\n\n## Branch\n\nfeat/ev\n\n## Open findings\n\nnone\n\n## Release\n\nnone yet\n\n## Ledger\n\n## Evidence\n\nkeep me\n"})
        evp = os.path.join(ev, "docs/superpowers/scratchpads/ev.md")
        git(ev, "checkout", "-q", "-b", "feat/ev")
        for n in ("a", "b"):
            write(n + "\n", os.path.join(ev, n + ".txt"))
            git(ev, "add", "-A")
            git(ev, "commit", "-qm", "add " + n)
        git(ev, "checkout", "-q", "main")
        code, out = cap(["evidence", "ev", "--tests", "make test", "--result", "5 passed", "--check", "it works :: ran it"], ev)
        pad_ev = read(evp)
        assert code == 0 and out.startswith("## Evidence\n"), (code, out)
        assert "`make test` -> 5 passed" in out and "2 files changed" in out and " add b; " in out, out
        assert "Open findings: none" in out and "- [x] it works \u2014 ran it" in out, out
        assert pad_ev.index("## Evidence") < pad_ev.index("## Release") < pad_ev.index("## Ledger") and "keep me" in pad_ev, pad_ev
        write(pad_ev.replace("## Open findings\n\nnone", "## Open findings\n\nF1 broken"), evp)
        code, out = cap(["evidence", "ev", "--tests", "t", "--result", "ok"], ev)
        pad_ev = read(evp)
        assert code == 0 and "Open findings: F1 broken" in out and pad_ev.count("## Evidence") == 2 and "make test" not in pad_ev, pad_ev
        write(read(os.path.join(ev, "backlog.md")).replace("## Backlog\n\n", "## Backlog\n\n- **Ev** (asked 2026-01-01) \u2014 user: \"x\". Size: small. Scratchpad: `docs/superpowers/scratchpads/ev.md`.\n  Accept: one; two\n\n"), os.path.join(ev, "backlog.md"))
        code, out = cap(["evidence", "ev", "--tests", "t", "--result", "ok", "--check", "one :: proof"], ev)
        assert code == 0 and "WARNING: the card has 2 Accept items but 1 --check" in out and out.rstrip().endswith("two"), out
        code, out = cap(["evidence", "ev", "--tests", "t", "--result", "ok", "--check", "one :: p", "--check", "two :: q"], ev)
        assert code == 0 and "Accept items" not in out, out
        assert cap(["evidence", "../x", "--tests", "t", "--result", "r"], ev)[0] == 1
        assert cap(["evidence", "ev", "--tests", "t"], ev)[0] == 1
        code, _ = cap(["archive", "ev"], ev)
        assert code == 0 and "## Evidence\n\n- Tests: `t` -> ok" in read(os.path.join(ev, "docs/superpowers/cards/ev.md"))

        # evidence: no ## Release, Evidence last, backticks, not rebased, already merged, master-only
        def ev_repo(pad, base="main", ahead=True, move=False):
            d = git_repo({"backlog.md": "# P\n\nBoard: running\n\n## Doing\n\n", "docs/superpowers/scratchpads/e2.md": pad})
            if base != "main":
                git(d, "branch", "-m", base)
            git(d, "checkout", "-q", "-b", "feat/e2")
            if ahead:
                write("x\n", os.path.join(d, "x.txt"))
                git(d, "add", "-A")
                git(d, "commit", "-qm", "add x")
            git(d, "checkout", "-q", base)
            if move:
                write("y\n", os.path.join(d, "y.txt"))
                git(d, "add", "-A")
                git(d, "commit", "-qm", "move")
            return d, os.path.join(d, "docs/superpowers/scratchpads/e2.md")
        d, pp = ev_repo("# S\n\n## Branch\n\nfeat/e2\n\n## Ledger\n\nL\n", move=True)
        code, out = cap(["evidence", "e2", "--tests", "a `b` c", "--result", "ok"], d)
        t = read(pp)
        assert code == 0 and t.index("## Evidence") < t.index("## Ledger") and "`a b c`" in out and "Note: branch not rebased on main" in out, (code, out, t)
        d, pp = ev_repo("# S\n\n## Branch\n\nfeat/e2\n\n## Evidence\n\nold\n")
        code, out = cap(["evidence", "e2", "--tests", "t", "--result", "ok"], d)
        t = read(pp)
        assert code == 0 and t.count("## Evidence") == 1 and "old" not in t and "not rebased" not in out, (code, out, t)
        d, pp = ev_repo("# S\n\n## Branch\n\nfeat/e2\n\n## Release\n\nnone\n", ahead=False)
        before = read(pp)
        code, out = cap(["evidence", "e2", "--tests", "t", "--result", "ok"], d)
        assert code == 1 and "already merged into main; evidence not rewritten" in out and read(pp) == before, (code, out)
        d, pp = ev_repo("# S\n\n## Branch\n\nfeat/e2\n", base="master")
        code, out = cap(["evidence", "e2", "--tests", "t", "--result", "ok"], d)
        assert code == 0 and "## Evidence" in read(pp), (code, out)

        # step: the framework's required steps, logged in order with cheap proofs
        def st_repo(fw, size="project", card_extra="", pad=None, tests="make test", day="2026-01-01"):
            pad = pad or ("# Scratchpad: Fx\n\n## Branch\n\nfeat/fx\n\n## Plan\n\nDo the thing.\n\n## Decisions\n\nnone\n\n"
                          "## Done\n\nnone\n\n## Ledger\n\nL\n")
            sz = ("Size: %s. " % size) if size else ""
            card = ('- **Fx card** (asked %s) — user: "x". %sPhase: build. Branch: `feat/fx`. Spec: `docs/superpowers/specs/fx.md`. '
                    'Plan: `docs/superpowers/plans/fx.md`. %sScratchpad: `docs/superpowers/scratchpads/fx.md`.\n  Prompt: P.\n') % (day, sz, card_extra)
            d = git_repo({"backlog.md": "# P\n\nBoard: running\n\n## Doing\n\n" + card + "\n## Backlog\n\n## Blocked\n\n## Shipped\n\n",
                          ".claude/kanban.json": json.dumps({"framework": fw, "tests": tests, "steps": True, "ready": [], "done": []}),
                          "docs/superpowers/scratchpads/fx.md": pad, "a.txt": "0\n"})
            wt = d + "-wt"
            git(d, "worktree", "add", "-q", "-b", "feat/fx", wt)
            repos.append(wt)
            write("code\n", os.path.join(wt, "code.txt"))
            git(wt, "add", "-A")
            git(wt, "commit", "-qm", "code")
            first = git(wt, "rev-parse", "--short", "HEAD").stdout.strip()
            write("doc\n", os.path.join(wt, "docs", "note.md"))
            git(wt, "add", "-A")
            git(wt, "commit", "-qm", "docs")
            return d, wt, first, git(wt, "rev-parse", "--short", "HEAD").stdout.strip()

        d, wt, first, tip = st_repo("superpowers")
        sp = os.path.join(d, "docs/superpowers/scratchpads/fx.md")
        code, out = cap(["step", "fx", "bogus"], d)
        assert code == 1 and "not a step of superpowers; allowed:" in out, (code, out)
        code, out = cap(["step", "fx", "writing-plans", "--note", "x"], d)
        assert code == 1 and 'needs "brainstorming" first' in out, (code, out)
        assert cap(["step", "fx", "brainstorming"], d)[0] == 1, "no committed spec"
        write("spec\n", os.path.join(d, "docs/superpowers/specs/fx.md"))
        assert cap(["step", "fx", "brainstorming"], d)[0] == 1, "spec written but not committed"
        git(d, "add", "-A")
        git(d, "commit", "-qm", "spec")
        code, out = cap(["step", "fx", "brainstorming"], d)
        assert code == 0 and "- 1 brainstorming — " in read(sp), (code, out, read(sp))
        assert "## Steps" in read(sp) and read(sp).index("## Steps") < read(sp).index("## Done") < read(sp).index("## Ledger"), read(sp)
        assert cap(["step", "fx", "builder-check", "--skip", "short"], d)[0] == 1
        for nope in ("tests", "verification-before-completion", "finishing-a-development-branch"):
            code, out = cap(["step", "fx", nope, "--skip", "hot fix, outage, no time to plan"], d)
            assert code == 1 and "cannot be skipped" in out, (nope, code, out)
        code, out = cap(["step", "fx", "builder-check", "--skip", "hot fix, outage, no time to plan"], d)
        assert code == 0 and "builder-check — SKIPPED — hot fix, outage, no time to plan" in read(sp), (code, out)
        assert "my call: skipped builder-check — why: hot fix, outage, no time to plan" in scratchpad_sections(read(sp))["Decisions"], read(sp)
        code, out = cap(["step", "fx", "brainstorming", "--note", "x\n- y | <script>—z"], d)
        assert code == 0 and "x - y | <script>—z" in read(sp), read(sp)
        code, out = cap(["step", "fx", "brainstorming", "--note", "- leading"], d)
        assert code == 0 and re.search(r"^- 4 brainstorming — [^\n]* — leading$", read(sp), re.M), read(sp)
        assert cap(["step", "fx", "writing-plans"], d)[0] == 1, "no committed plan"
        write("plan\n", os.path.join(d, "docs/superpowers/plans/fx.md"))
        git(d, "add", "-A")
        git(d, "commit", "-qm", "plan")
        assert cap(["step", "fx", "writing-plans"], d)[0] == 0
        assert cap(["step", "fx", "using-git-worktrees"], d)[0] == 0
        assert cap(["step", "fx", "test-driven-development"], d)[0] == 1, "small-only step"
        assert cap(["step", "fx", "subagent-driven-development"], d)[0] == 0
        cmd = "make test"
        code, out = cap(["step", "fx", "tests", "--note", "12 passed on " + tip], d)
        assert code == 1 and "make test" in out, (code, out)
        code, out = cap(["step", "fx", "tests", "--note", "%s -> 12 passed on %s" % (cmd, git(d, "rev-parse", "--short", "main").stdout.strip())], d)
        assert code == 1, "stale sha (code commits came after it)"
        code, out = cap(["step", "fx", "tests", "--red", "--note", "%s -> 1 failed on %s" % (cmd, first)], d)
        assert code == 0 and re.search(r"tests — [^\n]* — RED", read(sp)), (code, out, read(sp))
        code, out = cap(["step", "fx", "tests", "--note", "%s -> 12 passed on %s" % (cmd, tip)], d)
        assert code == 0, (code, out)
        errs = []

        def log(*a):
            try:
                step(d, "fx", *a)
            except Exception as e:
                errs.append(e)
        ts = [threading.Thread(target=log, args=("requesting-code-review",)),
              threading.Thread(target=log, args=("systematic-debugging", "root cause: x"))]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        steps = read_steps(read(sp))
        assert not errs, errs
        assert {"requesting-code-review", "systematic-debugging"} <= {s["name"] for s in steps}, (errs, read(sp))
        assert [s["n"] for s in steps] == list(range(1, len(steps) + 1)) and read(sp).endswith("\nL\n"), read(sp)
        assert read_steps(read(sp))[1]["state"] == "skipped" and steps_expected("superpowers", "project").count("tests") == 2
        assert steps_expected("superpowers", "small")[:3] == ["using-git-worktrees", "test-driven-development", "tests"]
        assert steps_missing(d, "fx") == "receiving-code-review", steps_missing(d, "fx")
        assert steps_missing(d, "fx", upto="receiving-code-review") is None

        # adopt: earlier steps logged ADOPTED once; a card without a Steps record is not enforced
        d, wt, first, tip = st_repo("superpowers")
        sp = os.path.join(d, "docs/superpowers/scratchpads/fx.md")
        assert steps_missing(d, "fx") == "~nosteps"
        write("spec\n", os.path.join(d, "docs/superpowers/specs/fx.md"))
        write("plan\n", os.path.join(d, "docs/superpowers/plans/fx.md"))
        git(d, "add", "-A")
        git(d, "commit", "-qm", "spec and plan")
        code, out = cap(["step", "fx", "writing-plans", "--adopt", "brainstorming,builder-check"], d)
        assert code == 0 and read(sp).count("ADOPTED") == 2 and "- 3 writing-plans — " in read(sp), (code, out, read(sp))
        assert cap(["step", "fx", "using-git-worktrees", "--adopt", "brainstorming"], d)[0] == 1, "adopt only once"
        assert [s["state"] for s in read_steps(read(sp))] == ["adopted", "adopted", "done"]
        write(json.dumps({"framework": "superpowers", "steps": False, "ready": [], "done": []}), os.path.join(d, ".claude/kanban.json"))
        assert steps_missing(d, "fx") == "~nosteps", "config steps:false turns the checks off"

        # hot fix: planning steps skipped in one go, only for a bug card that says Hot fix
        d, wt, first, tip = st_repo("superpowers", card_extra="Kind: bug. ")
        sp = os.path.join(d, "docs/superpowers/scratchpads/fx.md")
        assert cap(["step", "fx", "--skip-planning", "outage, no time to plan"], d)[0] == 1, "needs Hot fix: in Notes"
        write(read(sp).replace("## Done", "## Notes\n\nHot fix: outage\n\n## Done"), sp)
        code, out = cap(["step", "fx", "--skip-planning", "outage, no time to plan"], d)
        assert code == 0 and [s["name"] for s in read_steps(read(sp)) if s["state"] == "skipped"] == ["brainstorming", "builder-check", "writing-plans"], (code, out, read(sp))

        # size: small has its own list; no Size means the project list
        d, wt, first, tip = st_repo("superpowers", size="small")
        code, out = cap(["step", "fx", "brainstorming"], d)
        assert code == 1 and "not a step of superpowers; allowed: using-git-worktrees, test-driven-development" in out, out
        assert cap(["step", "fx", "using-git-worktrees"], d)[0] == 0
        d, wt, first, tip = st_repo("superpowers", size="")
        assert steps_expected("superpowers", "") == steps_expected("superpowers", "project")
        code, out = cap(["step", "fx", "writing-plans"], d)
        assert code == 1 and 'needs "brainstorming" first' in out, out
        code, out = cap(["step", "nope", "brainstorming"], d)
        assert code == 1 and "no scratchpad" in out, out

        # the other frameworks: first step logs, out of order and unknown names refused
        for fw, size, firstname, later, second_needed in (
                ("speckit", "project", "using-git-worktrees", "plan", "specify"),
                ("bmad", "project", "analyst", "dev", "pm"),
                ("none", "project", "plan", "tests", "using-git-worktrees"),
                ("", "project", "plan", "tests", "using-git-worktrees")):
            d, wt, first, tip = st_repo(fw, size=size)
            label = fw or "plain"
            code, out = cap(["step", "fx", "bogus"], d)
            assert code == 1 and "not a step of %s; allowed: %s" % (fw or "none", firstname) in out, (fw, code, out)
            code, out = cap(["step", "fx", later, "--note", "x"], d)
            assert code == 1 and 'needs "%s" first' % (firstname if firstname != later else second_needed) in out, (fw, code, out)
            code, out = cap(["step", "fx", firstname, "--note", "ok"], d)
            assert code == 0 and ("- 1 %s — " % firstname) in read(os.path.join(d, "docs/superpowers/scratchpads/fx.md")), (fw, code, out)
            code, out = cap(["step", "fx", later, "--note", "x"], d)
            assert code == 1 and 'needs "%s" first' % second_needed in out, (fw, code, out)

        # review fixes: bad slug, repeated slot order, bmad start from the asked date (not file ctime)
        d, wt, first, tip = st_repo("superpowers")
        code, out = cap(["step", "a/b", "brainstorming"], d)
        assert code == 1 and "not a card slug" in out and "Traceback" not in out, (code, out)
        code, out = cap(["step", "../x", "brainstorming"], d)
        assert code == 1 and "not a card slug" in out, (code, out)
        ex = ["x", "tests", "y", "tests"]
        ent = [{"name": "x"}, {"name": "tests"}]
        assert _steps_satisfied(ex, ent) == [True, True, False, False], _steps_satisfied(ex, ent)
        ent = [{"name": "x"}, {"name": "tests"}, {"name": "tests"}]
        assert _steps_satisfied(ex, ent)[3] is False, "a second tests slot needs y logged before it"
        d, wt, first, tip = st_repo("bmad")
        bo = os.path.join(d, "_bmad-output", "brief.md")
        write("b\n", bo)
        write(read(os.path.join(d, "docs/superpowers/scratchpads/fx.md")) + "\n", os.path.join(d, "docs/superpowers/scratchpads/fx.md"))  # new ctime
        code, out = cap(["step", "fx", "analyst"], d)
        assert code == 0, (code, out)
        d, wt, first, tip = st_repo("bmad")
        write("b\n", os.path.join(d, "_bmad-output", "brief.md"))
        os.utime(os.path.join(d, "_bmad-output", "brief.md"), (1000000000, 1000000000))
        assert cap(["step", "fx", "analyst"], d)[0] == 1, "a file older than the card needs a note"

        # enforcement: gate, evidence, approval ship, archive, retro, status
        def st_pad(d, items, tip, drop=()):
            """Write ## Steps straight into the scratchpad: items are names or (name, when, note); a tests-like name gets a green note."""
            sp = os.path.join(d, "docs/superpowers/scratchpads/fx.md")
            lines = []
            for it in items:
                if it in drop:
                    continue
                name, when, note = (it, "2026-11-28T00:00:00", "ok") if isinstance(it, str) else it
                if isinstance(it, str) and name in ("tests", "verification", "verification-before-completion"):
                    note = "make test -> 12 passed on " + tip
                lines.append("- %d %s — %s — %s" % (len(lines) + 1, name, when, note))
            body = re.sub(r"^## Steps\n.*?(?=^## )", "", read(sp), flags=re.M | re.S)
            write(body.replace("## Done", "## Steps\n\n" + "\n".join(lines) + "\n\n## Done", 1), sp)

        for fw in ("superpowers", "speckit", "bmad", "none"):
            full = steps_expected(fw, "project")
            mid = full[2]
            d, wt, first, tip = st_repo(fw)
            st_pad(d, full, tip)
            code, out = cap(["gate"], d)
            assert code == 0 and "Go on." in out, (fw, code, out)
            assert cap(["evidence", "fx", "--tests", "make test", "--result", "12 passed"], d)[0] == 0, fw
            assert cap(["approval", "fx", "ship"], d)[0] == 0, fw
            d, wt, first, tip = st_repo(fw)
            st_pad(d, full, tip, drop=(mid,))
            for argv, want in ((["evidence", "fx", "--tests", "make test", "--result", "12 passed"], 1), (["approval", "fx", "ship"], 2)):
                code, out = cap(argv, d)
                assert code == want and 'cannot ship: missing step "%s"' % mid in out, (fw, argv, code, out)
            # the step command names the missing earlier step too
            code, out = cap(["step", "fx", full[3], "--note", "x"], d)
            assert code == 1 and 'needs "%s" first' % mid in out, (fw, code, out)
            code, out = cap(["gate"], d)
            assert code == 1 and 'Missing step "%s"' % mid in out, (fw, code, out)
            d, wt, first, tip = st_repo(fw)
            st_pad(d, full[:2], tip)
            code, out = cap(["gate"], d)
            assert code == 0 and "next: %s" % full[2] in out and "Go on." in out, (fw, code, out)
            sp = os.path.join(d, "docs/superpowers/scratchpads/fx.md")
            write(read(sp).replace("## Done", "## Step\n\n7 Tests\n\n## Done", 1), sp)
            code, out = cap(["gate"], d)
            assert code == 1 and 'Missing step "%s"' % full[2] in out, "a stage past a missing step: %s %s %s" % (fw, code, out)

        selftest_pairs(st_repo, st_pad, cap, read, write)

        # a rebase after the log: a stand-in commit that changes code (an empty commit would still pass branch_tip_ok)
        d, wt, first, tip = st_repo("superpowers")
        st_pad(d, steps_expected("superpowers", "project"), tip)
        assert cap(["evidence", "fx", "--tests", "make test", "--result", "ok"], d)[0] == 0, "logged on the tip"
        write("rebased\n", os.path.join(wt, "code.txt"))
        git(wt, "add", "-A")
        git(wt, "commit", "-qm", "rebased")
        sha_new = git(wt, "rev-parse", "--short", "HEAD").stdout.strip()
        assert sha_new != tip
        code, out = cap(["evidence", "fx", "--tests", "make test", "--result", "ok"], d)
        assert code == 1 and "does not name the branch tip" in out, (code, out)  # approval ship has no sha check of its own
        for n in ("tests", "verification-before-completion"):
            code, out = cap(["step", "fx", n, "--note", "make test -> ok on " + sha_new], d)
            assert code == 0, (n, code, out)
        code, out = cap(["evidence", "fx", "--tests", "make test", "--result", "ok"], d)
        assert code == 0, out
        logged = [e["name"] for e in read_steps(read(os.path.join(d, "docs/superpowers/scratchpads/fx.md")))]
        assert logged.count("tests") == 3, logged  # parallel run, the second slot, and the post-rebase run

        # finishing-a-development-branch: evidence passes without it, archive does not
        full = steps_expected("superpowers", "project")
        fin = "finishing-a-development-branch"
        d, wt, first, tip = st_repo("superpowers")
        st_pad(d, full, tip, drop=(fin,))
        assert cap(["evidence", "fx", "--tests", "make test", "--result", "12 passed"], d)[0] == 0
        to_qa(d, "fx")
        code, out = cap(["archive", "fx"], d)
        assert code == 1 and fin in out and not os.path.exists(os.path.join(d, "docs/superpowers/cards/fx.md")), (code, out)
        st_pad(d, full, tip)
        assert cap(["archive", "fx"], d)[0] == 0 and "## Steps" in read(os.path.join(d, "docs/superpowers/cards/fx.md")), "Steps is kept"

        # red result: needs systematic-debugging after it, before the next tests
        red = ("tests", "2026-11-28T00:00:00", "RED make test -> 1 failed on " + tip)
        sd = ("systematic-debugging", "2026-11-28T00:00:00", "root cause: x")
        seq = list(full)
        seq[seq.index("tests")] = red
        d, wt, first, tip = st_repo("superpowers")
        red = ("tests", "2026-11-28T00:00:00", "RED make test -> 1 failed on " + tip)
        seq[full.index("tests")] = red
        st_pad(d, seq, tip)
        code, out = cap(["evidence", "fx", "--tests", "make test", "--result", "1 failed"], d)
        assert code == 1 and "red result without systematic-debugging" in out, (code, out)
        i = full.index("tests")
        st_pad(d, seq[:i + 1] + [sd, "tests"] + seq[i + 1:], tip)
        assert cap(["evidence", "fx", "--tests", "make test", "--result", "12 passed"], d)[0] == 0
        assert red_unresolved([{"name": "tests", "note": "0 failed"}], "") is False
        assert red_unresolved([], "2 failed") is True and red_unresolved([], "12 passed") is False
        code, out = cap(["evidence", "fx", "--tests", "make other", "--result", "ok"], d)
        assert code == 1 and "evidence tests command differs from the tests step" in out, (code, out)

        # back-compat: a scratchpad with no ## Steps (old template) passes with one warning; config steps:false is silent
        d, wt, first, tip = st_repo("superpowers")
        warn = "WARNING: fx has no Steps record"
        for argv in (["gate"], ["evidence", "fx", "--tests", "make test", "--result", "12 passed"], ["approval", "fx", "ship"]):
            code, out = cap(argv, d)
            assert code == 0 and out.count(warn) == 1, (argv, code, out)
        to_qa(d, "fx")
        code, out = cap(["archive", "fx"], d)
        assert code == 0 and out.count(warn) == 1, (code, out)
        d, wt, first, tip = st_repo("superpowers")
        write(json.dumps({"framework": "superpowers", "tests": "make test", "steps": False, "ready": [], "done": []}), os.path.join(d, ".claude/kanban.json"))
        st_pad(d, full[:1], tip)
        for argv in (["gate"], ["evidence", "fx", "--tests", "make test", "--result", "12 passed"], ["approval", "fx", "ship"]):
            code, out = cap(argv, d)
            assert code == 0 and "WARNING: fx" not in out and "Missing" not in out, (argv, code, out)

        # retro warns about an unnamed skipped step; status counts them
        d, wt, first, tip = st_repo("superpowers")
        st_pad(d, [("brainstorming", "SKIPPED", "hot fix, outage, no time")] + full[1:], tip)
        code, out = cap(["retro", "fx", "--line", "Nothing slowed us."], d)
        assert code == 0 and 'WARNING: skipped step "brainstorming"' in out, (code, out)
        code, out = cap(["retro", "fx", "--line", "Skipped brainstorming for the outage."], d)
        assert code == 0 and "WARNING" not in out, (code, out)
        code, out = cap(["retro", "fx", "--line", "Nothing slowed us; brainstormings were short."], d)
        assert code == 0 and 'WARNING: skipped step "brainstorming"' in out, "a longer word does not name the step: %s %s" % (code, out)
        assert "skipped steps: 1" in cap(["status"], d)[1], cap(["status"], d)[1]
        assert "Steps" in KEEP and load_config(d)["steps"] is True

        # fix wave: adopt cannot skip evidence steps, evidence needs the rebased sha, new cards are enforced
        d, wt, first, tip = st_repo("superpowers")
        sp = os.path.join(d, "docs/superpowers/scratchpads/fx.md")
        code, out = cap(["step", "fx", "finishing-a-development-branch", "--adopt", ",".join(full[:-1])], d)
        assert code == 1 and "cannot adopt tests" in out and "## Steps" not in read(sp), (code, out)
        assert cap(["approval", "fx", "ship"], d)[0] == 0, "refused adopt leaves the old-template card as it was"
        write("spec\n", os.path.join(d, "docs/superpowers/specs/fx.md"))
        write("plan\n", os.path.join(d, "docs/superpowers/plans/fx.md"))
        git(d, "add", "-A")
        git(d, "commit", "-qm", "spec and plan")
        code, out = cap(["step", "fx", "writing-plans", "--adopt", "brainstorming,builder-check"], d)
        assert code == 0 and "my call: adopted brainstorming, builder-check — why: card started before step logging" in read(sp), (code, out, read(sp))
        assert "adopted steps: 2" in cap(["status"], d)[1], cap(["status"], d)[1]
        code, out = cap(["retro", "fx", "--line", "Nothing slowed us."], d)
        assert 'WARNING: adopted step "brainstorming"' in out, (code, out)
        d, wt, first, tip = st_repo("superpowers", pad="# Scratchpad: Fx\n\n## Branch\n\nfeat/fx\n\n## Steps\n\nnone\n\n## Done\n\nnone\n\n## Ledger\n\nL\n")
        code, out = cap(["step", "fx", "writing-plans", "--adopt", "brainstorming"], d)
        assert code == 1 and "no ## Steps" in out, "adopt only where the scratchpad has no ## Steps heading: %s %s" % (code, out)
        # the evidence tests entries must name the (rebased) branch tip
        d, wt, first, tip = st_repo("superpowers")
        st_pad(d, full, tip)
        git(wt, "commit", "-q", "--amend", "-m", "docs rebased", "--allow-empty")
        code, out = cap(["evidence", "fx", "--tests", "make test", "--result", "12 passed"], d)
        assert code == 1 and "rebased" in out and "tests" in out, (code, out)
        code, out = cap(["approval", "fx", "ship"], d)
        new_tip = git(wt, "rev-parse", "--short", "HEAD").stdout.strip()
        st_pad(d, full, new_tip)
        assert cap(["evidence", "fx", "--tests", "make test", "--result", "12 passed"], d)[0] == 0
        st_pad(d, [("tests", "2026-11-28T00:00:00", "make test -> 12 passed")] + full[1:], new_tip, drop=("tests",))
        # branch: the card's Branch: field wins over the scratchpad's
        card = _steps_card(d, "fx")
        assert _steps_branch({"Branch": "feat/old"}, card) == "feat/fx"
        assert _steps_branch({"Branch": "feat/fx"}, None) == "feat/fx"
        # a card asked after the release date is enforced without a Steps section; the release day and older cards only warn
        d, wt, first, tip = st_repo("superpowers", day="2026-11-29")
        assert steps_missing(d, "fx") == "brainstorming", steps_missing(d, "fx")
        code, out = cap(["approval", "fx", "ship"], d)
        assert code == 2 and 'cannot ship: missing step "brainstorming"' in out, (code, out)
        code, out = cap(["evidence", "fx", "--tests", "make test", "--result", "12 passed"], d)
        assert code == 1 and "missing step" in out, (code, out)
        d, wt, first, tip = st_repo("superpowers", day="2026-11-28")
        assert steps_missing(d, "fx") == "~nosteps"
        d, wt, first, tip = st_repo("superpowers", day="2026-11-29")
        write(json.dumps({"framework": "superpowers", "tests": "make test", "steps": False, "ready": [], "done": []}), os.path.join(d, ".claude/kanban.json"))
        assert steps_missing(d, "fx") == "~nosteps"
        # lean default: no steps key means steps off; a card ships with no step log, and the hook neither denies nor reminds
        assert DEFAULTS["steps"] is False
        d, wt, first, tip = st_repo("superpowers", day="2026-11-29")
        write(json.dumps({"framework": "superpowers", "tests": "make test", "ready": [], "done": []}), os.path.join(d, ".claude/kanban.json"))
        assert load_config(d)["steps"] is False and "Steps" not in scratchpad_sections(read(os.path.join(d, "docs/superpowers/scratchpads/fx.md")))
        for argv in (["gate"], ["evidence", "fx", "--tests", "make test", "--result", "12 passed"], ["approval", "fx", "ship"]):
            code, out = cap(argv, d)
            assert code == 0 and "WARNING: fx" not in out and "Missing" not in out and "step" not in out.lower(), (argv, code, out)
        to_qa(d, "fx")
        code, out = cap(["archive", "fx"], d)
        assert code == 0 and "step" not in out.lower() and "WARNING" not in out, (code, out)
        d, wt, first, tip = st_repo("superpowers", day="2026-11-29")
        write(json.dumps({"framework": "superpowers", "tests": "make test", "ready": [], "done": []}), os.path.join(d, ".claude/kanban.json"))
        for call_ in ({"tool_input": {"description": "implement: build", "prompt": "just do it"}},
                      {"tool_input": {"description": "tests: run", "prompt": "run them"}},
                      {"tool_input": {"command": "make test", "description": "run tests"}}):
            assert hook(d, call_) is None, call_
        assert steps_reminder(d, {"tool_input": {"description": "implement: build", "prompt": "no header"}}) is None
        # small cards have no planning steps to skip
        d, wt, first, tip = st_repo("superpowers", size="small", card_extra="Kind: bug. ")
        sp = os.path.join(d, "docs/superpowers/scratchpads/fx.md")
        write(read(sp).replace("## Done", "## Notes\n\nHot fix: outage\n\n## Done"), sp)
        code, out = cap(["step", "fx", "--skip-planning", "outage, no time to plan"], d)
        assert code == 1 and "small cards have no planning steps" in out, (code, out)
        assert ROLE_OF["requesting-code-review"] == "final_review"
        # speckit: the specs-file proof is scoped to the card's Spec: folder
        d, wt, first, tip = st_repo("speckit", card_extra="")
        cp = os.path.join(d, "backlog.md")
        write(read(cp).replace("Spec: `docs/superpowers/specs/fx.md`", "Spec: `specs/001-a/spec.md`"), cp)
        write("s\n", os.path.join(d, "specs/002-b/spec.md"))
        git(d, "add", "-A")
        git(d, "commit", "-qm", "other spec")
        _, parts_card = None, _steps_card(d, "fx")
        try:
            _step_proof(d, {"proof": "specs-file"}, "specify", "", {"Branch": "feat/fx"}, parts_card, load_config(d))
            raise AssertionError("another feature's spec.md must not count")
        except BoardError as e:
            assert "specs/001-a/spec.md" in str(e), e
        # archive takes the steps lock; the hook checks the tests command before it parses the board
        import inspect
        assert "_steps_lock" in inspect.getsource(archive)
        d, wt, first, tip = st_repo("superpowers", tests="make test")
        os.remove(os.path.join(d, "backlog.md"))  # no board to parse: a plain command is still answered before the board is read
        assert steps_reminder(d, {"tool_input": {"command": "ls", "description": "x"}}) is None

        # brief: the filled header for a subagent; hook reminders (advice, never a deny)
        d, wt, first, tip = st_repo("superpowers")
        code, out = cap(["brief", "fx", "test-driven-development", "--role", "implement"], d)
        assert code == 0 and "Framework: superpowers" in out and "Invoke first: superpowers:test-driven-development" in out, (code, out)
        assert "Card: x   Task:" in out and "Autonomous:" in out and "Role: implement" in out, out
        assert "board.py step fx" not in out.split("Autonomous:")[0] and "When done run" not in out, "only the tests role logs a step: " + out
        code, out = cap(["brief", "fx", "tests"], d)
        assert code == 0 and "Role: tests" in out and 'board.py step fx tests --note "' in out, (code, out)
        code, out = cap(["brief", "fx", "receiving-code-review"], d)
        assert code == 0 and "lead only" in out, (code, out)
        code, out = cap(["brief", "fx", "bogus"], d)
        assert code == 1 and "not a step of superpowers" in out, (code, out)
        code, out = cap(["brief", "nope", "tests"], d)
        assert code == 1, (code, out)
        for fw in ("speckit", "bmad", "none"):
            d2, _, _, _ = st_repo(fw)
            code, out = cap(["brief", "fx", steps_expected(fw, "project")[-1]], d2)
            assert code == 0 and "Invoke first: " in out and ("Framework: %s" % ("plain" if fw == "none" else fw)) in out, (fw, code, out)

        def ctx(r):
            return (r or {}).get("hookSpecificOutput", {})
        r = hook(d, {"tool_input": {"description": "implement: build the thing", "prompt": "Do it."}})
        assert "board.py brief" in ctx(r).get("additionalContext", "") and "permissionDecision" not in ctx(r), r
        assert hook(d, {"tool_input": {"description": "implement: build", "prompt": "Framework: superpowers\nInvoke first: x"}}) is None
        assert hook(d, {"tool_input": {"description": "other: docs", "prompt": "Do it."}}) is None
        assert hook(d, {"tool_input": {"description": "intake: optimize", "prompt": "Do it."}}) is None
        r = hook(d, {"tool_input": {"command": "make test", "description": "run them"}})
        assert "tests role" in ctx(r).get("additionalContext", "") and "permissionDecision" not in ctx(r), r
        assert hook(d, {"tool_input": {"command": "make test", "description": "tests-native: the lead acts as tests"}}) is None
        assert hook(d, {"tool_input": {"command": "ls"}}) is None
        d3, _, _, _ = st_repo("superpowers", tests="")
        assert hook(d3, {"tool_input": {"command": ""}}) is None and hook(d3, {"tool_input": {"command": "make test"}}) is None, "no config tests, no reminder"

        # brief pastes the accepted lessons; the Agent reminder fires once per card step, and only after a cheap check
        assert "<lessons from" not in cap(["brief", "fx", "tests"], d)[1] and "Lessons: none accepted yet" in cap(["brief", "fx", "tests"], d)[1], "no lessons file"
        write("# Kanban lessons\n- Never pkill the web server. [Labcdef] (a, b)\n- Log steps right after they ran. [L123456] (c)\n", os.path.join(d, ".claude/kanban-lessons.md"))
        out = cap(["brief", "fx", "tests"], d)[1]
        assert "- Never pkill the web server." in out and "- Log steps right after they ran." in out and "[L" not in out, out
        assert "CLAUDE.md" in out and "paste" in out.lower(), out
        d, wt, first, tip = st_repo("superpowers")
        agent = {"tool_input": {"description": "implement: build the thing", "prompt": "Do it."}}
        assert "board.py brief" in ctx(hook(d, agent)).get("additionalContext", "")
        assert hook(d, agent) is None, "second brief in the same step: no second reminder"
        st_pad(d, full[:1], tip)
        assert "board.py brief" in ctx(hook(d, agent)).get("additionalContext", ""), "a logged step reopens the reminder"
        real_load, calls = globals()["load_config"], []
        globals()["load_config"] = lambda *a, **k: calls.append(1) or real_load(*a, **k)
        try:
            for cheap in ({"tool_input": {"description": "other: docs", "prompt": "x"}}, {"tool_input": {"description": "Explore", "prompt": "x"}},
                          {"tool_input": {"command": "ls", "description": "tests-native: x"}}):
                assert steps_reminder(d, cheap) is None and not calls, (cheap, calls)
        finally:
            globals()["load_config"] = real_load
        # a legitimate redo with every step logged is not refused
        st_pad(d, full, tip)
        for redo in ("tests", "requesting-code-review"):
            code, out = cap(["step", "fx", redo, "--note", "make test -> 12 passed on " + tip], d)
            assert code == 0, (redo, code, out)

        # card modal data: Steps text and the expected list; old scratchpads (no Steps) load with empty steps
        d, wt, first, tip = st_repo("superpowers")
        st_pad(d, full[:2] + [("writing-plans", "SKIPPED", "<script>alert(1)</script> | hot fix")], tip)
        story = card_story(d, "fx")
        assert "<script>alert(1)</script>" in story["sections"]["steps"] and "- 1 " + full[0] in story["sections"]["steps"], story["sections"]
        assert story["fields"]["framework"] == "superpowers" and story["fields"]["steps_expected"] == steps_expected("superpowers", "project"), story["fields"]
        d, wt, first, tip = st_repo("superpowers")
        story = card_story(d, "fx")
        assert story["sections"]["steps"] == "" and story["fields"]["steps_expected"] == steps_expected("superpowers", "project"), story
        # a speckit / bmad project: the card, gate, step and board JSON all use that framework's own steps
        for fw, own in (("speckit", "specify"), ("bmad", "analyst")):
            d, wt, first, tip = st_repo(fw)
            fwfull = steps_expected(fw, "project")
            assert own in fwfull and "brainstorming" not in fwfull, (fw, fwfull)
            st_pad(d, fwfull[:1], tip)
            story = card_story(d, "fx")
            assert story["fields"]["framework"] == fw and story["fields"]["steps_expected"] == fwfull, (fw, story["fields"])
            code, out = cap(["gate"], d)
            assert code == 0 and "next: %s" % fwfull[1] in out and "writing-plans" not in out, (fw, code, out)
            code, out = cap(["step", "fx", "brainstorming", "--note", "x"], d)
            assert code == 1 and "not a step of %s" % fw in out, (fw, code, out)
            pane = json.loads(cap(["json"], d)[1])["doing"]
            assert pane["next_step"] == fwfull[1], (fw, pane)
            st_pad(d, fwfull, tip)
            assert json.loads(cap(["json"], d)[1])["doing"]["next_step"] == "", fw
        d, wt, first, tip = st_repo("none", size="")
        assert card_story(d, "fx-card")["fields"]["framework"] == "none" and card_story(d, "fx-card")["fields"]["steps_expected"] == steps_expected("none", ""), card_story(d, "fx-card")["fields"]

        # Definition of Ready (gate before build) and Definition of Done (ship, approval ship)
        assert DEFAULTS["ready"] == ["size", "accept"] and DEFAULTS["done"] == ["tests", "checks", "release"]
        dd_head = '- **Dd** (asked 2026-01-01) \u2014 user: "x". Size: %s. Phase: %s. Branch: `feat/dd`. Scratchpad: `docs/superpowers/scratchpads/dd.md`.\n%s'
        dd_board = "# P\n\nBoard: running\n\n## Doing\n\n%s\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"
        dd_accept = "  Accept: a works; b works.\n"

        def dd_repo(size="small", phase="build", accept=dd_accept, config=None, pad=""):
            files = {"backlog.md": dd_board % (dd_head % (size, phase, accept)), "docs/superpowers/scratchpads/dd.md": "# Scratchpad: Dd\n\n## Branch\n\nfeat/dd\n\n" + pad}
            if config is not None:
                files[".claude/kanban.json"] = json.dumps(config)
            return git_repo(files)
        good_pad = "## Evidence\n\n- Tests: `make test` -> 12 passed (on abc1234)\n- Diff: 1 file\n- [x] a works \u2014 ran\n- [x] b works \u2014 ran\n\n## Release\n\nDd now works.\n"
        code, out = cap(["gate"], dd_repo())
        assert code == 0 and "Go on." in out, "sized card with Accept passes the default ready checklist: " + out
        code, out = cap(["gate"], dd_repo(accept=""))
        assert code == 1 and out == "Not ready: no Accept line (write it at sizing)\n", out
        code, out = cap(["gate"], dd_repo(size="?"))
        assert code == 1 and out.startswith("Not ready: not sized") and "Accept" not in out, out
        code, out = cap(["gate"], dd_repo(size="?", accept=""))
        assert code == 1 and "not sized" in out and "no Accept line" in out, "every missing item is named: " + out
        assert cap(["gate"], dd_repo(accept="", phase="intake"))[0] == 0, "ready is checked only at the build phase"
        assert cap(["gate"], dd_repo(size="?", accept="", config={"ready": []}))[0] == 0, "an empty ready list turns the check off"
        code, out = cap(["gate"], dd_repo(size="?", accept="", config={"ready": ["accept"]}))
        assert code == 1 and "no Accept line" in out and "not sized" not in out, "a trimmed list checks only what is left: " + out
        assert cap(["gate"], dd_repo(accept="  Accept: \"q\".\n"))[0] == 1, "an invalid Accept line is not ready"
        # done: each item refused on its own, then all met
        for pad, want, absent in (("", ("tests", "checks", "release"), ()),
                                  (good_pad.replace("- Tests: `make test` -> 12 passed (on abc1234)\n", ""), ("tests",), ("checks", "release")),
                                  (good_pad.replace("- Tests: `make test` -> 12 passed", "- Tests: `make test` -> 2 failed"), ("tests",), ("checks", "release")),
                                  (good_pad.replace("- [x] b works \u2014 ran\n", ""), ("checks",), ("tests", "release")),
                                  (good_pad.replace("Dd now works.", "none"), ("release",), ("tests", "checks"))):
            d = dd_repo(pad=pad)
            code, out = cap(["approval", "dd", "ship"], d)
            assert code != 0 and "cannot ship: not done: " in out, (want, code, out)
            for item in want:
                assert "%s: " % item in out, (item, out)
            for item in absent:
                assert "%s: " % item not in out, (item, out)
        assert "1 of 2 Accept items" in cap(["approval", "dd", "ship"], dd_repo(pad=good_pad.replace("- [x] b works \u2014 ran\n", "")))[1]
        code, out = cap(["approval", "dd", "ship"], dd_repo(pad=good_pad))
        assert code == 0 and "not done" not in out, "all done items met: " + out
        assert cap(["approval", "dd", "ship"], dd_repo(config={"done": []}))[0] == 0, "an empty done list turns the check off"
        code, out = cap(["approval", "dd", "ship"], dd_repo(config={"done": ["release"]}, pad=good_pad.replace("Dd now works.", "")))
        assert code != 0 and "release: " in out and "tests: " not in out, out
        # the real starting state: this repo's backlog.md, a Doing card that is sized and has Accept
        real_backlog = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "backlog.md")
        if os.path.isfile(real_backlog):
            real = read(real_backlog)
            for sec, body in (("Doing", "\n" + dd_head % ("small", "build", dd_accept) + "\n"), ("Ready for review", "\n"), ("QA", "\n")):  # whatever the live board holds, only the inserted card is in flight
                real = re.sub(r"(?s)(^## %s\n).*?(?=^## )" % sec, lambda m: m.group(1) + body, real, count=1, flags=re.M)
            assert dd_head % ("small", "build", dd_accept) in real, "the real backlog has a Doing section to fill"
            d = git_repo({"backlog.md": real, "docs/superpowers/scratchpads/dd.md": "# Scratchpad: Dd\n"})
            code, out = cap(["gate"], d)
            assert code == 0 and "Go on." in out, "the real board passes ready for a sized card with Accept: " + out
            d = git_repo({"backlog.md": real.replace(dd_accept, ""), "docs/superpowers/scratchpads/dd.md": "# Scratchpad: Dd\n"})
            assert cap(["gate"], d)[0] == 1, "and refuses it without Accept"
        base_cfg = {"framework": "none", "models": {"orchestrator": {"model": "sonnet"}}}
        for key, known in (("ready", READY_ITEMS), ("done", DONE_ITEMS)):
            assert key not in check_setup(base_cfg)[0], "an absent list is left out, so the saved value stays"
            assert check_setup({**base_cfg, key: []})[0][key] == [], "an empty list is kept: it turns the check off"
            assert check_setup({**base_cfg, key: [known[-1], known[0]]})[0][key] == [known[0], known[-1]], "kept in the built-in order"
            for bad in (["nope"], "size", [1], [known[0], "x"], {"a": 1}):
                try:
                    check_setup({**base_cfg, key: bad})
                except BoardError as e:
                    assert str(e).startswith(key + " must be a list of: "), e
                else:
                    raise AssertionError("check_setup accepted %s=%r" % (key, bad))
        setup_js, setup_html = read(os.path.join(WEB, "setup.js")), read(os.path.join(WEB, "setup.html"))
        for key, box in (("ready", "ready-list"), ("done", "done-list")):
            assert 'id="%s"' % box in setup_html and 'id="err-%s"' % key in setup_html and '"%s"' % box in setup_js and "%s: Array" % key in setup_js, key

        # approval gates: the card waits on the user unless the gate is off or approved
        ag_card = ('- **Ag** (asked 2026-01-01) \u2014 user: "x". Size: small. Phase: build. Branch: `feat/ag`. '
                   'Scratchpad: `docs/superpowers/scratchpads/ag.md`.\n  Prompt: P.\n')
        ag_board = "# P\n\nBoard: running\n\n## Doing\n\n" + ag_card + "\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"

        def ag_repo(gates, files=("a.txt",), approved=""):
            d = git_repo({"backlog.md": ag_board.replace("\n## Backlog", approved + "\n## Backlog", 1) if approved else ag_board, "a0.txt": "0\n"})
            git(d, "checkout", "-q", "-b", "feat/ag")
            for f in files:
                write("x\n", os.path.join(d, f))
            git(d, "add", "-A")
            git(d, "commit", "-qm", "work")
            git(d, "checkout", "-q", "main")
            if gates is not None:
                write(json.dumps({"gates": gates, "ready": [], "done": []}), os.path.join(d, ".claude", "kanban.json"))
            return d
        d = ag_repo(None)
        assert load_config(d)["gates"] == [] and cap(["approval", "ag", "ship"], d)[0] == 0, "no gates: pass"
        assert "approve" not in read(os.path.join(d, "backlog.md")), "nothing written"
        d = ag_repo(["ship"])
        code, out = cap(["approval", "ag", "ship", "--why", "release v1"], d)
        bl = read(os.path.join(d, "backlog.md"))
        assert code == 1 and "Waits on you: approve ship" in out, (code, out)
        assert bl.split("## Blocked")[1].count("**Ag**") == 1 and "**Ag**" not in bl.split("## Blocked")[0].split("## Doing")[1], bl
        assert "Waits on you: approve ship \u2014 release v1." in bl and "Branch: `feat/ag`" in bl and "Prompt: P." in bl, bl
        assert git(d, "log", "-1", "--format=%s").stdout.startswith("backlog.md: Ag blocked"), git(d, "log", "-1").stdout
        assert cap(["approval", "ag", "spec"], ag_repo(["ship"]))[0] == 0, "an unlisted gate passes"
        assert cap(["approval", "ag", "bogus"], d)[0] == 2 and cap(["approval", "../x", "ship"], d)[0] == 2, "errors exit 2, not 1"
        assert cap(["approval", "zz", "ship"], d)[0] == 2, "not the Doing card is an error"
        d = ag_repo(["ship"], approved="  Approved (you, 2026-11-28): ship\n")
        assert cap(["approval", "ag", "ship"], d)[0] == 0 and "Blocked" not in cap(["approval", "ag", "ship"], d)[1], "approved passes"

        # notifications: logged always, delivered only when kanban.json asks; card text never reaches a shell
        sent = {"bell": 0, "desktop": []}
        real_bell, real_desktop = _bell, _desktop
        globals()["_bell"] = lambda: sent.__setitem__("bell", sent["bell"] + 1)
        globals()["_desktop"] = lambda t, m: sent["desktop"].append((t, m))
        try:
            d = ag_repo(None)
            nlog = notify_log(d)
            assert nlog == os.path.join(os.path.realpath(d), ".git", "kanban-notify.jsonl"), nlog
            assert load_config(d)["notify"] == {"desktop": False, "bell": False, "command": ""}, "off by default"
            assert cap(["notify", "shipped", "T1", "--detail", "v1"], d)[0] == 0
            row = json.loads(read(nlog).splitlines()[-1])
            assert (row["event"], row["title"], row["detail"]) == ("shipped", "T1", "v1") and row["ts"] > 0
            assert sent == {"bell": 0, "desktop": []}, "disabled by default does nothing else"
            assert cap(["notify", "bogus", "T"], d)[0] == 1
            assert len(read(nlog).splitlines()) == 1, "unknown event not logged"
            for i in range(450):
                notify(d, "blocked", "n%d" % i)
            lines = read(nlog).splitlines()
            assert len(lines) <= 400 and [json.loads(l)["title"] for l in lines[-200:]] == ["n%d" % i for i in range(250, 450)], "trimmed lazily, last 200 intact"
            write(json.dumps({"notify": {"bell": True, "desktop": True, "command": "printf '%s|%s|%s' \"$KANBAN_EVENT\" \"$KANBAN_TITLE\" \"$KANBAN_DETAIL\" > out.txt; touch pwned"}}),
                  os.path.join(d, ".claude", "kanban.json"))
            evil = "x $(touch hacked); `touch hacked2` \"; touch hacked3 #"
            notify(d, "blocked", evil, "a'b")
            assert sent["bell"] == 1 and sent["desktop"] == [("Kanban: blocked", evil + ": a'b")], sent
            assert read(os.path.join(d, "out.txt")) == "blocked|%s|a'b" % evil, "card text arrives only through env vars"
            assert not any(os.path.exists(os.path.join(d, f)) for f in ("hacked", "hacked2", "hacked3")), "no shell interpolation"
            assert os.path.exists(os.path.join(d, "pwned")), "the user's own command ran"
            write(json.dumps({"notify": {"command": "exec sleep 5"}}), os.path.join(d, ".claude", "kanban.json"))
            t0 = time.time()
            notify(d, "shipped", "slow", timeout=0.3)
            assert time.time() - t0 < 3 and json.loads(read(nlog).splitlines()[-1])["title"] == "slow", "timeout handled, event kept"
            write(json.dumps({"notify": {"command": "exit 3"}}), os.path.join(d, ".claude", "kanban.json"))
            assert cap(["notify", "shipped", "failing"], d)[0] == 0, "a failing command never fails the board"
            # the approval gate logs a gate event
            d = ag_repo(["ship"])
            assert cap(["approval", "ag", "ship"], d)[0] == 1
            row = json.loads(read(notify_log(d)).splitlines()[-1])
            assert (row["event"], row["title"]) == ("gate", "Ag") and "approve ship" in row["detail"], row
            # /api/digest: token, since filter
            import urllib.error
            import urllib.request
            dsrv, dtok = make_server(d, False)
            threading.Thread(target=dsrv.serve_forever, daemon=True).start()
            try:
                def dcall(path, header=True):
                    req = urllib.request.Request("http://127.0.0.1:%d%s" % (dsrv.server_address[1], path), headers={"X-Token": dtok} if header else {})
                    try:
                        with urllib.request.urlopen(req) as r:
                            return r.status, json.loads(r.read())
                    except urllib.error.HTTPError as e:
                        return e.code, json.loads(e.read())
                assert dcall("/api/digest", header=False)[0] == 403, "digest needs the token"
                st, dg = dcall("/api/digest")
                assert st == 200 and [e["event"] for e in dg["events"]] == ["gate"] and dg["now"] >= dg["events"][0]["ts"], dg
                assert dcall("/api/digest?since=%s" % dg["now"])[1]["events"] == [], "nothing after now"
                assert dcall("/api/digest?since=junk")[1]["events"] == dg["events"], "junk since means everything"
                notify(d, "shipped", "Later")
                assert [e["title"] for e in dcall("/api/digest?since=%s" % dg["now"])[1]["events"]] == ["Later"]
            finally:
                dsrv.shutdown()
                dsrv.server_close()
        finally:
            globals()["_bell"], globals()["_desktop"] = real_bell, real_desktop
        assert cap(["approval", "ag", "spec"], ag_repo(["spec"], approved="  Approved (you, 2026-11-28): ship\n"))[0] == 1, "another gate's approval does not count"
        for files, hit in ((("package-lock.json",), 1), (("src/requirements-dev.txt",), 1), (("go.mod",), 1), (("a.txt",), 0)):
            code, out = cap(["approval", "ag", "dependency"], ag_repo(["dependency"], files))
            assert code == hit, (files, code, out)
        for files, hit in ((("db/migrations/001.py",), 1), (("q.sql",), 1), (("db/migrate/x.rb",), 1), (("src/migration.py",), 0)):
            code, out = cap(["approval", "ag", "migration"], ag_repo(["migration"], files))
            assert code == hit, (files, code, out)
        assert cap(["approval", "ag", "dependency"], ag_repo(["spec"], ("package.json",)))[0] == 0, "dependency gate off"
        # terminal approve: same move as the web Approve; a quote that says "Waits on you" does not count
        d = ag_repo(["ship"])
        cap(["approval", "ag", "ship"], d)
        assert cap(["approve", "ag", "bogus"], d)[0] == 1 and cap(["approve", "ag", "spec"], d)[0] == 1, "wrong gate refused"
        code, out = cap(["approve", "ag", "ship"], d)
        bl = read(os.path.join(d, "backlog.md"))
        assert code == 0 and bl.split("## Backlog")[1].split("## Blocked")[0].count("**Ag**") == 1, (code, out, bl)
        assert "Approved (you, %s): ship" % date.today().isoformat() in bl and "Waits on you" not in bl, bl
        assert cap(["approve", "ag", "ship"], d)[0] == 1, "no longer blocked"
        assert cap(["approval", "ag", "ship"], d)[0] == 2, "not in Doing: an error, not Blocked"
        code, out = cap(["pick"], d)
        assert out == 'Resume: "Ag" (Phase: build)\n', out

        # flow metrics: derived from backlog.md history with set commit dates; no per-card git calls
        T0 = 1793491200  # 2026-11-01 00:00 UTC

        def fm_commit(d, hours, files, msg="board"):
            for rel, body in files.items():
                write(body, os.path.join(d, rel))
            env = dict(os.environ, GIT_AUTHOR_DATE="%d +0000" % (T0 + hours * 3600), GIT_COMMITTER_DATE="%d +0000" % (T0 + hours * 3600))
            subprocess.run(["git", "-C", d, "add", "-A"], check=True, env=env)
            subprocess.run(["git", "-C", d, "commit", "-q", "--allow-empty", "-m", msg], check=True, env=env)

        def fm_board(doing="", backlog="", blocked="", shipped=""):
            return "# P\n\nBoard: running\n\n## Doing\n\n%s\n## Backlog\n\n%s\n## Blocked\n\n%s\n## Shipped\n\n%s\n" % (doing, backlog, blocked, shipped)

        def fm_card(t, extra=""):
            return '- **%s** (asked 2026-11-01) \u2014 user: "x". Size: small.%s\n' % (t, extra)

        def fm_ship(t, slug):
            return "- **%s** \u2014 v0.1.0 (2026-11-02): done. Story: `docs/superpowers/cards/%s.md`.\n" % (t, slug)

        fm = git_repo({"backlog.md": fm_board(backlog=fm_card("A") + fm_card("B"))})
        fm_commit(fm, 0, {"backlog.md": fm_board(backlog=fm_card("A") + fm_card("B"), shipped="")})
        fm_commit(fm, 1, {"backlog.md": fm_board(doing=fm_card("A"), backlog=fm_card("B"))})
        fm_commit(fm, 11, {"backlog.md": fm_board(backlog=fm_card("B"), blocked=fm_card("A"))})
        fm_commit(fm, 15, {"backlog.md": fm_board(doing=fm_card("A"), backlog=fm_card("B"))})
        story = lambda fix: "# S\n\n## Done\n\n- build \u2014 abc\n%s\n## Notes\n\n- fix in notes does not count\n" % ("- fix wave \u2014 def\n" if fix else "")
        fm_commit(fm, 25, {"backlog.md": fm_board(doing=fm_card("B"), shipped=fm_ship("A", "a")), "docs/superpowers/cards/a.md": story(True)})
        fm_commit(fm, 27, {"backlog.md": fm_board(shipped=fm_ship("B", "b") + fm_ship("A", "a")), "docs/superpowers/cards/b.md": story(False)})
        fm_commit(fm, 30, {"backlog.md": fm_board(backlog=fm_card("B") + fm_card("C", " Follow-up of: `docs/superpowers/cards/a.md` (v0.1.0). Kind: bug."), shipped=fm_ship("A", "a"))})
        fm_commit(fm, 31, {"CHANGELOG.md": "# C\n\n## [0.1.0] - 2026-11-02\n\n### Reverted\n- x\n\n## [0.0.1] - 2026-11-01\n\n### Removed\n- y\n"}, "Revert: x")
        calls = []
        real_git = globals()["git"]
        globals()["git"] = lambda r, *a, **k: (calls.append(a), real_git(r, *a, **k))[1]
        try:
            m = flow_metrics(fm, 30, now=T0 + 40 * 3600)
        finally:
            globals()["git"] = real_git
        assert sum(1 for a in calls if "-p" in a) == 1, "one history pass, not a git call per card: %s" % calls
        w = m["window"]
        assert w["shipped"]["n"] == 2 and w["cycle"]["n"] == 2, w
        assert w["cycle"]["median"] == 13 * 3600 and w["cycle"]["p85"] == 24 * 3600, w["cycle"]
        assert w["blocked"]["seconds"] == 4 * 3600 and abs(w["blocked"]["share"] - 14400 / 93600) < 0.001, w["blocked"]
        assert w["fix_rounds"]["n"] == 1 and w["fix_rounds"]["with_fix"] == 1 and w["fix_rounds"]["rate"] == 1.0, w["fix_rounds"]
        assert w["reopened"]["count"] == 2, w["reopened"]  # B back in Backlog, A cited by a follow-up card (B has no story line now: not counted in fix rounds)
        assert w["rollbacks"]["count"] == 2 and w["rollbacks"]["n"] == 2, w["rollbacks"]
        assert w["rollbacks"]["text"] == "2 rollbacks in 2 releases", w["rollbacks"]  # Removed is not a rollback
        assert metrics_cache_path(fm).startswith(os.path.realpath(os.path.join(fm, ".git"))) or metrics_cache_path(fm).startswith(os.path.join(fm, ".git")), metrics_cache_path(fm)
        assert not os.path.exists(os.path.join(fm, ".claude", "kanban-metrics.json")), "no cache file in the working tree"
        assert git(fm, "status", "--porcelain").stdout.strip() == "", git(fm, "status", "--porcelain").stdout
        assert w["shipped"]["per_week"] == round(2 / (7 / 7), 2), "span is first ship to now, at least a week: %s" % w["shipped"]
        assert all(v["few"] for v in w.values()) and m["all"]["shipped"]["n"] == 2, "under 5 cards: too few"
        assert "too few cards" in metrics_text(m) and "n=2" in metrics_text(m)
        assert flow_metrics(fm, 1, now=T0 + 100 * 3600)["window"]["shipped"]["n"] == 0, "outside the window"
        head1 = json.load(open(metrics_cache_path(fm)))["head"]
        fm_commit(fm, 33, {"backlog.md": fm_board(backlog=fm_card("B"), shipped=fm_ship("A", "a"))})
        flow_metrics(fm, 30, now=T0 + 40 * 3600)
        cached = json.load(open(metrics_cache_path(fm)))
        assert cached["head"] != head1 and cached["head"] == git(fm, "log", "-1", "--format=%H", "--", "backlog.md").stdout.strip(), "new commit rebuilds the cache"
        code, out = cap(["metrics", "--json", "--days", "30"], fm)
        assert code == 0 and set(json.loads(out)["window"]) == {"shipped", "cycle", "blocked", "fix_rounds", "reopened", "rollbacks"}, out
        code, out = cap(["metrics"], fm)
        assert code == 0 and "Cycle time" in out and "Last 30 days" in out, out
        assert cap(["metrics", "--days", "x"], fm)[0] == 1

        # a title in Shipped and Backlog/Doing at once: reopened, and the second cycle is measured; exact-path follow-ups
        fr = git_repo({"backlog.md": fm_board()})
        fm_commit(fr, 0, {"backlog.md": fm_board(doing=fm_card("D"))})
        fm_commit(fr, 10, {"backlog.md": fm_board(shipped=fm_ship("D", "d")), "docs/superpowers/cards/d.md": "# S\n\n## Done\n\n- review fix \u2014 a\n"})
        fm_commit(fr, 20, {"backlog.md": fm_board(backlog=fm_card("D") + fm_card("Sub", " Follow-up of: `docs/superpowers/cards/dx.md` (v0.1.0)."), shipped=fm_ship("D", "d"))})
        fm_commit(fr, 30, {"backlog.md": fm_board(doing=fm_card("D"), shipped=fm_ship("D", "d"))})
        fm_commit(fr, 36, {"backlog.md": fm_board(shipped=fm_ship("D", "d").replace("**D**", "~~**D**~~"))})
        r = flow_metrics(fr, 30, now=T0 + 40 * 3600)["all"]
        assert r["shipped"]["n"] == 2 and r["cycle"]["n"] == 2 and r["reopened"]["count"] == 1, r
        assert r["cycle"]["median"] == 8 * 3600 and r["cycle"]["p85"] == 10 * 3600, r["cycle"]
        assert r["fix_rounds"]["n"] == 2 and r["fix_rounds"]["with_fix"] == 2, "story_fixed matches 'review fix'; a struck Shipped line still has its story"

        # user words that merely contain "Follow-up of: `...`" never count as a follow-up
        fw = git_repo({"backlog.md": fm_board()})
        fm_commit(fw, 0, {"backlog.md": fm_board(doing=fm_card("E"))})
        fm_commit(fw, 10, {"backlog.md": fm_board(shipped=fm_ship("E", "e")), "docs/superpowers/cards/e.md": "# S\n"})
        words = '- **Talk** (asked 2026-11-01) \u2014 user: "Follow-up of: `docs/superpowers/cards/e.md` hi". Size: small.\n'
        fm_commit(fw, 20, {"backlog.md": fm_board(backlog=words, shipped=fm_ship("E", "e"))})
        assert flow_metrics(fw, 30, now=T0 + 40 * 3600)["all"]["reopened"]["count"] == 0, "words are not a follow-up field"
        fm_commit(fw, 25, {"backlog.md": fm_board(backlog=fm_card("Real", " Follow-up of: `docs/superpowers/cards/e.md` (v0.1.0)."), shipped=fm_ship("E", "e"))})
        assert flow_metrics(fw, 30, now=T0 + 40 * 3600)["all"]["reopened"]["count"] == 1, "the parsed field counts"

        gp = git_repo({"backlog.md": "# Project\n\nBoard: paused\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"
                                     "- **Old card** — v0.3.0 (2026-11-28): did it. Story: `docs/superpowers/cards/old.md`.\n"})
        assert not any("Old card" in m for m in gaps(Board(gp))), gaps(Board(gp))
    finally:
        for r in repos:
            shutil.rmtree(r)
    # card_story and archive regressions: a huge prompt ends within the cap; a Shipped slug past 40 resolves;
    # the timeline sorts by absolute time; archive --from a commit without backlog.md fails and writes nothing
    extra = []
    try:
        def mkrepo():
            r = os.path.realpath(tempfile.mkdtemp())
            extra.append(r)
            git(r, "init", "-q", "-b", "main")
            for a in (["config", "user.email", "t@example.com"], ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
                git(r, *a)
            return r

        def story_or_none(root, slug):
            try:
                return card_story(root, slug)
            except BoardError:
                return None

        hr = mkrepo()
        plan = "# Plan\n\n" + "".join("### Task %d: %s\n\nx\n\n" % (n, ("t%05d " % n) + "x" * 52) for n in range(1, 4001))
        write("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n- **Huge card** (asked 2026-01-01) — user: \"big\". Size: small. "
              "Plan: `docs/superpowers/plans/huge.md`.\n  Prompt: Big.\n\n## Blocked\n\n## Shipped\n\n", os.path.join(hr, "backlog.md"))
        write(plan, os.path.join(hr, "docs/superpowers/plans/huge.md"))
        git(hr, "add", "-A")
        git(hr, "commit", "-qm", "start")
        got = {}
        th = threading.Thread(target=lambda: got.update(r=card_story(hr, "huge-card")), daemon=True)
        th.start()
        th.join(5)
        assert not th.is_alive(), "card_story hangs on a Backlog card with a 4000-task plan"
        assert len(json.dumps(got["r"]).encode()) <= 65536 and got["r"]["truncated"] is True, len(json.dumps(got["r"]).encode())

        sr = mkrepo()
        shipped = "".join("- **Card %d** — v0.1.%d (2026-11-28): did %d. Story: `docs/superpowers/cards/card%d.md`.\n" % (n, 46 - n, n, n)
                          for n in range(1, 46))
        write("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n" + shipped, os.path.join(sr, "backlog.md"))
        write("# Scratchpad: Card 45\n\n## Done\n\n- old one\n\n", os.path.join(sr, "docs/superpowers/cards/card45.md"))
        git(sr, "add", "-A")
        git(sr, "commit", "-qm", "start")
        old = story_or_none(sr, "card45")
        assert old is not None and old["column"] == "shipped" and "old one" in old["sections"]["done"], old

        tr = mkrepo()
        write("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n- **Tl card** (asked 2026-01-01) — user: \"tl\". Size: small. "
              "Scratchpad: `docs/superpowers/scratchpads/tl.md`.\n  Prompt: Tl.\n\n## Blocked\n\n## Shipped\n\n", os.path.join(tr, "backlog.md"))
        write("# Scratchpad: Tl card\n\n## Done\n\n- start\n\n", os.path.join(tr, "docs/superpowers/scratchpads/tl.md"))
        git(tr, "add", "-A")
        git(tr, "commit", "-qm", "start")
        for when, msg in (("2026-11-28T10:00:00+05:00", "scratchpad: tl one"), ("2026-11-28T09:00:00+00:00", "scratchpad: tl two")):
            write("# Scratchpad: Tl card\n\n## Done\n\n- %s\n\n" % msg, os.path.join(tr, "docs/superpowers/scratchpads/tl.md"))
            env = dict(os.environ, GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)
            subprocess.run(["git", "-C", tr, "commit", "-qam", msg], env=env, check=True)
        subs = [t["subject"] for t in card_story(tr, "tl")["timeline"] if t["subject"].startswith("scratchpad: tl")]
        assert subs == ["scratchpad: tl two", "scratchpad: tl one"], subs

        gv = mkrepo()
        ab_back = ("# Project\n\nBoard: running\n\n## Doing\n\n- **Ab card** (asked 2026-01-01) — user: \"ship ab\". Size: small. "
                   "Scratchpad: `docs/superpowers/scratchpads/ab.md`.\n  Prompt: Ship ab.\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n")
        write(ab_back, os.path.join(gv, "backlog.md"))
        write("# Scratchpad: Ab card\n\n## Done\n\n- x\n\n", os.path.join(gv, "docs/superpowers/scratchpads/ab.md"))
        git(gv, "add", "-A")
        git(gv, "commit", "-qm", "start")
        git(gv, "rm", "-q", "backlog.md")
        git(gv, "commit", "-qm", "drop backlog")
        gone = git(gv, "rev-parse", "HEAD").stdout.strip()
        write(ab_back, os.path.join(gv, "backlog.md"))
        code, _ = cap(["archive", "ab", "--from", gone], gv)
        assert code == 1 and not os.path.exists(os.path.join(gv, "docs/superpowers/cards/ab.md")), code
        assert read(os.path.join(gv, "backlog.md")) == ab_back, "--from a commit without backlog.md changed backlog.md"
    finally:
        for r in extra:
            shutil.rmtree(r)
    # update check: semver, 24 h throttle, silence on errors
    assert semver("v0.10.0") > semver("0.9.0") and semver("0.2.0") == semver("v0.2.0") and semver("x") is None
    data = tempfile.mkdtemp()
    saved_env = {k: os.environ.get(k) for k in ("CLAUDE_PLUGIN_DATA", "KANBAN_NO_UPDATE_CHECK")}
    try:
        os.environ["CLAUDE_PLUGIN_DATA"] = data
        os.environ.pop("KANBAN_NO_UPDATE_CHECK", None)

        class Latest(BaseHTTPRequestHandler):
            def do_GET(self):
                body = b'{"tag_name": "v99.0.0"}'
                self.send_response(200)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass
        assert RELEASES_URL == "https://api.github.com/repos/starskrime/openKanban/releases/latest", RELEASES_URL
        fake = ThreadingHTTPServer(("127.0.0.1", 0), Latest)
        threading.Thread(target=fake.serve_forever, daemon=True).start()
        try:
            url = "http://127.0.0.1:%d/" % fake.server_address[1]
            first = update_check(url)
            assert "v99.0.0 is available" in first and "/kanban update" in first
            assert update_check(url) == ""  # inside 24 h
            assert "available" in update_check(url, now=time.time() + 25 * 3600)  # a day later
        finally:
            fake.shutdown()
            fake.server_close()
        os.remove(os.path.join(data, "update-check"))
        assert update_check(url) == ""  # server gone: silent
        os.remove(os.path.join(data, "update-check"))
        os.environ["KANBAN_NO_UPDATE_CHECK"] = "1"
        assert update_check(url) == "" and not os.path.exists(os.path.join(data, "update-check"))
    finally:
        for k, v in saved_env.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        shutil.rmtree(data)
    # a slow pre-commit hook still commits; shipped keeps all 120 structured lines; status lists every shipped version
    nr = os.path.realpath(tempfile.mkdtemp())
    try:
        write(sample, os.path.join(nr, "backlog.md"))
        for args in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"],
                     ["config", "commit.gpgsign", "false"], ["add", "-A"], ["commit", "-qm", "start"]):
            subprocess.run(["git", "-C", nr] + args, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        pc_hook = os.path.join(nr, ".git", "hooks", "pre-commit")
        write("#!/bin/sh\nsleep 1.5\n", pc_hook)
        os.chmod(pc_hook, 0o755)
        t0 = time.monotonic()
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                code = run(["pause"], nr)
        finally:
            os.remove(pc_hook)
        assert time.monotonic() - t0 >= 1.4, "the commit waited for the slow hook"
        assert code == 0 and 'after "Alpha"' in read(os.path.join(nr, "backlog.md")), code
        assert git(nr, "status", "--porcelain").stdout == "" and not os.path.exists(os.path.join(nr, ".git", "index.lock")), "commit cut off"
        # instant: the pause commit path never passes a short timeout (a regression fails here without waiting)
        write(sample, os.path.join(nr, "backlog.md"))
        seen, real_run = [], subprocess.run
        subprocess.run = lambda *a, **k: (seen.append((a[0], k.get("timeout"))), real_run(*a, **k))[1]
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                run(["pause"], nr)
        finally:
            subprocess.run = real_run
        commits = [t for c, t in seen if "commit" in c]
        assert commits and all(t is None or t >= 60 for t in commits), commits

        head = "# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"
        many = "".join("- **Card %d** — v1.%d.0 (2026-11-28): did %d. Story: `docs/superpowers/cards/card%d.md`.\n" % (n, n, n, n)
                       for n in range(1, 121))
        write(head + many, os.path.join(nr, "backlog.md"))
        assert len(pane_data(Board(nr))["shipped"]) == 120, len(pane_data(Board(nr))["shipped"])

        write(head + "- **Alpha** — v0.4.0 (2026-11-29): a. Story: `docs/superpowers/cards/a.md`.\n"
                     "- **Beta** — v0.3.0 (2026-11-28): b. Story: `docs/superpowers/cards/b.md`.\n\n"
                     "v0.2.0 (2026-11-27): x. v0.1.0 (2026-11-26): y.\n", os.path.join(nr, "backlog.md"))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            run(["status"], nr)
        assert all(v in out.getvalue() for v in ("0.4.0", "0.3.0", "0.2.0", "0.1.0")), out.getvalue()
    finally:
        shutil.rmtree(nr)

    # web moves carry a whole card: sub-cards after a blank line go with it (one fresh board per case)
    head = "# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n"
    tail = "\n## Blocked\n\n## Shipped\n\n"
    a_block = ("- **A** (asked 2026-01-01) — user: \"a\". Size: small. Phase: intake.\n"
               "  - note\n\n"
               "  - **Sub** (asked 2026-01-01) — user: \"s\". Size: small.\n")
    b_line = "- **B** (asked 2026-01-01) — user: \"b\". Size: small. Phase: intake.\n"
    lroot = os.path.realpath(tempfile.mkdtemp())
    try:
        lpath = os.path.join(lroot, "backlog.md")
        for args in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"],
                     ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
            subprocess.run(["git", "-C", lroot] + args, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

        def fresh(backlog):
            with open(lpath, "w", encoding="utf-8") as f:
                f.write(head + backlog + tail)
            git(lroot, "add", "-A")
            assert git(lroot, "commit", "-q", "--allow-empty", "-m", "start").returncode == 0
            return Board(lroot)

        # 1. to Blocked: the whole block (note, blank, Sub) leaves Backlog together
        fresh(a_block + b_line)
        move_card(lroot, "A", "blocked", reason="x")
        b = Board(lroot)
        assert [c.title for c in b.cards("Backlog")] == ["B"], b.sections["Backlog"]
        assert "**Sub**" not in b.sections["Backlog"], b.sections["Backlog"]
        blocked = b.cards("Blocked")
        assert [c.title for c in blocked] == ["A"] and blocked[0].carried == 1, blocked
        assert "**Sub**" in b.sections["Blocked"], b.sections["Blocked"]

        # 2. reorder A within Backlog: to top, to bottom, before B
        fresh(b_line + a_block)
        move_card(lroot, "A", "backlog-top", frm="backlog")
        cards = Board(lroot).cards("Backlog")
        assert [c.title for c in cards] == ["A", "B"] and cards[0].carried == 1, cards
        assert cards[1].text == b_line.rstrip("\n") and cards[1].carried == 0, cards[1].text

        fresh(a_block + b_line)
        move_card(lroot, "A", "backlog", frm="backlog")
        cards = Board(lroot).cards("Backlog")
        assert [c.title for c in cards] == ["B", "A"] and cards[1].carried == 1, cards
        assert cards[0].text == b_line.rstrip("\n"), cards[0].text
        fresh(a_block + b_line)
        write(open(lpath, encoding="utf-8").read().replace("## Backlog\n", "## Backlog \n", 1), lpath)
        git(lroot, "commit", "-qam", "trailing space in the heading")
        try:
            move_card(lroot, "B", "backlog-top", frm="backlog")
            err = ""
        except Exception as e:
            err = repr(e)
        assert not err, "a '## Backlog ' heading with a trailing space: " + err

        fresh(b_line + a_block)
        move_card(lroot, "A", "backlog", frm="backlog", before="B")
        cards = Board(lroot).cards("Backlog")
        assert [c.title for c in cards] == ["A", "B"] and cards[0].carried == 1, cards
        assert cards[1].text == b_line.rstrip("\n"), cards[1].text

        # 3. B before A: B lands above A's first line, and A keeps Sub after its blank line
        fresh(a_block + b_line)
        move_card(lroot, "B", "backlog", frm="backlog", before="A")
        cards = Board(lroot).cards("Backlog")
        assert [c.title for c in cards] == ["B", "A"] and cards[1].carried == 1, cards
        assert cards[1].text.endswith("  - **Sub** (asked 2026-01-01) — user: \"s\". Size: small."), cards[1].text

        # 4. a blank line before a NON-indented card does not pull that card into A
        fresh("- **A** (asked 2026-01-01) — user: \"a\". Size: small. Phase: intake.\n  - note\n\n" + b_line)
        move_card(lroot, "A", "blocked", reason="x")
        b = Board(lroot)
        assert [c.title for c in b.cards("Backlog")] == ["B"] and b.cards("Backlog")[0].text == b_line.rstrip("\n")
        assert "**B**" not in b.sections["Blocked"], b.sections["Blocked"]
        assert b.cards("Blocked")[0].carried == 0 and "  - note" in b.sections["Blocked"]
    finally:
        shutil.rmtree(lroot)

    # safe writes: pause and resume commit the Board line alone; Claude's uncommitted card stays uncommitted
    mini = ("# Project\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n"
            "- **Held** (asked 2026-01-01) — user: \"x\". Size: small. Phase: intake.\n\n"
            "## Blocked\n\n- **Gamma** (asked 2026-01-01). Waits.\n\n## Shipped\n\nShipped: 1.9.0 (old thing).\n")
    draft = "- **Draft** (asked 2026-01-01) — user: \"d\". Size: small. Phase: intake.\n"

    def safe_repo():
        repo = os.path.realpath(tempfile.mkdtemp())
        for args in (["init", "-q", "-b", "main"], ["config", "user.email", "t@example.com"],
                     ["config", "user.name", "t"], ["config", "commit.gpgsign", "false"]):
            subprocess.run(["git", "-C", repo] + args, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        write(mini, os.path.join(repo, "backlog.md"))
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "start")
        repos.append(repo)
        return repo

    def run_in(repo, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = run(list(args), repo)
        return code, out.getvalue()

    def add_draft(repo):
        path = os.path.join(repo, "backlog.md")
        write(read(path).replace("## Backlog\n\n", "## Backlog\n\n" + draft + "\n", 1), path)

    def head_backlog(repo):
        return git(repo, "show", "HEAD:backlog.md").stdout

    repos = []
    try:
        # 1. pause now with Claude's uncommitted Draft: HEAD gets the Board line only, Draft stays uncommitted
        repo = safe_repo()
        add_draft(repo)
        code, out = run_in(repo, "pause", "now")
        assert code == 0 and Board(repo).state == "paused", out
        assert "Board: paused" in head_backlog(repo) and "Draft" not in head_backlog(repo), head_backlog(repo)
        working = read(os.path.join(repo, "backlog.md"))
        assert "Draft" in working and "Board: paused" in working, working
        assert git(repo, "status", "--porcelain").stdout.strip() == "M backlog.md"
        diff = git(repo, "diff").stdout
        assert "+- **Draft**" in diff and not any(l.startswith(("+Board:", "-Board:")) for l in diff.splitlines()), diff

        # 4. move_card with a dirty backlog.md keeps its 409
        try:
            move_card(repo, "Held", "blocked", reason="later")
        except BoardError as e:
            assert e.code == 409, e.code
        else:
            raise AssertionError("move_card must refuse a dirty backlog.md")

        # 2. resume from paused with Claude's uncommitted Draft: same rule
        repo = safe_repo()
        assert run_in(repo, "pause", "now")[0] == 0
        add_draft(repo)
        code, out = run_in(repo, "resume")
        assert code == 0 and Board(repo).state == "running", out
        assert "Board: running" in head_backlog(repo) and "Draft" not in head_backlog(repo), head_backlog(repo)
        working = read(os.path.join(repo, "backlog.md"))
        assert "Draft" in working and "Board: running" in working, working

        # 3. a git lock that goes away: the commit is retried and lands
        repo = safe_repo()
        lock = os.path.join(repo, ".git", "index.lock")
        write("", lock)
        unlock = threading.Timer(0.5, os.remove, (lock,))
        unlock.start()
        code, out = run_in(repo, "pause", "now")
        unlock.join()
        assert code == 0 and "WARNING" not in out and "Board: paused" in head_backlog(repo), out
        assert git(repo, "log", "-1", "--format=%s").stdout.strip() == "backlog.md: board paused"

        # 3b. a git lock that never goes away: the failure names the lock and the Board line stays in the working file
        repo = safe_repo()
        write("", os.path.join(repo, ".git", "index.lock"))
        code, out = run_in(repo, "pause", "now")
        assert "WARNING" in out and "index.lock" in out, out
        assert "Board: paused" in read(os.path.join(repo, "backlog.md")) and "Board: running" in head_backlog(repo)

        # web: POST /api/pause with an uncommitted Draft commits the Board line alone
        repo = safe_repo()
        add_draft(repo)
        srv, tok = make_server(repo, False)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            req = urllib.request.Request("http://127.0.0.1:%d/api/pause" % srv.server_address[1],
                                         data=json.dumps({"now": True}).encode(), headers={"X-Token": tok})
            with urllib.request.urlopen(req) as r:
                reply = json.loads(r.read())
        finally:
            srv.shutdown()
            srv.server_close()
        assert reply["ok"] is True and reply["state"] == "paused", reply
        assert "Board: paused" in head_backlog(repo) and "Draft" not in head_backlog(repo), head_backlog(repo)

        # race: a real commit lands between the HEAD read and update-ref: it must stay in HEAD's history
        repo = safe_repo()
        add_draft(repo)
        real_retry = globals()["git_retry"]
        raced = []

        def racing(root, *args, **kw):
            if args[:1] == ("update-ref",) and not raced:
                raced.append(True)
                write("claude\n", os.path.join(repo, "other.txt"))
                git(repo, "add", "other.txt")
                git(repo, "commit", "-qm", "CLAUDE COMMIT", "--", "other.txt")
            return real_retry(root, *args, **kw)

        globals()["git_retry"] = racing
        try:
            code, out = run_in(repo, "pause", "now")
        finally:
            globals()["git_retry"] = real_retry
        assert raced and "CLAUDE COMMIT" in git(repo, "log", "--format=%s").stdout, out

        # fresh board: HEAD's backlog.md has no Board line yet; pause adds it and really commits (tree changes)
        repo = safe_repo()
        write(mini.replace("Board: running\n\n", ""), os.path.join(repo, "backlog.md"))
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "no board line")
        add_draft(repo)
        tree_before = git(repo, "rev-parse", "HEAD^{tree}").stdout
        code, out = run_in(repo, "pause", "now")
        assert "Board: paused" in head_backlog(repo), head_backlog(repo)
        assert git(repo, "rev-parse", "HEAD^{tree}").stdout != tree_before, "an empty commit"

        # partial staging: a staged backlog.md (Draft in the index) keeps its index entry; a warning says so
        repo = safe_repo()
        add_draft(repo)
        git(repo, "add", "backlog.md")
        staged = git(repo, "ls-files", "-s", "backlog.md").stdout
        write(read(os.path.join(repo, "backlog.md")) + "tail\n", os.path.join(repo, "backlog.md"))
        code, out = run_in(repo, "pause", "now")
        assert git(repo, "ls-files", "-s", "backlog.md").stdout == staged, "the staged backlog.md was replaced"
        assert "WARNING" in out, out
        assert "Draft" in read(os.path.join(repo, "backlog.md")) and "Board: paused" in read(os.path.join(repo, "backlog.md"))

        # CRLF: the commit changes exactly one line of backlog.md
        repo = safe_repo()
        crlf_path = os.path.join(repo, "backlog.md")
        open(crlf_path, "w", newline="").write(mini.replace("\n", "\r\n"))
        git(repo, "add", "-A")
        git(repo, "commit", "-qm", "crlf")
        text = open(crlf_path, newline="").read()
        open(crlf_path, "w", newline="").write(text.replace("## Backlog\r\n\r\n", "## Backlog\r\n\r\n" + draft.replace("\n", "\r\n") + "\r\n", 1))
        code, out = run_in(repo, "pause", "now")
        assert git(repo, "diff", "--numstat", "HEAD~1", "HEAD", "--", "backlog.md").stdout.strip() == "1\t1\tbacklog.md", \
            git(repo, "show", "--stat", "HEAD").stdout

        # gpg: commit.gpgsign with a failing gpg.program: the dirty path makes no unsigned commit and warns
        repo = safe_repo()
        git(repo, "config", "commit.gpgsign", "true")
        git(repo, "config", "gpg.program", "/usr/bin/false")
        add_draft(repo)
        head_before = git(repo, "rev-parse", "HEAD").stdout
        code, out = run_in(repo, "pause", "now")
        assert git(repo, "rev-parse", "HEAD").stdout == head_before, "an unsigned commit was made"
        assert "WARNING" in out, out

        # rebase or merge in progress: no commit; the Board line stays in the working file with a warning
        for marker in ("rebase-merge", "MERGE_HEAD"):
            repo = safe_repo()
            add_draft(repo)
            if marker == "rebase-merge":
                os.mkdir(os.path.join(repo, ".git", "rebase-merge"))
            else:
                write("0" * 40 + "\n", os.path.join(repo, ".git", "MERGE_HEAD"))
            head_before = git(repo, "rev-parse", "HEAD").stdout
            code, out = run_in(repo, "pause", "now")
            assert git(repo, "rev-parse", "HEAD").stdout == head_before, "a commit during " + marker
            assert "Board: paused" in read(os.path.join(repo, "backlog.md")), out
            assert "WARNING" in out and ("rebase" in out or "merge" in out), out
    finally:
        for repo in repos:
            shutil.rmtree(repo)
    # cleanup <branch>: a merged feature branch leaves no worktree, local branch or origin branch behind
    cl_dirs = []

    def cl_git(d, *args, check=True):
        return subprocess.run(["git", "-C", d] + list(args), check=check, universal_newlines=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def cl_repo(remote, default="main"):
        d = os.path.realpath(tempfile.mkdtemp())
        cl_dirs.append(d)
        cl_git(d, "init", "-q", "-b", default)
        for k, v in (("user.email", "t@example.com"), ("user.name", "t"), ("commit.gpgsign", "false")):
            cl_git(d, "config", k, v)
        write("# Todo\n", os.path.join(d, "backlog.md"))
        cl_git(d, "add", "-A")
        cl_git(d, "commit", "-qm", "start")
        if remote:
            origin = os.path.realpath(tempfile.mkdtemp())
            cl_dirs.append(origin)
            cl_git(origin, "init", "-q", "--bare")
            cl_git(d, "remote", "add", "origin", origin)
            cl_git(d, "push", "-q", "origin", default)
        return d

    def cl_branch(d, branch, slug, push=False):
        wt = os.path.join(d, ".claude", "worktrees", slug)
        cl_git(d, "worktree", "add", "-q", "-b", branch, wt, "main")
        write("feature\n", os.path.join(wt, slug + ".txt"))
        cl_git(wt, "add", "-A")
        cl_git(wt, "commit", "-qm", "feat")
        if push:
            cl_git(wt, "push", "-q", "-u", "origin", branch)
        return wt

    def cl_merge(d, branch):
        cl_git(d, "merge", "-q", "--ff-only", branch)

    def cl_run(d, *args):
        return subprocess.run([sys.executable, here, "cleanup"] + list(args), cwd=d, universal_newlines=True,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def cl_worktree_count(d):
        return cl_git(d, "worktree", "list", "--porcelain").stdout.count("worktree ")

    def cl_local(d, branch):
        return cl_git(d, "branch", "--list", branch).stdout.strip()

    try:
        # 1. merged local branch: worktree, branch and record are removed
        d = cl_repo(False)
        wt = cl_branch(d, "feat/x", "x")
        cl_merge(d, "feat/x")
        r = cl_run(d, "feat/x")
        assert r.returncode == 0 and r.stdout.startswith("Clean:"), (r.returncode, r.stdout, r.stderr)
        assert not os.path.exists(wt), "worktree dir left after cleanup"
        assert cl_worktree_count(d) == 1, cl_git(d, "worktree", "list").stdout
        assert cl_local(d, "feat/x") == "", "local branch left after cleanup"

        # 2. merged and pushed: the origin branch is deleted too
        d = cl_repo(True)
        cl_branch(d, "feat/x", "x", push=True)
        cl_merge(d, "feat/x")
        r = cl_run(d, "feat/x")
        assert r.returncode == 0 and r.stdout.startswith("Clean:"), (r.returncode, r.stdout, r.stderr)
        assert cl_git(d, "ls-remote", "origin", "feat/x").stdout.strip() == "", "origin branch left after cleanup"

        # 3. unmerged branch: refused, worktree and branch kept
        d = cl_repo(False)
        wt = cl_branch(d, "feat/x", "x")
        r = cl_run(d, "feat/x")
        assert r.returncode == 1, (r.returncode, r.stdout, r.stderr)
        assert os.path.isdir(wt), "unmerged worktree removed"
        assert cl_local(d, "feat/x") != "", "unmerged branch deleted"

        # 4. --check names a leftover, and passes after a real cleanup
        d = cl_repo(False)
        wt = cl_branch(d, "feat/x", "x")
        cl_merge(d, "feat/x")
        r = cl_run(d, "feat/x", "--check")
        assert r.returncode == 1 and "feat/x" in r.stdout + r.stderr, (r.returncode, r.stdout, r.stderr)
        assert cl_run(d, "feat/x").returncode == 0
        r = cl_run(d, "feat/x", "--check")
        assert r.returncode == 0, (r.returncode, r.stdout, r.stderr)

        # 5. stale worktree record (directory deleted by hand): pruned, cleanup still succeeds
        d = cl_repo(False)
        wt = cl_branch(d, "feat/x", "x")
        cl_merge(d, "feat/x")
        shutil.rmtree(wt)
        r = cl_run(d, "feat/x")
        assert r.returncode == 0 and r.stdout.startswith("Clean:"), (r.returncode, r.stdout, r.stderr)
        assert cl_worktree_count(d) == 1, cl_git(d, "worktree", "list").stdout

        # A. origin branch has a commit main lacks, local is merged: refused, origin branch kept
        d = cl_repo(True)
        wt = cl_branch(d, "feat/x", "x", push=True)
        write("extra\n", os.path.join(wt, "extra.txt"))
        cl_git(wt, "add", "-A")
        cl_git(wt, "commit", "-qm", "extra")
        cl_git(wt, "push", "-q", "origin", "feat/x")
        cl_git(wt, "reset", "-q", "--hard", "HEAD~1")
        cl_merge(d, "feat/x")
        r = cl_run(d, "feat/x")
        assert r.returncode == 1 and "not in main" in r.stdout + r.stderr, (r.returncode, r.stdout, r.stderr)
        assert cl_git(d, "ls-remote", "origin", "feat/x").stdout.strip() != "", "origin branch deleted"

        # B. local branch already gone, origin branch left: refused, origin branch untouched
        d = cl_repo(True)
        wt = cl_branch(d, "feat/x", "x", push=True)
        cl_git(d, "worktree", "remove", wt)
        cl_git(d, "branch", "-D", "feat/x")
        r = cl_run(d, "feat/x")
        assert r.returncode == 1, (r.returncode, r.stdout, r.stderr)
        assert cl_git(d, "ls-remote", "origin", "feat/x").stdout.strip() != "", "origin branch deleted"

        # C. tag named like the branch points at main: unmerged branch, worktree and commit kept
        d = cl_repo(False)
        wt = cl_branch(d, "feat/x", "x")
        cl_git(d, "tag", "feat/x", "main")
        r = cl_run(d, "feat/x")
        assert r.returncode == 1, (r.returncode, r.stdout, r.stderr)
        assert cl_local(d, "feat/x") != "", "unmerged branch deleted"
        assert os.path.isdir(wt), "unmerged worktree removed"

        # D. main, and the branch checked out in the main checkout: refused, nothing deleted
        d = cl_repo(True)
        r = cl_run(d, "main")
        assert r.returncode == 1, (r.returncode, r.stdout, r.stderr)
        assert cl_local(d, "main") != "" and cl_git(d, "ls-remote", "origin", "main").stdout.strip() != "", \
            "main deleted"
        cl_git(d, "checkout", "-q", "-b", "feat/x")
        r = cl_run(d, "feat/x")
        assert r.returncode == 1, (r.returncode, r.stdout, r.stderr)
        assert cl_local(d, "feat/x") != "", "checked-out branch deleted"

        # E. default branch is master, no main: a merged feature branch is still cleaned
        d = cl_repo(False, "master")
        wt = os.path.join(d, ".claude", "worktrees", "x")
        cl_git(d, "worktree", "add", "-q", "-b", "feat/x", wt, "master")
        write("feature\n", os.path.join(wt, "x.txt"))
        cl_git(wt, "add", "-A")
        cl_git(wt, "commit", "-qm", "feat")
        cl_merge(d, "feat/x")
        r = cl_run(d, "feat/x")
        assert r.returncode == 0 and r.stdout.startswith("Clean:"), (r.returncode, r.stdout, r.stderr)
        assert cl_local(d, "feat/x") == "", "local branch left after cleanup"

        # F/G. pushed, then rebased and fast-forwarded into main (main pushed): local and origin removed,
        # and the success message says so
        d = cl_repo(True)
        wt = cl_branch(d, "feat/x", "x", push=True)
        write("m\n", os.path.join(d, "m.txt"))
        cl_git(d, "add", "m.txt")
        cl_git(d, "commit", "-qm", "m")
        cl_git(wt, "rebase", "-q", "main")
        cl_merge(d, "feat/x")
        cl_git(d, "push", "-q", "origin", "main")
        r = cl_run(d, "feat/x")
        assert r.returncode == 0 and r.stdout.startswith("Clean:"), (r.returncode, r.stdout, r.stderr)
        assert cl_git(d, "ls-remote", "origin", "refs/heads/feat/x").stdout.strip() == "", "origin branch left"
        assert "no worktree or branch left for feat/x" in r.stdout, r.stdout

        # retro: block before Release, replaced on rerun, candidates checked, facts from the scratchpad
        rr = git_repo({"backlog.md": "# P\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n",
                       "docs/superpowers/scratchpads/rt.md": "# Scratchpad: Rt\n\n## Done\n\n- built it\n- review fix: handle empty list\n\n## Open findings\n\nF9 still open\n\n## Evidence\n\n- Tests: ok\n\n## Release\n\nnone yet\n\n## Ledger\n\nL\n"})
        rrp = os.path.join(rr, "docs/superpowers/scratchpads/rt.md")
        code, out = cap(["retro", "rt", "--line", "Review found two bugs.", "--candidate", "Run ship steps with set -e so a failed merge stops."], rr)
        t = read(rrp)
        assert code == 0 and out.startswith("## Retro\n"), (code, out)
        assert t.index("## Evidence") < t.index("## Retro") < t.index("## Release") < t.index("## Ledger"), t
        assert "- Slowed us: Review found two bugs." in t and "Lesson candidate: Run ship steps with set -e so a failed merge stops." in t, t
        assert "Fix waves: 1" in t and "F9 still open" in t, "facts from the scratchpad: " + t
        code, out = cap(["retro", "rt", "--line", "Nothing slowed us."], rr)
        t = read(rrp)
        assert code == 0 and t.count("## Retro") == 1 and "Review found" not in t and "Lesson candidate" not in t, t
        before = read(rrp)
        three = ["retro", "rt", "--line", "x"] + sum((["--candidate", "Lesson number %d is long enough." % i] for i in range(3)), [])
        assert cap(three, rr)[0] == 1 and read(rrp) == before, "3 candidates refused, file unchanged"
        for bad in ("too short", "x" * 161, "has a `tick` inside it", "two\nlines of text here",
                    "zero\u200bwidth in text", "tag\U000e0049 char in text", "sep\u2028arated line text", "vt\x0bchar in the text", "private\ue000use text"):
            try:
                check_lesson_text(bad)
                raise AssertionError("accepted: %r" % bad)
            except BoardError:
                pass
            assert cap(["retro", "rt", "--line", "x", "--candidate", bad], rr)[0] == 1 and read(rrp) == before, repr(bad)
        assert check_lesson_text("  Ten chars ok.  ") == "Ten chars ok."
        assert cap(["retro", "rt"], rr)[0] == 1 and cap(["retro", "../x", "--line", "x"], rr)[0] == 1
        assert lesson_id("Use set -e.") == lesson_id("use  SET -e") and lesson_id("Use set -e.") != lesson_id("Use set -u.")
        assert re.fullmatch(r"L[0-9a-f]{6}", lesson_id("Use set -e."))
        assert cap(["retro", "nope", "--line", "x"], rr)[0] == 1, "no scratchpad"
        code, _ = cap(["archive", "rt"], rr)
        assert code == 0 and "## Retro\n\n- Slowed us: Nothing slowed us." in read(os.path.join(rr, "docs/superpowers/cards/rt.md"))
        # card_story: the Retro block, and "" for a story archived before retros
        old_back = "# P\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n- **Rt** \u2014 v0.1.0 (2026-01-01): did it. Story: `docs/superpowers/cards/rt.md`.\n- **Old** \u2014 v0.1.0 (2026-01-01): did it. Story: `docs/superpowers/cards/old.md`.\n"
        write(old_back, os.path.join(rr, "backlog.md"))
        write("# Scratchpad: Old\n\n## Done\n\n- x\n", os.path.join(rr, "docs/superpowers/cards/old.md"))
        assert "Nothing slowed us." in card_story(rr, "rt")["sections"]["retro"]
        assert card_story(rr, "old")["sections"]["retro"] == ""

        # lessons: candidates counted across archived stories, accept and reject commit, caps and refusals
        def story(slug, *cands):
            return {"docs/superpowers/cards/%s.md" % slug: "# Scratchpad: %s\n\n## Retro\n\n- Slowed us: x\n%s\n## Release\n\nv1\n" % (
                slug, "".join("Lesson candidate: %s\n" % c for c in cands))}
        LA, LB = "Run ship steps with set -e so a failed merge stops.", "Never pkill the user's web server, kill the pid."
        ls_base = {"backlog.md": "# P\n\nBoard: running\n\n## Doing\n\n## Backlog\n\n## Blocked\n\n## Shipped\n\n"}
        ls_files = dict(ls_base)
        for sl, cs in (("s1", (LB, LA)), ("s2", (LA,)), ("s3", ())):
            ls_files.update(story(sl, *cs))
        ls_files["docs/superpowers/cards/old.md"] = "# Scratchpad: old\n\n## Done\n\n- x\n"
        lr = git_repo(ls_files)
        lf, lrej = os.path.join(lr, ".claude/kanban-lessons.md"), os.path.join(lr, ".claude/kanban-lessons-rejected.txt")
        data = lessons_data(lr)
        assert [c["id"] for c in data["candidates"]] == [lesson_id(LA), lesson_id(LB)], data
        assert data["candidates"][0]["count"] == 2 and data["candidates"][0]["cards"] == ["s1", "s2"] or data["candidates"][0]["cards"] == ["s2", "s1"], data
        assert data["candidates"][1]["count"] == 1 and data["accepted"] == [] and data["rejected"] == 0 and data["cap"] == 28 and data["used"] == 0, data
        code, out = cap(["lessons", "--json"], lr)
        assert code == 0 and set(json.loads(out)) == {"accepted", "candidates", "rejected", "used", "cap"}, out
        code, out = cap(["lessons"], lr)
        assert code == 0 and lesson_id(LA) in out and "2 cards" in out and "s1" in out, out
        # accept
        aid = lesson_id(LA)
        code, out = cap(["lessons", "accept", aid], lr)
        assert code == 0, out
        assert read(lf).startswith("# Kanban lessons\n<!-- Accepted by the user.") and re.search(r"^- %s \[%s\] \(s[12], s[12]\)$" % (re.escape(LA), aid), read(lf), re.M), read(lf)
        assert git(lr, "log", "-1", "--format=%s").stdout.strip() == "lessons: accept " + aid and git(lr, "status", "--porcelain").stdout == "", git(lr, "status", "--porcelain").stdout
        data = lessons_data(lr)
        assert [c["id"] for c in data["candidates"]] == [lesson_id(LB)] and data["accepted"][0]["id"] == aid and data["accepted"][0]["text"] == LA and data["used"] == 1, data
        # twice and unknown id: exit 1, nothing changed
        head = git(lr, "rev-parse", "HEAD").stdout
        before = read(lf)
        for argv in (["lessons", "accept", aid], ["lessons", "accept", "Lffffff"], ["lessons", "accept", "../x"], ["lessons", "reject", aid], ["lessons", "bogus"]):
            assert cap(argv, lr)[0] == 1, argv
        assert read(lf) == before and git(lr, "rev-parse", "HEAD").stdout == head and not os.path.exists(lrej)
        # reject
        bid = lesson_id(LB)
        assert cap(["lessons", "reject", bid], lr)[0] == 0
        assert read(lrej) == "%s %s\n" % (bid, LB) and git(lr, "log", "-1", "--format=%s").stdout.strip() == "lessons: reject " + bid and git(lr, "status", "--porcelain").stdout == ""
        data = lessons_data(lr)
        assert data["candidates"] == [] and data["rejected"] == 1, data
        assert cap(["lessons", "reject", bid], lr)[0] == 1 and cap(["lessons", "accept", bid], lr)[0] == 1, "decided once"
        assert "No candidates" in cap(["lessons"], lr)[1]
        # edited text: id of the candidate kept; too long refused
        er = git_repo(dict(ls_files))
        edited = "Use set -e in every multi-step ship command."
        assert cap(["lessons", "accept", aid, "--text", "x" * 161], er)[0] == 1 and not os.path.exists(os.path.join(er, ".claude/kanban-lessons.md"))
        assert cap(["lessons", "accept", aid, "--text", edited], er)[0] == 0
        assert "- %s [%s] (" % (edited, aid) in read(os.path.join(er, ".claude/kanban-lessons.md"))
        # at the cap: 28 lessons present, refused, file unchanged
        full = "# Kanban lessons\n<!-- Accepted by the user. board.py lessons writes this file; the agent never does. Max 30 lines. -->\n" + "".join(
            "- Lesson number %02d is here. [L0000%02x] (s1)\n" % (i, i) for i in range(28))
        cr = git_repo(dict(ls_files, **{".claude/kanban-lessons.md": full}))
        code, out = cap(["lessons", "accept", aid], cr)
        assert code == 1 and "full (28 of 28)" in out and read(os.path.join(cr, ".claude/kanban-lessons.md")) == full, out
        assert lessons_data(cr)["used"] == 28 and lessons_data(cr)["cap"] == 28
        # hidden characters in archived candidates are dropped; non-slug story names skipped; a header line is not a lesson
        hr = git_repo(dict(ls_base, **story("hid", "Zero\u200bwidth is hidden in here.", "A visible lesson stays here."),
                           **{"docs/superpowers/cards/bad name.md": story("x", "Skipped by file name okay.")["docs/superpowers/cards/x.md"]}))
        assert [c["text"] for c in lessons_data(hr)["candidates"]] == ["A visible lesson stays here."], lessons_data(hr)["candidates"]
        # an ignored lessons file is refused with the rule named
        ir = git_repo(dict(ls_base, **story("s1", LA), **{".gitignore": ".claude/\n"}))
        code, out = cap(["lessons", "accept", lesson_id(LA)], ir)
        assert code == 1 and ".gitignore" in out and ".claude/" in out and not os.path.exists(os.path.join(ir, ".claude/kanban-lessons.md")), out
        # a dirty lessons file is refused (409) and its edit kept; so is a rebase in progress
        dr = git_repo(dict(ls_files, **{".claude/kanban-lessons.md": "# Kanban lessons\n<!-- c -->\n"}))
        write("# Kanban lessons\n<!-- c -->\n- hand edit that is long. [L111111] (s1)\n", os.path.join(dr, ".claude/kanban-lessons.md"))
        try:
            lessons_accept(dr, aid)
            raise AssertionError("dirty accepted")
        except BoardError as e:
            assert e.code == 409, e.code
        assert "hand edit" in read(os.path.join(dr, ".claude/kanban-lessons.md")) and "lessons" not in git(dr, "log", "-1", "--format=%s").stdout
        git(dr, "checkout", "-q", "--", ".claude/kanban-lessons.md")
        os.makedirs(os.path.join(dr, ".git", "rebase-merge"))
        try:
            lessons_reject(dr, aid)
            raise AssertionError("mid-rebase rejected")
        except BoardError as e:
            assert e.code == 409 and not os.path.exists(os.path.join(dr, ".claude/kanban-lessons-rejected.txt")), e.code

        # briefs, Never rule, changelog (the plugin's own files)
        kdir = os.path.dirname(here)
        skill_md = read(os.path.join(kdir, "SKILL.md"))
        flow_files = sorted(glob.glob(os.path.join(kdir, "flows", "*.md")))
        assert len(flow_files) == 4 and "kanban-lessons.md" in skill_md, flow_files
        for ff in flow_files:
            ft = read(ff)
            assert "kanban-lessons.md" in ft and ft.index("board.py retro") < ft.index("board.py archive"), ff
        assert "Live checklist" in skill_md and "- [x] <item>" in skill_md and "right after every subagent report" in skill_md and "plan's tasks" in skill_md, "SKILL.md teaches the live Done checklist"
        for ff in flow_files:
            assert "Live checklist" in read(ff), ff
        board_js = read(os.path.join(kdir, "web", "board.js"))
        assert '" of " + d.done_total + " done"' in board_js and "d.done_checked" in board_js and "doneSection(facts, s.done)" in board_js and "cb.disabled = true" in board_js
        assert "innerHTML" not in board_js and "inflightCol(h.col)" in board_js and "str === lastCard || paneBusy()" in board_js and "if (paneBusy()) return;" in board_js and "paneBody.contains(a)" in board_js and "sel.isCollapsed" in board_js, "the open card window refreshes on the poll"
        css_ = read(os.path.join(kdir, "web", "app.css"))
        for tok_ in ['"tablist"', '"tab"', '"tabpanel"', '"aria-selected"', '"aria-controls"', "b.tabIndex = on ? 0 : -1", '"ArrowRight"', '"ArrowLeft"', '"Home"', '"End"', "curTab = \"\"", '["overview", "Overview", story]', '["tasks", "Tasks", facts]', '["decisions", "Decisions", dec]', '["evidence", "Evidence and Release", evi]', '["timeline", "Timeline", tim]', "tabsEl.hidden = live.length < 2", "followUp(d)", "oldFu || followUp(d)", "p.tabIndex = 0", "scrollIntoView", "!a.closest(\".followup\")"]:
            assert tok_ in board_js, "card window tabs: " + tok_
        assert ".dm__tabs { display: flex" in css_ and "overflow-x: auto" in css_ and ".dm__tab:focus-visible" in css_ and "[hidden] { display: none; }" in css_, "tabs scroll sideways and show focus"
        assert board_js.count("curTab = \"\"") == 2 and "innerHTML" not in board_js and "style=" not in board_js, "tab choice resets only when another card opens"
        for nm_, tx_ in [("SKILL.md", skill_md)] + [(os.path.basename(f_), read(f_)) for f_ in flow_files]:
            assert "board.py move" in tx_ and "one card in Doing, ever" not in tx_ and "still in Doing" not in tx_ and "still in QA" in tx_, nm_
        for nm_, tx_ in [("SKILL.md", skill_md)] + [(os.path.basename(f_), read(f_)) for f_ in flow_files]:
            low_ = tx_.lower()
            assert "in one message" not in tx_ and "batches of 2-3" not in tx_ and "never runs the test command" not in tx_ and "tests` role only" not in tx_, (nm_, "lean flow: no parallel dispatch, batches or tests-role rule")
            assert "Each task gets **one** review" not in tx_ and "one scoped check" not in tx_ and "in one fix wave" not in tx_ and "review per task" not in tx_, (nm_, "old 5-agent wording")
            assert "rebase" in low_ and "board.py move <slug> qa" in tx_ and "strictly from `board.py config`" in tx_, (nm_, "rebase, QA move, models from config")
            assert "Optional: with `steps: true` in kanban.json, log each framework step with `board.py step` (see `board.py brief`)." in tx_ and "Invoke first:" not in tx_, (nm_, "steps are one optional line")
        step7 = skill_md[skill_md.index("7. **Review**"):skill_md.index("8. **Ship**")]
        assert step7.count("board.py move <slug> qa") == 1, "step 7 names move qa once"
        assert "fewest agents the risk allows" in skill_md and "`## Plan`" in skill_md and "only when a risk trigger applies" in skill_md and "or the lead itself" in skill_md and "adds no review agent" in skill_md and all("risk trigger" in read(f_) and "SKILL.md step 6" in read(f_) for f_ in flow_files) and all("2 or 3 agents" not in t_ and "1 review on the `review` model" not in t_ for t_ in [skill_md] + [read(f_) for f_ in flow_files]) and "not used by the lean flow" in skill_md and "targeted tests" in step7 and "scripts/release.sh" in step7, "the lead plans each card; QA uses targeted tests, the full suite runs at release"
        step8 = skill_md[skill_md.index("8. **Ship**"):skill_md.index("## 9. Loop")]
        assert "board.py retro" in step8 and step8.index("board.py retro") < step8.index("board.py archive"), "step 8 runs retro before archive"
        never = skill_md[skill_md.index("## Never"):]
        assert "lessons accept" in never and "kanban-lessons.md" in never, "the Never rule names the lessons files and subcommands"
        assert "[0.20.0] - 2026-11-28" in read(os.path.join(os.path.dirname(os.path.dirname(kdir)), "CHANGELOG.md"))

        # lean flow: docs keep the step log optional; the version matches the changelog
        root_dir = os.path.dirname(os.path.dirname(kdir))
        assert "board.py brief" in skill_md and "## Steps" in skill_md and "Invoke first:" not in skill_md
        top_m = re.search(r"^## \[(\d+\.\d+\.\d+)\] - \d{4}-\d{2}-\d{2}$", read(os.path.join(root_dir, "CHANGELOG.md")), re.M)
        plugin_v = json.loads(read(os.path.join(root_dir, ".claude-plugin", "plugin.json")))["version"]
        assert top_m and tuple(map(int, top_m.group(1).split("."))) >= tuple(map(int, plugin_v.split("."))), (top_m and top_m.group(1), plugin_v)
        # a Doing card without a Scratchpad link is not reminded on every brief
        assert _reminded(os.path.dirname(here), type("C", (), {"scratchpad": ""})()) is None

        # H. uncommitted changes in the worktree: refused, nothing removed
        d = cl_repo(False)
        wt = cl_branch(d, "feat/x", "x")
        cl_merge(d, "feat/x")
        write("dirty\n", os.path.join(wt, "u.txt"))
        r = cl_run(d, "feat/x")
        assert r.returncode == 1, (r.returncode, r.stdout, r.stderr)
        assert os.path.isdir(wt) and cl_local(d, "feat/x") != "", "dirty worktree or branch removed"
    finally:
        for d in cl_dirs:
            shutil.rmtree(d, ignore_errors=True)
    selftest_parallel_setting()
    selftest_board_lock()
    selftest_parallel_lock_order()
    selftest_parallel_claims()
    selftest_parallel_hook()
    selftest_parallel_pick()
    selftest_parallel_status()
    selftest_parallel_web()
    selftest_parallel_ship()
    selftest_parallel_real_state()
    selftest_parallel_pause()
    selftest_inflight()
    selftest_move()
    selftest_paths()
    selftest_tokens()
    print("board.py: selftest passed")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
