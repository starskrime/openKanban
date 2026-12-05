# openKanban

openKanban was called claude-kanban; the old GitHub URL redirects.

A Claude Code plugin that turns a `backlog.md` file into a Kanban board (Backlog, Doing, Ready for review, QA, Blocked, Shipped) and works it through to ship, one card at a time by default or up to four at once (setting `parallel`). It follows the framework you pick per project: Superpowers, GitHub Spec Kit, BMAD Method, or none.

## Install

```
/plugin marketplace add starskrime/openKanban
/plugin install kanban@kanban-plugins
```

Then, in your project:

```
/kanban setup
```

Setup is interactive and safe to re-run. It creates `backlog.md`, asks which framework to use, installs the latest version of it, optionally installs graphify (token economy), asks for your test command and ship steps, writes `.claude/kanban.json`, and updates `.gitignore`.

## Commands

| Command | Does |
|---|---|
| `/kanban setup` | Per-project setup (above). |
| `/kanban backlog add <task>` | Adds a card to Backlog; starts nothing. |
| `board.py add <words> [--title T]` | Same card from the terminal (the web board's Add button uses it). |
| `board.py add <words> --follow-up <slug> [--kind bug\|feature]` | A follow-up ask on a shipped card (the Follow up section of its window uses it): a Backlog card `Follow-up: <title>` with `Follow-up of:` (its story) and `Kind:` fields. |
| `/kanban start` | Works the board through to ship: up to `parallel` cards at once (default 1). |
| `/kanban pause` / `pause now` | Pause after the current card / at once (work saved to a scratchpad). |
| `/kanban resume` / `continue` | Carry on. |
| `/kanban status` | Print the board. |

A `start` run is fully autonomous: it never asks questions; assumptions are recorded as "my call" and anything only you can do goes to Blocked. The pause switch is one line: `/kanban pause` (after the current card) or `/kanban pause now`; `/kanban resume` undoes it. When Claude has uncommitted edits to `backlog.md`, pause and resume commit only the Board line and skip git hooks. New boards start RUNNING. While the board is paused, a hook blocks subagents and ship commands (`git push`, `git merge`, `gh pr merge`, plus your `release_commands`).

## Config: `.claude/kanban.json`

**Parallel cards.** `"parallel": N` (1 to 4, default 1; also on the setup page) is the WIP limit: `pick` fills up to N cards across Doing, Ready for review and QA, each in its own branch and worktree, with its own scratchpad, steps and lead file. The lead keeps one loop over them, tags every dispatch `card:<slug>:`, and ships one card at a time (`board.py ship <slug>` takes a lock, rebases, retests, versions, updates CHANGELOG, runs release.sh or, without one, tags and pushes, and archives). `pause` and `pause now` act on all cards; one card's failure or Blocked leaves the others running.

Committed with the project. No file means framework `none` and these defaults.

```json
{ "version": 1,
  "framework": "superpowers",
  "graphify": false,
  "prompt_optimizer": false,
  "models": { "orchestrator": { "model": "opus" } },
  "tests": "",
  "release": [],
  "release_commands": [] }
```

`framework` is `superpowers`, `speckit`, `bmad` or `none`. `tests` is your test command (empty: the board asks CLAUDE.md). `release` lists ship steps in words (empty: merge and push). `release_commands` are regexes the pause gate also blocks. `python3 skills/kanban/board.py config` prints the merged result. `"steps": false` turns the framework-step checks off.

**Roles and the model.** Your session is the Lead: it keeps the board and dispatches one `kanban:card` agent per card (`agents/card.md`). That agent works the whole card (size, spec and plan, build, review, final review, QA, ship, retro) through role skills: `kanban:card-lead`, `kanban:implementer`, `kanban:reviewer`, `kanban:final-reviewer` and `kanban:researcher`. It has no Agent, Task or Workflow tool, so it starts no subagents, and it compacts by size (`autoCompactWindow` 100000) with the scratchpad carrying the card across compactions. The prompt optimizer (`kanban:optimizer`) and the drift check run in your session at intake. `models.orchestrator.model` (`opus`, `sonnet`, `haiku`, `inherit`) is the model for your session and every card agent: setup writes it to `.claude/settings.json` (merged, other keys kept) and it applies from the next session, or `/model` now. Older files with per-role keys (`implement`, `review`, ...) still load; those keys are ignored.

**Prompt optimizer.** With `"prompt_optimizer": true`, `/kanban backlog add` still stores your words verbatim, then the `kanban:optimizer` skill rewrites them as a clear task prompt (goal, scope, constraints, acceptance check) in your own style. The card gets `Prompt: <one line>`, the scratchpad a `## Prompt` section; later steps work from it and are checked against your verbatim words.

## In the browser

`/kanban setup` can open a setup page (framework, the model, tools, optimizer, tests, ship steps; it explains what happens after Save, saves once, and closes about 5 minutes after you leave the page) instead of asking in the terminal. `/kanban web` opens a live board: a status sentence, the six columns with search, click a card to open its full story in a modal window (your words, prompt, steps and why, decisions, release), an Add button on the Backlog column (an inline form for your words and an optional title; the card lands at the bottom of Backlog and Claude gets it as a web change), drag and drop between Backlog and Blocked and to reorder the Backlog (Doing and Shipped are run by Claude), a Now panel for the Doing card's step, a Needs you list, and one header control that fits the state: Start when the board is paused or idle (it resumes a paused board, then starts the next card), and a Pause menu while a card is being worked, with Pause on next ticket and Pause now (asks to confirm); when the board runs with Doing empty and a card ready it shows Start and an Idle label; and on the card tile itself Block… (asks why), Unblock and To top (Doing and Shipped are read-only), plus Edit (an inline form for title and prompt; your original words stay as written) and Remove (asks inline to confirm; git history keeps the card) on Backlog and Blocked tiles, never in the details window, and a Respond button on Held cards to save a note (the card stays held) or release it to be built. It updates live without losing focus and shows when it is offline. When graphify is installed, a Code map button opens graphify's graph in a new tab (sandboxed, so it cannot reach the board). It is `board.py serve`: Python standard library only, bound to 127.0.0.1 with a random token; `/kanban web stop` ends it. Set `KANBAN_NO_BROWSER=1` to print the URL without opening it. Shipped cards keep their story in `docs/superpowers/cards/`. Its window has a Follow up section: choose Feature or Bug, say what should change, and a new card goes to the bottom of Backlog with the shipped card's story linked (`Follow-up of:`) and the kind (`Kind:`, which picks a `feat/` or `fix/` branch); Claude gets it as a web change, reads the story and acts on it, and the Shipped card stays as history with its follow-ups listed. Before the merge, `board.py evidence` writes a short Evidence block (tests command and result, diff stat, commits, open findings, checks) from git and test output; the card's modal shows it.

**Retro and lessons.** At ship Claude runs `board.py retro` (one line on what slowed the card, up to two lesson candidates) and the story keeps a `## Retro` block. `board.py lessons` lists the candidates across shipped cards, most repeated first; `board.py lessons accept <id> [--text "<edited>"]` or `lessons reject <id>` (or the Lessons button on the web board) is your decision, never the agent's. Accepted lessons live in `.claude/kanban-lessons.md` (28 lessons at most, committed; rejected ones in `.claude/kanban-lessons-rejected.txt`) and Claude pastes them into every card agent's brief.

**Flow metrics.** `board.py metrics` (add `--json`, `--days N`) and a collapsible strip on the web board show shipped cards per week, median and p85 cycle time from Doing to Shipped, blocked share, fix-round rate (approximate: stories whose Done lists a fix wave), reopened cards and rollbacks (`### Reverted` sections and `Revert` commits), each with its sample size and "too few cards" under 5. They come from the git history of `backlog.md` and the archived stories; nothing is added to cards, and it is a view for you, not a score the agent sees.

**Approval gates.** By default cards run on their own. List gates in `.claude/kanban.json` (`"gates": ["spec", "ship", "dependency", "migration"]`, or tick them in `/kanban setup`) and a card that reaches one stops: `board.py approval <slug> <gate>` moves it to Blocked with "Waits on you: approve <gate>" and Claude picks the next card. `dependency` and `migration` trigger only when the branch changes manifests or lockfiles, or migration directories or `.sql` files. The web board shows an Approve button on that card; it writes an `Approved` line and puts the card at the top of Backlog, and the next pick resumes it, past the gate. From the terminal: `board.py approve <slug> <gate>` does the same. Unblock or Respond on a gate card does not clear the wait (it would only stop at the gate again), so use Approve.

**Notifications.** Off by default. `"notify": {"bell": false, "desktop": false, "command": ""}` in `.claude/kanban.json` (or `/kanban setup`) turns on a terminal bell, a desktop message, or a command of yours when a card ships, is Blocked or waits at a gate. The command runs as a shell command on your machine, like the release commands, and gets the card text only as `KANBAN_EVENT`, `KANBAN_TITLE` and `KANBAN_DETAIL`. `board.py notify <shipped|blocked|gate> "<title>"` also logs every event; the web board shows a Needs you badge and a "Since you last looked" panel from that log.

In Claude Code builds with mods, a band above the chat prompt shows the board (state, the Doing card and its step, card counts) with an Open board button; `/kanban-board` toggles it and prints a compact status. The band needs Claude Code with mod support (built and tested on 2.1.332) and shows only in a project with a board. Open board opens the running board in your browser (`board.py web-url --open`) and starts the server when none runs. The band also makes the web board's Start work: it beats a heartbeat (`kanban-session.json` in the git dir) and, when you press Start and the board is idle, submits a start prompt in that open session once. The board tells you whether a session is listening; with none open it says to open Claude Code in the project (or run `/kanban start`) rather than doing nothing.

Each card gets its own branch (`feat/<slug>` or `fix/<slug>`) and worktree; a card ships by rebasing onto main, retesting and a fast-forward merge; then `board.py cleanup <branch>` from the main checkout removes the merged worktree, local and origin branch (it refuses unmerged or unpushed work) and verifies nothing is left.

## Frameworks

- **Superpowers**: brainstorming, writing-plans, worktrees, executing-plans, code review, finishing a branch.
- **Spec Kit**: `/speckit-specify`, `-clarify`, `-plan`, `-tasks`, `-analyze`, `-implement`; specs in `specs/NNN-*/`.
- **BMAD**: clarify, PRD, architecture, story, dev, code review, with the skills your installed version has.
- **None**: a short plan, a build with the `kanban:implementer` skill, review and final review, ship.

Each flow keeps the board's limits: one review and one final review per card, at most one fix round, only the touched test groups until release.

## graphify

Optional, per project. `/kanban setup` installs it (`graphifyy` from PyPI), builds a code-only map (`graphify extract . --code-only`, no model calls) and tells agents in `CLAUDE.md` to use `graphify query` / `explain` instead of reading whole files. `graphify-out/` is git-ignored.

## Other tools

`/kanban setup` can also install ponytail (`claude plugin marketplace add DietrichGebert/ponytail`, then `claude plugin install ponytail@ponytail --scope project`, then `/reload-plugins`). `board.py tools` lists what setup can install.

## Updating

`/kanban update` updates the plugin (`claude plugin marketplace update kanban-plugins`, then `claude plugin update kanban@kanban-plugins -y`), then this project's framework and tools (Superpowers, Spec Kit, BMAD, graphify, ponytail; commands in `board.py updates`), offers once to turn on automatic updates, and ends with `/reload-plugins`. Spec Kit's `specify init --force` is only run after you say yes.

A session start checks GitHub for a newer release at most once a day (3 s timeout, silent on any error) and prints one line if there is one. `KANBAN_NO_UPDATE_CHECK=1` turns it off. To update automatically instead, enable auto-update for `kanban-plugins` in `/plugin` > Marketplaces.

## Versioning

Semantic versioning. `.claude-plugin/plugin.json` holds the version; `CHANGELOG.md` has a section per release; each release is tagged `vX.Y.Z` with a GitHub Release. Updates reach you only when the version changes. Maintainers: `scripts/release.sh X.Y.Z`.

## License

MIT

**Framework steps.** Whatever framework you pick is followed and recorded: each has required steps (for Superpowers: brainstorming, builder-check, writing-plans, worktree, build, tests, code review, verification, finishing). The lead logs each with `board.py step <slug> <name> --note ...`; `board.py brief <slug>` prints the card agent's brief and `board.py brief <slug> <step>` the framework header for a step; `evidence`, `approval ship` and `archive` refuse while a step is missing, and `--skip "<why>"` is the recorded escape. The card modal lists the steps.
