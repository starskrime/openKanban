# openKanban

A Claude Code plugin that turns a `backlog.md` file into a Kanban board (Backlog, Doing, Ready for review, QA, Blocked, Shipped) and works it through to ship: one card at a time by default, or up to four at once. It follows the framework you pick per project: Superpowers, GitHub Spec Kit, or none. (It was called claude-kanban; the old GitHub URL redirects.)

## Install

```
/plugin marketplace add starskrime/openKanban
/plugin install openkanban@openkanban
```

Then, in your project:

```
/kanban setup
```

Setup is interactive and safe to re-run. It creates `backlog.md`, asks for the framework (and installs it), the model, optional tools (graphify, ponytail), which skill sets this project loads, your test command and ship steps, writes `.claude/kanban.json` and updates `.gitignore`.

## Upgrading from kanban@kanban-plugins

Before v0.50.0 the plugin was `kanban` in the `kanban-plugins` marketplace. That install cannot update itself to the new name (`claude plugin update` fails with `Plugin "kanban" not found`). Move to the new one in a terminal:

```
claude plugin uninstall kanban@kanban-plugins
claude plugin marketplace remove kanban-plugins
claude plugin marketplace add starskrime/openKanban
claude plugin install openkanban@openkanban
```

Add `-s project` (or `-s local`) to the uninstall if you installed it at that scope, then run `/reload-plugins` or start a new session. Your boards, `.claude/kanban.json` and lessons are untouched, and you still type `/kanban`. While the old install is still there, every session start prints these commands.

## Commands

| Command | Does |
|---|---|
| `/kanban setup` | Per-project setup (above). |
| `/kanban backlog add <task>` | Adds a card to Backlog; starts nothing. Claude can do the same from chat with the `openkanban:add` skill. |
| `/kanban start` | Works the board through to ship, up to `parallel` cards at once. |
| `/kanban resume <N> [goal]` | Runs N more cards, with an optional run goal. |
| `/kanban pause` / `pause now` | Pause after the current card / at once (work saved to its scratchpad). |
| `/kanban resume` / `continue` | Carry on. |
| `/kanban status` | Print the board. |
| `/kanban web` / `web stop` | Open / stop the live board in your browser. |
| `/kanban update` | Update the plugin, the framework and the tools. |

A run is autonomous: it asks no questions, records each assumption as "my call", and sends anything only you can do to Blocked as "Waits on you: …". Starting a run approves its ships (push, tag, release); anything else irreversible waits for you. The pause switch is the `Board:` line in `backlog.md`; while paused, a hook blocks card agents and ship commands (`git push`, `git merge`, `gh pr merge`, your `release_commands`). The same hook refuses a Read of a whole text file over 2000 lines or 200 KB (read a line range instead), so one oversized read cannot make autocompact thrash.

`board.py` is `python3 skills/kanban/board.py` inside the plugin; `board.py help` lists every command.

## How it works

Your session is the Lead. It keeps the board, never the code: `board.py pick` chooses the next card, and the Lead dispatches that card's agents one after another and reads only their short reports.

1. **Size and build** (`openkanban:card`): sizes the card, writes what "done" means (`Accept:`), plans a larger one, and builds it test first.
2. **Review** (`openkanban:reviewer`): judges the branch with fresh eyes. It can only read, so it cannot change the code it judges. A risky card (your data, approvals, secrets, a migration, the release itself) gets two reviewers at once.
3. **Fix and ship** (`openkanban:card`): fixes the real findings, checks each `Accept:` item, ships, and writes one line on what slowed the card.

The card's scratchpad (`docs/superpowers/scratchpads/<slug>.md`) carries it from one agent to the next, and across pauses and compactions. Beside it, `<slug>.json` holds what the board counts on (phase, tasks, proof for each `Accept:` item); only `board.py` writes it. An agent starts with it in front of it and cannot hand over a stale one. The roles are skills (`openkanban:card-lead`, `openkanban:implementer`, `openkanban:reviewer`, `openkanban:researcher`); a card agent sees no other installed skill, only the files its brief names (`board.py brief <slug> --skill <name>` adds one), and gets a browser when the card says `UI: yes.`; the prompt optimizer (`openkanban:optimizer`) and the drift check run in your session when a card is added.

