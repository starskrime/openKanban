What this repo does: It is a Claude Code plugin called `kanban`. It keeps a Kanban board (columns of cards: Doing, Backlog, Blocked, Shipped) in a file named `backlog.md`, and one Python script, `board.py`, reads and edits that file, serves a small web page for it, and runs as "hooks" (small programs Claude Code starts before each tool call or prompt) that stop work while the board is paused. Load assumed: one developer, one or two Claude sessions plus the web page at once on one repo, with hooks firing on every tool call.

**Must fix:**

1. **"Is this a board?" is decided three different ways** (`skills/kanban/board.py:L149-165`, `L508-514`, `L585-592`, `L701-712`)
   - **What this is:** The plugin hooks run in every project, so each one first asks "does this project use the board?". `uses_board()` and `init()` say yes when any line in the whole file starts with `Board: `. `Board()` only reads a `Board:` line from the top part, before the first `## ` heading. The `title` hook does not ask at all.
   - **Problem:** A project with its own plain `backlog.md` (not a kanban board) that has `## Ideas` then a line `Board: approve budget` counts as a board for the hook, but `Board()` finds no Board line, so the hook crashes and exits with code 2 (which means "block"). Result: every Agent/Task/SendMessage call in that project is blocked with "kanban board unreadable". Tested. Second case: a plain `backlog.md` with `## Doing` and `- **Fix login**` but no `Board:` line. On every prompt the `title` hook renames the user's session to "Kanban · Fix login · ?". Tested.
   - **Fix:** Use one rule. Make `uses_board()` look only at the top part, the same way `Board()` does (`text.split("\n## ")[0]`). Have `init()` call `uses_board()`. Return early in the `title` branch of `main()` when `uses_board(root)` is false. Add one selftest line for each case.
   - **If we skip it:** Users who install the plugin for all their projects get blocked subagents or renamed sessions in projects that never used the board.

2. **After a compaction, every project without a board gets an error message in Claude's context** (`skills/kanban/board.py:L659-660`, `L720-724`; `hooks/hooks.json`)
   - **What this is:** The SessionStart "compact" hook runs `board.py recall || true`. For a SessionStart hook, anything the program prints on stdout (normal output) is added to what Claude reads.
   - **Problem:** In a repo with no `backlog.md`, `recall` goes through `run()`, which raises "cannot read backlog.md" and prints `board.py: cannot read backlog.md: [Errno 2] No such file ... /path/backlog.md` on stdout. Tested. So after every compaction, in every project, Claude reads a strange error about a file the user never had.
   - **Fix:** Handle `recall` in `main()` like `title`: `if not uses_board(root): return 0`, and wrap the rest in try/except with no output. Add a selftest that runs `recall` in a repo without a board and expects empty output.
   - **If we skip it:** Noise in Claude's context in every project, and Claude may try to "fix" a missing backlog.md.

3. **Two sessions both work the same Doing card** (`skills/kanban/board.py:L372-390`; `skills/kanban/SKILL.md` step 2)
   - **What this is:** `pick` says which card to work. If a card is already in Doing it answers `Doing: "X"` with exit 0, which SKILL.md reads as "resume it". Nothing records which session owns that card.
   - **Problem:** Session A is building card X. The user opens a second session and runs `/kanban start`. `pick` answers `Doing: "X"`, so session B also resumes X at its Phase. Now both sessions edit the same branch and worktree and both commit. Their work collides. If Doing was empty, both get `Next: "Beta"` and both move Beta into Doing.
   - **Fix:** Give the Doing card one owner. Hook input includes `session_id`. In `hook()`, on a board subagent call, write `.claude/kanban-lead` (card title + session_id) if the file is missing or names another card. Deny board subagents from any other session_id while that card is in Doing, with the usual `other:` way out. About 10 lines, plus one selftest with two session ids.
   - **If we skip it:** At the expected load (two sessions), double work and conflicting commits on one card.

4. **The web page tells Claude "resume" happened when it was refused** (`skills/kanban/board.py:L912-917`)
   - **What this is:** Clicks on the web page are logged as "events". The next prompt or `gate` tells Claude "Changed on the web board: ...".
   - **Problem:** The board is paused and the scratchpad has gaps. The user clicks Resume. `resume()` refuses and the board stays paused, but `add_event(root, "resume")` runs anyway. Claude is then told "Changed on the web board: resume" and may think the board runs again. Clicking Pause on a board that is already paused logs "pause" the same way.
   - **Fix:** Log the event only when the Board line changed: compare `board.line` before the call with `Board(root).line` after it.
   - **If we skip it:** Claude gets wrong news about the board state.

