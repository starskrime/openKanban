"""kanban.model: part of the split of board.py."""

import contextlib
import functools
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time

from .base import BoardError, INFLIGHT, MAX_PARALLEL, OPTIONAL_SECTIONS, SHIPPED_FILE, card_block, card_slug, committable, common_file, git, git_retry, read_text, top_part, warn
from .config import load_config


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


def save_board(root, text, message, only_board_line=False, also=()):
    """Writes backlog.md atomically, then commits it, with the files of `also` that exist in the same commit. With only_board_line, a backlog.md that differs from HEAD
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
            also = committable(root, also)
            if also:
                git_retry(root, "add", "--", *also)
            done = git_retry(root, "commit", "-q", "-m", message, "--", "backlog.md", *also)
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
    if os.path.isfile(os.path.join(start, ".git", "HEAD")):
        return os.path.realpath(start)  # the usual case, without a git process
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

    def with_phase(self, phase):
        """The card's first line with `Phase:` set (added after Size when missing), never touching the user's quoted words."""
        first, fields = self.text.split("\n")[0], self.fields
        old = r"\bPhase: ?(?:`[^`]*`|[^\s,;(.]+)" if self.field("Phase") else r"^Size: ?[^\s.]*\.?"
        new = "Phase: " + phase
        return first[:len(first) - len(fields)] + re.sub(old, lambda m: new if m.group(0).startswith("Phase") else "%s. %s." % (m.group(0).rstrip("."), new), fields, count=1)

    @property
    def hold(self):
        """HOLD after the card's Size, or on a line of its own under it, as an agent may write it like Accept."""
        return bool(re.search(r"\bHOLD:", self.fields) or re.search(r"^\s+HOLD:", self.text, re.M))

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


def older_shipped(root):
    """The entry lines of docs/superpowers/shipped.md, newest first, with a blank line before them; "" when there is none."""
    lines = [l for l in read_text(os.path.join(root, SHIPPED_FILE)).split("\n") if l.startswith("- **")]
    return "\n" + "\n".join(lines) + "\n" if lines else ""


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
        if "Shipped" in self.sections:  # one history for every reader, wherever an entry's line is kept
            self.sections["Shipped"] += older_shipped(self.root)
        intro = top_part(self.text)
        found = re.search(r"^Board: (.*)$", intro, re.M)
        self.line = found.group(1).strip() if found else ""

    def _intro(self, key):
        found = re.search(r"^%s: (.*)$" % key, top_part(self.text), re.M)
        return found.group(1).strip() if found else ""

    @property
    def goal(self):
        """The user's `Goal:` line (the Product Goal); board.py reads it and never writes it."""
        return self._intro("Goal")

    @property
    def run_goal(self):
        """The `Run goal:` line `resume --cards N --goal` writes for the run."""
        return self._intro("Run goal")

    def set_run_goal(self, goal):
        """Writes (or, with no goal, removes) the `Run goal:` line under the Board line; one commit when it changes."""
        with board_lock(self.root):
            self.__init__(self.root)
            intro, rest = top_part(self.text), self.text[len(top_part(self.text)):]
            new = re.sub(r"^Run goal: .*\n", "", intro, flags=re.M)
            if goal:
                new = re.sub(r"^(Board: .*\n)", lambda m: m.group(1) + "Run goal: %s\n" % goal, new, count=1, flags=re.M)
            if new != intro:
                save_board(self.root, new + rest, "backlog.md: run goal")
            self.__init__(self.root)

    @property
    def state(self):
        word = self.line.split(" ")[0].lower()
        if word not in ("running", "pausing", "paused"):
            raise BoardError('backlog.md has no readable "Board:" line (found "%s")' % self.line)
        return word

    @property
    def cards_left(self):
        """How many more cards may start (`running (date) \u2014 cards left: N`), or None for no limit."""
        found = re.search(r"\u2014 cards left: (\d+)$", self.line)
        return int(found.group(1)) if found else None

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
        if self.state == "running" and self.cards_left == 0 and not self.doing_all:
            return "The run's cards are done (cards left: 0)."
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


def run_version(root):
    """The newest version `ship` merged cards for without releasing them (its `unreleased vX.Y.Z (<slug>)` commits, written only with `release_per: "run"`), released since or not."""
    found = re.match(r"unreleased v(\d+\.\d+\.\d+) \(", git(root, "log", "-1", "-E", "--format=%s", r"--grep=^unreleased v[0-9.]+ \(").stdout)
    return found.group(1) if found else ""


def open_version(root):
    """run_version while it has no tag, else "". Whatever `release_per` says now, so merged work is not forgotten when the setting changes."""
    v = run_version(root)
    return v if v and git(root, "rev-parse", "-q", "--verify", "refs/tags/v" + v).returncode else ""


def card_slugs(board):
    """[(card, column, slug)] for every in-flight card, slugs from card_slug with one shared taken set (as step briefs and move do)."""
    taken = set()
    return [(c, col, card_slug(c, taken)) for c, col in board.inflight_all()]