Each card gets its own branch (`feat/<slug>` or `fix/<slug>`) and worktree. There is at most one fix round, and only the test groups the change touches run until release. `board.py ship <slug>` rebases, retests, merges fast-forward, bumps the version (minor, or patch for a fix), writes the CHANGELOG, releases and archives the card's story to `docs/superpowers/cards/`. `backlog.md` keeps the 8 newest shipped cards; older ones move to `docs/superpowers/shipped.md`. The default release, with no `release` steps and no `scripts/release.sh`, runs your tests, tags `v<version>` and pushes main and the tag. `board.py cleanup <branch>` then removes the merged worktree and branches.

## Goals, review and retro

- **Product Goal.** Write a `Goal:` line under `Board:` in `backlog.md`. Card briefs and the drift check judge each card against it.
- **Run goal.** `/kanban resume <N> <goal>` writes a `Run goal:` line for that run.
- **Run review and retro.** When a run ends, the Lead prints `board.py run-review` (shipped, not shipped and why, age alerts, a proposed Backlog order) and `board.py run-retro` (fix waves, blocked waits, at most two improvements). Both are proposals; they change nothing.
- **Card retro and lessons.** At ship each card records one line on what slowed it and up to two lesson candidates. `board.py lessons` lists them; `lessons accept <id>` or `lessons reject <id>` (or the Lessons button on the web board) is your call. Accepted lessons (`.claude/kanban-lessons.md`, 28 at most) go into every card agent's brief.
- **Flow metrics.** `board.py metrics` (`--json`, `--days N`) and the web board show throughput per week, median and p85 cycle time, the SLE (p85 cycle time) with each in-flight card's work item age and an alert past it, blocked share, fix-round rate, reopened cards and rollbacks. They come from git history; the agent never sees them as a score.

## Config: `.claude/kanban.json`

Committed with the project. No file means framework `none` and these defaults:

```json
{ "version": 1,
  "framework": "none",
  "parallel": 1,
  "graphify": false,
  "prompt_optimizer": false,
  "models": { "orchestrator": { "model": "opus" } },
  "tests": "",
  "release": [],
  "release_commands": [] }
```

- `framework`: `superpowers`, `speckit` or `none` (`bmad` still works in projects that already use it).
- `parallel`: the WIP limit, 1 to 4. Each card has its own worktree; cards ship one at a time, and one card's Blocked leaves the others running.
- `limits`: what one card may use over all its agents, `{"tokens": 20000000, "minutes": 240, "ui_minutes": 5}` by default (cached reads count; `0` is no limit). At a token or time limit its agent saves and stops, and the lead decides how to go on, without asking you. `ui_minutes` is for checking the app on screen, building it not counted: when it is used up the card ships with what was not checked named in its evidence and release notes.
- `models.orchestrator.model`: one model (`opus`, `sonnet`, `haiku`, `inherit`) for your session and every card agent. Setup writes it to `.claude/settings.json`; it applies from the next session, or `/model` now.
- `prompt_optimizer`: `/kanban backlog add` keeps your words verbatim and adds a `Prompt:` line (goal, scope, constraints, acceptance check); later steps are checked against your words.
- `tests`: your test command (empty: the agent finds it in CLAUDE.md, records it on the card, and the ship retests with it). `release`: ship steps in words. `release_per`: `"card"` (default) releases every card; `"run"` merges each tested card and makes one release, with one changelog section, when the run's cards are done (`board.py release`). `release_commands`: regexes the pause gate also blocks.
- `gates`: `spec`, `ship`, `dependency`, `migration`. A card that reaches a listed gate goes to Blocked as "Waits on you: approve <gate>"; Approve on the web board or `board.py approve <slug> <gate>` in your terminal lets it pass; the hook refuses both to agents. `dependency` and `migration` trigger only when the branch changes manifests, lockfiles, migrations or `.sql` files.
- `notify`: `bell`, `desktop`, or a `command` of yours, run when a card ships, is Blocked or waits at a gate (card text only in `KANBAN_EVENT`, `KANBAN_TITLE`, `KANBAN_DETAIL`).
- `steps`: `true` logs the framework's required steps and checks them before ship (default: off).

`board.py config` prints the merged result.

## In the browser