5. **Shipped versions are missed in the terminal and listed oldest-first on the web** (`skills/kanban/board.py:L313-316`, `L450-456`)
   - **What this is:** `status` (terminal) and `pane_data` (web) each find versions like `1.2.0 (name)` in the Shipped section, with two different regexes (text patterns) and two different orders.
   - **Problem:** This repo's own board says `v0.2.0 (2026-11-28): ... v0.1.0 (2026-11-28)`, newest first. `status` uses `\b` (a word boundary) before the number, which does not match after the `v`, so its SHIPPED column is empty. The web list reverses the text order, so it shows `0.1.0` first, the oldest. The web also shows "Shipped (0)" because it counts `- **` cards and Shipped is prose (plain text, not cards). All tested on this repo.
   - **Fix:** Write one helper, `shipped(board)`, that finds `v?(\d+\.\d+\.\d+) \(([^()]*)\)`, sorts by version number, newest first, and is used by both. Drop the `shipped` count, or set it to the number of versions found. Add a selftest case with `v` and newest-first text.
   - **If we skip it:** Both views show the wrong release history.

6. **Moving a card can leave part of it behind, hidden** (`skills/kanban/board.py:L772-778` vs `L183-194`)
   - **What this is:** `Board.cards()` keeps indented lines as part of a card even after a blank line. `move_card()` (the web "Move to" menu) stops copying at the first line that is not indented, and a blank line is not indented.
   - **Problem:** A card written as a loose list (a Markdown list with blank lines between items): `- **A** x` / `  - note` / (blank) / `  - **Sub** y`. Moving A to Blocked moves only the first two lines. `  - **Sub** y` stays in Backlog with no parent card, so neither the board nor `status` shows it any more. Tested: before the move A has 1 carried card, after it 0, and Sub is in no column.
   - **Fix:** In `move_card`, extend the block over blank lines when the next non-blank line is indented, the same way `cards()` reads it. Add one selftest move with a blank line inside the card.
   - **If we skip it:** Carried sub-cards quietly vanish from the board after a web move.

**Should fix:**

7. **Web Pause commits Claude's half-done edits to backlog.md** (`skills/kanban/board.py:L215-233`, `L781-799`)
   - **What this is:** `move_card` refuses (409) when `backlog.md` has uncommitted changes. Pause and Resume from the web go through `Board.set()`, which has no such check. It commits the whole file. The atomic write (write a temp file, then rename it over the old one) and the commit are also copied in both functions.
   - **Problem:** Claude has just added a card to backlog.md during intake and not committed it yet. The user clicks Pause. The new card is committed as "backlog.md: board pausing". Claude's own commit then fails with "nothing to commit". The same rule is applied in one web route and not in the other.
   - **Fix:** Move the write and commit into one helper, `save_board(root, text, message)`, used by `Board.set` and `move_card`. Run the "uncommitted changes" check in the web pause and resume routes too.
   - **If we skip it:** Wrong commit messages and confusing commit failures in the session.

8. **Git commits race, and a failed web commit blocks every later move** (`skills/kanban/board.py:L796-798`, `L227-230`)
   - **What this is:** Git allows one commit at a time. It holds a lock file, `.git/index.lock`, while a commit runs.
   - **Problem:** The session runs `git commit` at the same moment the user moves a card on the web. The web commit fails on the lock. The file is already moved but not committed. Every later web move then answers 409 "Claude is editing it", which is not true, until someone commits backlog.md by hand.
   - **Fix:** In the helper from finding 7, retry the commit a few times (for example 5 tries, 0.2 s apart) when the error mentions `index.lock`.
   - **If we skip it:** The web board gets stuck with a wrong message after one unlucky click.

9. **The events file loses events and only grows** (`skills/kanban/board.py:L732-750`)
   - **What this is:** `unread_events()` reads `.claude/kanban-events.jsonl` and then writes the whole file back with every row marked read. Read rows are never removed.
   - **Problem:** The web adds an event (append) between that read and that write-back. The write-back does not include it, so Claude is never told about that move. The file also gets a new row for every web click, forever, and every prompt and every `gate` reads all of it.
   - **Fix:** Claim the file first: `os.replace(path, path + ".reading")`, then read it, then delete it. New appends go to a fresh file. Read rows are not kept. This is shorter than the current code and has no race (two programs touching the same data at once).
   - **If we skip it:** Rare lost "changed on the web" notices, and a file that grows with no end.

10. **A `release_commands` string instead of a list blocks almost every command while paused** (`skills/kanban/board.py:L497-505`)
    - **What this is:** `release_commands` in `.claude/kanban.json` is a list of regexes for extra "ship" commands. The hook blocks them while the board is paused.
    - **Problem:** The user writes `"release_commands": "npm publish"`. The loop walks the string one letter at a time, so `n`, `p`, `m` and so on each become a pattern. While paused, `ls src` is blocked. Tested. So is nearly every Bash command, including `board.py resume`.
    - **Fix:** `if not isinstance(cmds, list): cmds = []` before the loop. Add one selftest line.
    - **If we skip it:** One typo in the config locks the session out of Bash while paused.

**Nice to have:**

11. **The release regex blocks a harmless command and misses one push** (`skills/kanban/board.py:L55`)
    - **What this is:** `RELEASE` is the pattern for "this command ships code".
    - **Problem:** While paused, `git merge-base main HEAD` (read-only) is blocked, because `\b` matches between `merge` and `-base`. Tested. `git -C "my dir" push` is not blocked, because `\S+` stops at the space inside the quotes.
    - **Fix:** Use `(push|merge)(?![\w-])`. Accept a quoted value after `-C`/`-c`: `(?:"[^"]*"|'[^']*'|\S+)`.
    - **If we skip it:** Small false blocks during "Pause now" repair, and a rare way to push while paused.

12. **Starting the web board twice leaves one server running** (`skills/kanban/board.py:L939-985`)
    - **What this is:** `serve` writes its process id to `.claude/kanban-web.pid`. `serve stop` stops the process named there.
    - **Problem:** `/kanban web` runs in two sessions. The second server overwrites the pid file. `serve stop` stops only the second one, and the first keeps running until its session ends.
    - **Fix:** At start, if the pid file names a live `board.py` process, stop it first, using the same check `serve stop` uses.
    - **If we skip it:** A stray local server. It is token-protected, so this is only clutter.

13. **`tokens` reads every transcript in full** (`skills/kanban/board.py:L1034-1045`)
    - **What this is:** `last_kanban_session` looks for the newest session that ran `/kanban`.
    - **Problem:** It reads every `*.jsonl` transcript of the project into memory before it picks the newest. With hundreds of sessions of tens of MB each, `board.py tokens` takes minutes.
    - **Fix:** Sort the files by modification time, newest first, and return the first one that contains the marker.
    - **If we skip it:** The command is slow for heavy users. It is never on the hook path.

14. **Dead code** (`skills/kanban/board.py:L628`, `L655-656`, `L1049-1050`)
    - **What this is:** Code that never runs.
    - **Problem:** `main()` answers `version` before `run()` is ever called, so the `version` branch in `run()` and `"version"` in its "no board needed" tuple never run (grep: no caller passes it to `run`). `selftest()` imports `contextlib` and `io` again, though the top of the file already imports them.
    - **Fix:** Delete these 4 lines.
    - **If we skip it:** Nothing breaks. It is just extra to read.

Left out: 5 smaller ones (non-atomic writes of `.claude/kanban.json` and `.claude/settings.json`, which hooks read on every Bash call; `set-model` accepts any model name; a card renamed while the board is pausing leaves it stuck in "pausing"; `move_card` answers a vague 400 when a heading has a trailing space; the docstring does not list the `json` command).

Verdict: Solid, careful code. The web server is well guarded (token compared in constant time, Host header checked against DNS rebinding, a POST size cap, `textContent` everywhere so no XSS, no shell, git arguments passed as a list behind `--`). The real gaps are plugin hooks misfiring in projects that do not use the board, and nothing stopping two sessions from working one card.
Lean: -4 lines, -0 dependencies possible (plus about -10 lines when findings 7 and 9 merge duplicated code).
Not checked: `web/setup.html` beyond a scan for XSS sinks and the token; the flows/*.md and setup.md/update.md prose; `scripts/release.sh` was read but not run; Windows behavior; how Claude Code's hook matcher handles `Task` against `TaskCreate` (it may also gate those tools); the concurrency races were found by reading the code, not reproduced.