`/kanban setup` can open a setup page instead of asking in the terminal. `/kanban web` opens a live board (`board.py serve`: Python standard library, bound to 127.0.0.1 with a random token; `KANBAN_NO_BROWSER=1` prints the URL instead):

- first, **Needs you**: every card that waits on you, with the button that moves it on;
- the six columns with search; a card being worked shows its progress, its agent, the tokens used so far and when it was last active. Ideas on HOLD sit in a closed group under the Backlog;
- the Goal, the run goal, and the last 30 days in one line that opens to the flow metrics;
- a card's full story in a window: your words, prompt, steps, decisions, evidence, release, and the diff so far while it is worked; for a shipped card a Follow up form (Feature or Bug) that adds a linked card;
- one main button per card (Start, Respond on a held card, Approve at a gate, Unblock) and the rest under More: To top, Block, Edit, Remove. Drag cards between Backlog and Blocked, or take one Claude works on out to either: its agent saves and stops, its branch stays. Add sits on the Backlog;
- one header control: Start when the board is paused or idle, a Pause menu (next ticket, or now) while a card runs;
- a Code map button when graphify is installed.

In Claude Code builds with mods (tested on 2.1.332), a band above the prompt shows the board with an Open board button, and `/kanban-board` toggles it. The band also lets the web board's Start reach an open session.

## Frameworks

- **Superpowers**: brainstorming, writing-plans, worktrees, executing-plans, code review, finishing a branch.
- **Spec Kit**: `/speckit-specify`, `-clarify`, `-plan`, `-tasks`, `-analyze`, `-implement`; specs in `specs/NNN-*/`.
- **BMAD** (only projects already on it; setup no longer offers it): clarify, PRD, architecture, story, dev, code review, with the skills your installed version has.
- **None**: a short plan, a build by the `openkanban:implementer` rules, one review, ship.

With `steps: true`, each framework's required steps are logged with `board.py step`; evidence, the ship gate and archive refuse while one is missing (`--skip "<why>"` is the recorded escape).

## Tools

- **graphify** (optional): setup installs it, builds a code-only map (no model calls) and tells agents in `CLAUDE.md` to use `graphify query` / `explain` instead of reading whole files.
- **Skill sets**: setup lists what Claude loads here (your plugins, Claude's built-in skills, the skills and connectors from claude.ai), all on at first. What you switch off leaves this project's context from the next session, and setup shows the starting context before and after (Claude Code's own estimate). The choice is yours alone, in `.claude/settings.local.json`; run setup again to turn a set back on. openKanban, your framework and the tools you chose stay on. Switching off the built-in skills also switches off the Workflow tool, and switching them back on removes `disableWorkflows` from that file even if you had set it yourself.
- **ponytail** (optional): setup installs it at project scope. `board.py tools` lists what setup can install.

## Updating

`/kanban update` runs `claude plugin marketplace update openkanban` and `claude plugin update openkanban@openkanban`, then updates the project's framework and tools (`board.py updates`), offers once to turn on automatic updates, and ends with `/reload-plugins`. Spec Kit's `specify init --force` runs only after you say yes. If it finds `kanban@kanban-plugins`, it prints the upgrade commands above instead.

A session start checks GitHub for a newer release at most once a day (3 s timeout, silent on any error). `KANBAN_NO_UPDATE_CHECK=1` turns it off. To update automatically, enable auto-update for `openkanban` in `/plugin` > Marketplaces.

## Versioning

Semantic versioning. `.claude-plugin/plugin.json` holds the version, `CHANGELOG.md` has a section per release, and each release is tagged `vX.Y.Z` with a GitHub Release. Maintainers: `scripts/release.sh X.Y.Z`.

## Checking the plugin

- **Its code:** `scripts/selftest.sh` runs every test group; a release runs it, and so does GitHub on each push, on Linux and macOS.
- **Its prompts:** `claude plugin eval . --scaffold --allow-tools Bash Write Edit --ablation none --model claude-sonnet-5-6 --max-cost-usd 3` has Claude do five real jobs on a small sample board: add a card, say what is going on, respect a pause, size a card, and have a branch with a planted bug reviewed. It calls models, so run it when you change a skill, agent or hook text: one run of each (`--runs 1`) took 30 seconds and about $0.45 at list price, the default three runs about $1.40.

## License

MIT
