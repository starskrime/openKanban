# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [0.90.0] - 2026-12-31

### Added
- On the web board you can drag a card out of Doing, Ready for review or QA by its handle, to Backlog or Blocked. The same is in the card's More menu for the keyboard: "To Backlog" and "Block…".
- The agent working on the card saves its work and stops at its next step. It can no longer merge or push. The branch, the worktree and the files stay.
- In Backlog the card is on HOLD as taken out by you, so the run does not pick it again by itself. In Blocked it waits with the reason you type.
- To bring it back: Respond, then "Release to build", then "To top" or Start (from Blocked: Unblock). Claude goes on from the same branch and phase.
- While any card is shipping, cards in flight stay where they are and the board says which one is shipping. A card whose branch is already merged also stays: finish its ship.
- Fixed: dragging a card by touch did nothing; it works now.
- Known limit: if Claude has the board file open for a change at that moment, the board asks you to try again.

## [0.89.1] - 2026-12-27

### Fixed
- A card whose agent gets stuck three times no longer ends a run with a card budget (`--cards`). The orchestrator takes the card out, adds what is left as smaller cards, and the run starts the first of them. The card's place in the budget is given back once.
- The same now happens when a card's agent runs out of context a second time ("Autocompact is thrashing"). Before, that card could wait for you in Blocked.
- One cause splits a card only once. If a smaller card fails for the same reason, it stays on HOLD, the run's report names the cause, and the run goes on with the other cards. This is a rule the orchestrator follows, and the message at a third limit stop now says it too; no code enforces it.
- A card you put on HOLD yourself while it is within its limits gives no place back.
- Known limit: if a card's agents hang before their first tool call, the place is not given back, so a run on its last card can still end there.

## [0.89.0] - 2026-12-27

### Added
- This version replaces v0.88.0.
- UI checks have a limit: 5 minutes for each card, all agents, pictures and repeats together. Then the next browser, screenshot or simulator look is refused. The agent does not ask you: it goes on and names what it did not get to see. Tests, builds and git still run.
- Change it with `limits.ui_minutes` in `.claude/kanban.json`; 0 is no limit.
- What code still does not see: checks that run in the background, checks inside the project's own scripts and tests, and some scripts that use their own helper file. The other way round, a command that writes a browser test into a file can be refused after the limit; writing the file with the editor works. One long script can run over, since only the next look is refused. A command that builds and looks is not counted, only refused once the minutes are used up.
- Waiting costs one call: a second short sleep in a row is refused, and the message shows how to wait in one command. A loop that waits passes.
- On a card marked `UI: yes` the agent reports one early picture. The Lead looks at it before the review and may change the direction once. This is a rule for the agents; code does not enforce it.
- A card that is stuck three times no longer waits for you: the Lead gives it a new direction. This too is a rule.
- "Not proven" items now have an open box in the evidence.
- Fixes to v0.88.0: a card that is shipping is not reported as over its limit; a `--cards` run gets its slot back when a card stops for the third time; the third stop names uncommitted files so they are saved; saving with `SHA=$(git ...)` is allowed at a limit.

## [0.88.0] - 2026-12-27

### Added
- A card can no longer run away with tokens. Each card has a limit over all its agents, reviews included: 20M tokens (cached reads count) or 240 minutes of work. Change it in `.claude/kanban.json`: `"limits": {"tokens": 20000000, "minutes": 240}`; `0` means no limit.
- At the limit the card's agent saves its work and stops. Nobody asks you: the orchestrator writes down how the card goes on (a narrower step, a smaller slice, or ship what is proven) and a fresh agent gets half a limit more. This can happen twice.
- At the third stop the card goes on HOLD and what is left becomes smaller cards. The first one starts from the finished work and ships it, and the board goes on with it. You need to do nothing.
- Card agents are no longer reused for the next stage or for another card, a main cause of the 48M card: every call read the whole old conversation again. A nudge to an agent in its own stage still passes.
- A ship, a review and helpers that are not the card's are not stopped. A missing setting or an unreadable log blocks nothing.
- `board.py watch` shows what each card in flight has used.
- `HOLD:` on a line of its own under a card now holds it too.
- Not covered yet: browser tools are not stopped by themselves, only at the agent's next command, file read or search. A time limit for UI checks comes in a follow-on card.
- This covers part of the held idea "Per-card token and cost budget with a circuit breaker"; that card stays on HOLD.

## [0.87.0] - 2026-12-27

### Added
- `/kanban setup` now asks which skill sets this project needs, in the terminal and on the browser page: your plugins, Claude's built-in skills, the skills from your claude.ai account and your claude.ai connectors. All are on at first. What you switch off is no longer loaded in this project, and setup shows the starting context before and after (Claude Code's own estimate).
- The choice is for this project and for you only (`.claude/settings.local.json`, kept out of git) and applies from the next session. Run setup again to turn a set back on. openKanban, your framework and the tools you chose always stay on.
- Switching off Claude's built-in skills also switches off the Workflow tool.
- Not offered: skills in your own `~/.claude/skills` folder. One connector or MCP server alone is switched with `/mcp`.
- A project still has one framework; the other sets can be combined freely.

## [0.86.0] - 2026-12-27

### Added
- Card agents start with about half the context: they no longer see your installed skills. Their brief names, by file path, the few skill files the card needs (`board.py brief <slug> --skill <name>` adds one).
- Card agents no longer have the Skill tool, and no connected (MCP) tools such as mail, calendar or docs. The only exception: a card marked `UI: yes.` goes to the new `openkanban:card-ui` agent, which also has these browsers: Claude in Chrome, the Claude desktop browser, Playwright, Chrome DevTools and Puppeteer.
- To get this, update the plugin and run `/reload-plugins`.

## [0.85.0] - 2026-12-27

### Changed
- `/kanban setup` no longer offers the BMAD Method: choose Superpowers, GitHub Spec Kit or None. A project already on BMAD keeps working and can keep it when setup runs again; setup no longer installs or updates BMAD.

## [0.84.2] - 2026-12-22

### Fixed
- The plugin's own web test could hang once in a while on GitHub; it now waits for its helper process to start. GitHub also runs the tests once per release instead of twice.

## [0.84.1] - 2026-12-22

### Fixed
- The README describes the board as it works now: three agents per card, the new web board, and the real default settings.

## [0.84.0] - 2026-12-22

### Added
- A card being worked shows which agent has it, the tokens used so far and when it was last active. Its window has a Diff tab with everything changed so far, files not yet in git included.

## [0.83.1] - 2026-12-22

### Fixed
- The empty pill in the header is gone, and a card shows its progress once.

## [0.83.0] - 2026-12-22

### Added
- Ideas on HOLD sit in their own closed group under the Backlog, so the list and its count show what can start now. Search still finds them.

## [0.82.0] - 2026-12-22

### Added
- Each card on the web board has one main button; the rest sit under More, which works from the keyboard. The header's Pause menu uses the same code.

## [0.81.0] - 2026-12-22

### Added
- The flow metrics are now one line on the web board that you can open; the board remembers your choice.

## [0.80.0] - 2026-12-22

### Added
- What waits on you now comes first on the web board: a Needs you panel lists each card with the button that moves it on.

## [0.79.0] - 2026-12-22

### Added
- The web board shows all six columns side by side on a laptop; empty columns shrink to make room.

## [0.78.0] - 2026-12-22

### Added
- The instructions now show an example of a good Accept line, a good review finding and a scratchpad in mid-card.

## [0.77.1] - 2026-12-22

### Fixed
- Rules that looked arbitrary now say why in a few words, so the model can apply them sensibly in a new case.

## [0.77.0] - 2026-12-22

### Added
- The card agent works at medium effort and the reviewer at high effort, whatever your session is set to.

## [0.76.0] - 2026-12-22

### Added
- The Lead and the card agent each get only their own instructions. A card agent is now sent about half as much text as before.

## [0.75.1] - 2026-12-22

### Fixed
- Each role says its rules once: the opening paragraph that repeated them is gone, and the points only it made became rules.

## [0.75.0] - 2026-12-22

### Added
- The hook that runs before each Read and Bash is about 40 ms faster, because it loads only what it needs and starts git less often.

## [0.74.0] - 2026-12-22

### Added
- Fewer bookkeeping commits: a card now takes five from start to QA instead of nine. Starting a run is one commit, picking a card and lowering the budget is one, and a move commits the card's notes with it.

## [0.73.0] - 2026-12-22

### Added
- A new setting, `release_per: "run"`, makes one release for a whole run: each card is still tested and merged on its own, and one version with one changelog section goes out when the run's cards are done (`board.py release`). The default stays one release per card. It is on the setup page as "One release per run".

## [0.72.0] - 2026-12-22

### Added
- The board now keeps what it relies on (a card's phase, its tasks, the proof for each Accept item and the last test run) in a small file only `board.py` writes, so an agent rewriting its notes cannot lose it. `board.py task` adds and ticks tasks. A proof counts only for the Accept item it names. Cards already in flight keep working.

## [0.71.0] - 2026-12-22

### Added
- Every push and pull request now runs the whole selftest on GitHub, on Linux and macOS. The stuck check also works on a small Linux image that has no `ps` command.

## [0.70.0] - 2026-12-22

### Added
- The plugin's prompts can now be tested. `evals/` has Claude do five real jobs on a small sample board: add a card, say what is going on, respect a pause, size a card, and review a branch with a planted bug. One run of each costs about $0.45; it runs only when you start it (the command is in the README).

## [0.69.0] - 2026-12-22

### Added
- QA has to show the feature working. For each Accept item the agent now uses it the way you would and writes down what it saw; `board.py evidence` refuses proofs like "tests pass" or "OK".

## [0.68.0] - 2026-12-22

### Added
- One good review instead of two similar ones. The final reviewer repeated most of the reviewer's work, so its extra checks moved into the one review and the role is gone. A risky card (your data, approvals, secrets, a migration, or the release itself) gets two independent reviewers at once.

## [0.67.0] - 2026-12-22

### Added
- Reviews now come from an agent that did not write the code and cannot change it. `openkanban:reviewer` has only Read, Grep and Glob; it gets the branch diff, your words and the Accept items, and replies with findings. `board.py reviewed` puts them on the card for the agent that fixes and ships, and a card cannot move to QA before its review.

## [0.66.0] - 2026-12-22

### Added
- Your session no longer checks on its agents every few minutes. `board.py watch --until-stuck` waits in the background and speaks only when a card is idle or looping. Each of the old checks made the session re-read its whole context, about 150k tokens on this project. An agent that dies before its first step is now noticed too.

## [0.65.0] - 2026-12-22

### Added
- A card agent now starts with its scratchpad already in front of it, and it cannot hand over a stale one. If Step, Done or Next action is empty, the file was not touched, or it is not committed, its report is sent back once with what is missing. The second try always goes through, so an agent is never held in a loop.

## [0.64.0] - 2026-12-22

### Added
- After a compaction your session remembers every card in flight. It used to get back only the first card, with that card's whole scratchpad. It now gets one short line per card: title, column, phase, next action and where its scratchpad is.

## [0.63.0] - 2026-12-22

### Added
- backlog.md stays short: it keeps the 8 newest shipped cards, and each ship moves older ones, word for word, to docs/superpowers/shipped.md. The web board, metrics, follow-ups and `After` still see the whole history. Your session reads backlog.md on every run, so on this project's board that is about half as much to read. Nothing to do on your side: the first ship after the update moves the old entries.

## [0.62.0] - 2026-12-22

### Added
- Each card now takes three card agents instead of about five: size and build, review, then QA and ship. Every agent starts by reading about 39k tokens of instructions and context, so this saves roughly 78k tokens a card. Review keeps its own agent, so the code is still judged with fresh eyes.

## [0.61.0] - 2026-12-22

### Added
- Claude can now put a task on the board itself. Ask for a change in chat, and with the board's CLAUDE.md rule in place Claude adds it as a card in your exact words with the new `openkanban:add` skill. Starting the board stays yours. Start on the web board now runs `/openkanban:kanban start` directly; before, it asked Claude to run a skill Claude may not run, so the button could do nothing. `/kanban update` brings an older CLAUDE.md rule up to date.

## [0.60.2] - 2026-12-22

### Fixed
- A card now ships when the project has no `tests` setting. Setup always said you could leave it empty, but the ship then refused. It now retests with the command recorded in the card's evidence and says so. With no command recorded it still refuses, and tells you the three places to set one.

## [0.60.1] - 2026-12-22

### Fixed
- The card lead's instructions now name the role skills by their current name, openkanban:<role>. The old kanban:<role> form was left in one place, and a card agent following it would have asked for a skill that no longer exists.

## [0.60.0] - 2026-12-22

### Added
- Releasing this plugin is faster: scripts/release.sh runs every selftest group side by side, six at a time, about a minute in all. Every group still runs, and one red group still stops the release before anything is tagged or pushed.

## [0.59.1] - 2026-12-22

### Fixed
- Only you can approve a gate now. Claude's hook refuses `board.py approve`, the web board's approve address, and writing the Approved line into backlog.md, and tells you the two ways to approve: the web board, or your own terminal. Git also says where an approval came from: (terminal) or (web).

## [0.59.0] - 2026-12-22

### Added
- Card agents get a 200k auto-compact window instead of 100k, so they stop compacting every few minutes.

## [0.58.0] - 2026-12-06

### Added
- Changed: the card agent now works one phase per dispatch, and the Lead dispatches a fresh card agent from the scratchpad for the next phase.

## [0.57.0] - 2026-12-06

### Added
- `board.py add --after <card>` chains a new Backlog card after another card, so pick waits until that card ships; the card lead splits a plan over about 5 tasks or 15 files into slice 1 plus chained child cards.

## [0.56.0] - 2026-12-06

### Added
- `board.py brief <slug> --restart` briefs a fresh card agent after an `Autocompact is thrashing` failure: resume from the scratchpad, read by line range, pipe long output; a second thrash splits the card or sends it to Blocked.

## [0.55.0] - 2026-12-06

### Added
- The plugin's PreToolUse hook now refuses a Read of a whole text file over 2000 lines or 200 KB and points the agent to graphify, offset/limit and `| tail`; ranged reads, small files, binaries, notebooks and PDFs pass.

## [0.54.0] - 2026-12-06

### Added
- `/kanban setup` now offers to add a short marked openKanban rule to the project's CLAUDE.md (dev tasks go to the board); new `board.py claude-md` adds it once and never twice.

## [0.53.1] - 2026-12-06

### Fixed
- Ship commits another in-flight card's scratchpad and the web Configuration save when they are main's only uncommitted changes, so parallel ships go through; any other change still stops ship untouched. Card agents now finish their card on a pausing board.

## [0.53.0] - 2026-12-06

### Added
- Ship needs no hand steps: board.py move writes the card's Branch field, and board.py ship writes the Shipped entry and pushes main so it matches origin.

## [0.52.0] - 2026-12-06

### Added
- Adding a card to an idle board now asks whether to start it: a popup on the web board after Add, and a question in Claude Code after /kanban backlog add.

## [0.51.0] - 2026-12-05

### Added
- Stuck watch for card agents: the hook records each in-flight card's last tool call, `board.py watch` gives each card ok, idle, looping or over SLE (thresholds in kanban.json `watch`), the Lead nudges, restarts, then blocks a stuck card, and the web board shows last activity and a stuck badge.

## [0.50.4] - 2026-12-05

### Fixed
- Web board: a card the Lead picks now moves to Doing on the next poll, even when focus is still on its Start button.

## [0.50.3] - 2026-12-05

### Fixed
- fix: a started run reads Running in the top right while its last card works; only pause writes Pausing; web Start resumes a spent run budget.

## [0.50.2] - 2026-12-05

### Fixed
- 0.50.2 (patch). Fixed: every Backlog card not on HOLD now shows Start in every board state (running, pausing, paused) and on every poll; when the board can't take it now, the click says why (running at the limit: start it when the card in flight ships; otherwise use Resume).

## [0.50.1] - 2026-12-05

### Fixed
- 0.50.1 (patch). Fixed: while a Claude Code session works the board, the web board's top right shows the Pause menu (Pause on next ticket / Pause now), not a lone Start; the band mod heartbeat now carries busy and /api/board returns working.

## [0.50.1] - 2026-12-05

### Fixed
- Web board: while a Claude Code session works the board (intake, or between cards), the top right shows the Pause button, with Pause on next ticket and Pause now in its menu, and no longer a lone Start. The band mod's heartbeat now carries whether its main loop is mid-turn, and `/api/board` returns it as `working`.

## [0.50.0] - 2026-12-05

### Added
- **Breaking:** the plugin is now `openkanban@openkanban` (it was `kanban@kanban-plugins`), and its agent and skills are `openkanban:card`, `openkanban:card-lead` and `openkanban:<role>`. You still type `/kanban`. An old install cannot update itself to the new name. Move to it in a terminal: `claude plugin uninstall kanban@kanban-plugins` (add `-s <scope>` if it was not installed at user scope), `claude plugin marketplace remove kanban-plugins`, `claude plugin marketplace add starskrime/openKanban`, `claude plugin install openkanban@openkanban`, then `/reload-plugins`.
- While kanban@kanban-plugins is still installed, every session start prints those commands. `/kanban update` prints them too, and never removes the old install itself.
- README refreshed for v0.49.x: install, upgrading, one card agent per card working through role skills, one model setting, Goal and run goal, run-review and run-retro, the SLE and work item age, and the default release.

## [0.49.1] - 2026-12-05

### Fixed
- Retro's Blocked waits count real entries into the Blocked column, so a card with Blocked in its title no longer gets one wait per commit.

## [0.49.0] - 2026-12-05

### Added
- The web board shows the Product Goal and the run goal in one line under the header (hidden when neither is set).
- `board.py run-review` lists cards that were already Blocked before the run began under "Still blocked from before this run (N)", with their reason, instead of under Not shipped.
- `board.py brief <slug> <step> --role` also takes the role skills' names: implementer, reviewer, final-reviewer, researcher.

## [0.48.0] - 2026-12-05

### Added
- Product Goal: write a `Goal:` line under `Board:` in backlog.md; `board.py status` shows it, card briefs judge each card against it and the intake drift check reads it.
- Run goal: `/kanban resume <N> <goal>` (`board.py resume --cards N --goal "<text>"`) writes a `Run goal:` line for the run; `--cards N` without a goal clears it.
- `board.py run-review`: the run's review (Goal and Run goal, shipped this run, not shipped and why, age alerts, a proposed Backlog order); `board.py run-retro`: the run's fix waves, blocked waits and repeated lesson candidates with at most 2 improvements. Both change nothing; the Lead prints them when a run ends.
- `board.py metrics`: a service level expectation line (p85 cycle time) and each in-flight card's age, with `ALERT: past the SLE`.

## [0.47.0] - 2026-12-05

### Added
- `board.py ship` no longer stops when a project has no release command and no scripts/release.sh: it runs the config tests, tags v<version> and pushes main and the tag to origin (tag only when there is no origin).

## [0.46.1] - 2026-12-05

### Fixed
- board.py ship now creates and commits CHANGELOG.md in a repo that has none, instead of stopping half-done after the merge.

## [0.46.0] - 2026-12-05

### Added
- One `kanban:card` agent per card: `/kanban` dispatches `agents/card.md` (no Agent, Task or Workflow tool; compacts at 100,000 tokens) and it works the whole card through role skills: `kanban:card-lead`, `kanban:implementer`, `kanban:reviewer`, `kanban:final-reviewer`, `kanban:researcher`; the prompt optimizer (`kanban:optimizer`) and drift check run in your session at intake.
- `models` is now one model, `orchestrator`, for your session and every card agent; older per-role keys in kanban.json still load and are ignored. The setup page and `/kanban setup` ask for one model.
- `board.py brief <slug>` prints the card agent's brief; a PreCompact hook (`board.py recall --compact-instructions`) keeps each in-flight card's Phase and scratchpad across compactions.
- Review and final review now run for every card, as skills.

## [0.45.0] - 2026-12-01

### Added
- Every role in SKILL.md (Lead, Card lead, implement, review, final_review, research, optimizer) is now a lazy principal engineer who understands the code or state before deciding; implement writes the least code that passes, and review and final_review flag what could be deleted.
- Lead rule 6 and the card-lead brief in reference.md carry each role's Character line to its subagent.
- A selftest (git group) fails when a role's Character line drops the understand-before-deciding trait.

## [0.44.0] - 2026-12-01

### Added
- reference.md is now data only: 1,196 words (was 2,087). The step-detail prose that repeated the role rules and flows is gone; the intake format, card-lead brief, route cells, Blocked line and scratchpad template stay.
- A selftest (git group) checks that every `ref §` pointer in SKILL.md, setup.md, update.md and the flows names an existing reference.md heading.

## [0.43.0] - 2026-12-01

### Added
- SKILL.md now opens with the plugin's purpose: openKanban is a factory that drives the development process, and the roles are its stations.
- One security rule replaces the scattered "Never" rules: nothing irreversible happens without your approval. Starting a run (start, resume, continue, or Start on the web board) approves that run's ships (the push, tag and release of `board.py ship`). Anything else irreversible goes to Blocked as "Waits on you: approve <what>."
- The other role rules are now plain work rules. Lead goes from 15 to 9 rules; code guards in board.py and the hook are unchanged. The spec maps all 38 old safety rows to the rule, the code or a work rule.
- The selftest (git group) checks the purpose line, that there is exactly one security rule, and that the word "never" is gone from SKILL.md and reference.md.

## [0.42.0] - 2026-12-01

### Added
- SKILL.md is now a short outline (4,925 -> 1,994 words): the Role rules are the main guidance, and rules board.py or the hook enforce are one-line pointers.
- Exact commands and formats (intake card, card-lead brief, ship sequence, Pause now and Resume steps, scratchpad template) moved to the new skills/kanban/reference.md, read only when a step needs it.
- A selftest keeps SKILL.md within 1,500-2,000 words and checks reference.md holds the scratchpad headings and the card-lead brief.
- Role rules keep their count and numbering, with tighter wording; every safety rule still has a place (map in the spec).

## [0.41.0] - 2026-12-01

### Added
- Every agent role (lead, card lead, implement, review, final_review, research, optimizer) now has a one-line character and at most 20 one-sentence mandatory rules, in SKILL.md `## Role rules`; briefs paste the role's section.
- The skill is shorter: SKILL.md plus the four flows went from 9,029 to 5,843 words; the flows keep only what their framework adds and point to SKILL.md for the common steps.
- No safety rule was dropped: each one is mapped in the spec's rule inventory.
- A selftest counts the role rules (7 roles, one Character sentence, 1 to 20 one-sentence rules).

## [0.40.0] - 2026-11-30

### Added
- `/kanban resume <N>` (`board.py resume --cards N`) runs N cards, the ones in flight included, then the board pauses; the budget is kept on the Board line (`running (date) — cards left: N`) and pick takes one off per card it starts.
- A Start button on each Backlog card of the web board runs only that card: it moves to the top, the board runs one card, then pauses. Cards on HOLD, waiting on an `After:` card or blocked are refused with a reason.
- `/kanban start`, plain `resume` and the whole-board Start are unchanged.

## [0.39.0] - 2026-11-29

### Added
- Cards can wait on another card: put `After: <slug>` (or ``After: `<title>` ``) after `Size:` and `board.py pick` skips the card until that card is in Shipped, printing what it waits on.

## [0.38.1] - 2026-11-29

### Fixed
- Fixed: a card tile's task total, done count and Step task number no longer disagree. When the scratchpad's Done checklist lists plan tasks as `Task <n> ...`, the board takes all three from those lines (the Step's `task k of N` is rewritten to match); SKILL.md tells the lead to write plan tasks that way.

## [0.38.0] - 2026-11-29

### Added
- The lead now runs each card in a fresh card-lead subagent on the orchestrator model; the card lead works steps 3 to 8 for that card and replies in a few lines, so the lead's own context stays small across a long run.
- A selftest check (locks group) pins that the hook lets a card lead's own calls through and still refuses another session.

## [0.37.0] - 2026-11-29

### Added
- `board.py selftest <group>` runs one named test group (board, web, archive, gates, git, locks, parallel, moves, paths, tokens, groups; several at once are fine), `board.py selftest list` names them, and an unknown group exits 2. Plain `board.py selftest` still runs everything, as release.sh does.
- SKILL.md and the flows tell implementers and the lead in QA to run only the groups a change touches; the full suite runs once, at release.

## [0.36.0] - 2026-11-29

### Added
- The selftest is trimmed: duplicate, variant, doc-wording and trivial checks are gone (1,356 to 1,093 asserts, 5,296 to 4,477 lines, about 107 s); every command and the hook keep a test, and the safety checks stay. The audit is in docs/research/2026-11-29-selftest-audit.md.
- All four flows now say QA runs targeted tests only; the full suite runs once, in scripts/release.sh before the release commit and tag.

## [0.35.0] - 2026-11-29

### Changed
- board.py was one 9,440-line file; it is now an 86-line entry point (still the only command the hooks, SKILL.md and release.sh call) over the `skills/kanban/kanban/` package of 17 modules by responsibility (base, config, model and locks, scratchpad, moves, cards, steps, story, lessons, retro, flow, ship, hooks, metrics, tokens, web, cli; the largest is 614 lines, no import cycles). The selftest moved out of the code into 11 modules under `skills/kanban/tests/`. Every command's output is unchanged.

## [0.34.0] - 2026-11-29

### Changed
- The lead plans each card: at sizing it writes a `## Plan` with only the steps that card needs, who does each (the lead, 1 agent, or a review agent) and why. A low-risk small card is 1 implementer or the lead itself, and the lead checks the diff; a separate review runs only on a risk trigger (shipping, security or tokens, writes to backlog.md or user files, concurrency, about 300+ changed lines, or when asked). A spec and a plan doc are for large or unclear cards only, and the framework's skills are used as tools where they help. In QA the lead checks the change with targeted tests; the full suite runs once, in release.sh.

## [0.33.2] - 2026-11-29

### Fixed
- `board.py tokens` found no session when the board was started as `/kanban:kanban` (the plugin form); it now matches it. It also prints the lead's average cached context per turn, and `board.py tokens --card` lists each card's agents, their tokens per model and their share, plus a count of agents that ran on another model than the one requested.

## [0.33.1] - 2026-11-29

### Fixed
- v0.33.0 was published without its code: a failed merge was not caught and the release ran anyway. 0.33.1 contains the Definition of Ready and Done described under 0.33.0.

## [0.33.0] - 2026-11-29

### Added
- Definition of Ready and Definition of Done: `ready` (`size`, `accept`) and `done` (`tests`, `checks`, `release`) checklists in kanban.json, shown as checkboxes on the setup and Configuration pages (an empty list turns one off). `board.py gate` refuses to start the build of a card that is not sized or has no Accept line, and `ship` and `approval <slug> ship` refuse until the evidence has a test run, one check per Accept item and the Release notes are written; each refusal names what is missing.

## [0.32.0] - 2026-11-29

### Added
- Acceptance criteria on every card: an indented `Accept: a; b; c` line (1-3 checkable statements) that the lead writes at sizing as its call, shown as "Done when" in the card window's Overview and editable on Backlog cards (a bad item is refused with which item and why; nothing is ever dropped). The review checks the branch against it, and `board.py evidence` warns when the card has more criteria than `--check` proofs.

## [0.31.0] - 2026-11-29

### Changed
- The card window has tabs on top: Overview (your words, prompt, notes, Follow-up), Tasks (plan tasks, Done checklist, files), Decisions (notes, decisions, open findings), Evidence and Release (tests, evidence, retro, release) and Timeline. Empty tabs are hidden; the chosen tab, its scroll and a Follow-up draft survive the live refresh; the tabs work with the arrow, Home and End keys and scroll sideways on a phone.

## [0.30.0] - 2026-11-29

### Added
- Live progress on the card: the scratchpad's `## Done` is a checklist (`- [x]` done, `- [ ]` pending) that the lead updates on disk after every subagent report, without waiting for a checkpoint commit. The card window shows it as checkboxes with "x of y done", the in-flight tile shows the same count, and an open card window refreshes by itself on the board's poll, skipping the refresh while you select text or type in it.

## [0.29.0] - 2026-11-29

### Added
- Parallel cards: `parallel` (1-4, default 1) in kanban.json, the setup page and the Configuration page sets how many cards are in flight at once. `pick` fills up to that many, moving each into Doing. Each card has its own worktree, branch and lead claim (`.claude/kanban-lead.d/<slug>`); with 2 or more cards a subagent names its card with a `card:<slug>:` description prefix. Every board.py write to backlog.md takes one board lock, so concurrent updates are never lost. `board.py ship <slug>` ships one card at a time under a ship lock: it rebases, retests, merges the tested commit, picks the version from the latest tag and the card's kind (fix → patch, else minor), writes the CHANGELOG section, runs the release and archives; other cards' writes wait and say which card is shipping; a conflict or a red retest sends the card back to Doing. pause and pause now act on every card, and one card's failure or Blocked leaves the others running. Status, the web board (one tile per card) and the band list every card in flight. With `parallel` at 1 the board works as before (pick now moves the card into Doing itself).

### Changed
- The selftest takes about 135 s (was about 90 s) because of the new concurrency tests.

## [0.28.1] - 2026-11-29

### Fixed
- Cards were slow and costly: since v0.23.0 every card ran a long chain of agents (a separate tests agent run twice, an opus review, a fix wave, a scoped check, per-task reviews), and briefs had to carry a step header. Back to the lean v0.22 flow: a small card is 1 implementer (TDD, runs its own tests) and 1 review on the configured `review` model, plus 1 fix round only if the review finds something (2 or 3 agents); a project card is 1 implementer per plan task and 1 whole-branch review on `final_review`. The lead runs the test command before ship. Agent models come strictly from `board.py config`. The step log is opt-in (`steps: true`); it is off by default. The `tests` role is kept in the config but marked unused. The Ready for review and QA columns, the Configuration page, checkpoint commits and ship are unchanged.

## [0.28.0] - 2026-11-29

### Added
- A Configuration button in the web board header opens the settings page that `/kanban setup` uses, served by the running board server with the same token (`/setup`, `GET`/`POST /api/config`). Saving writes `.claude/kanban.json` at once (not committed), and the lead re-runs `board.py config` at the start of every step, so models, gates, tests, release and notify apply to the next step. Changing the orchestrator model also writes `.claude/settings.json` (applies from the next session, or `/model` now). The framework is read-only on this page: change it with `/kanban setup`, which installs the framework's tools.

## [0.27.0] - 2026-11-29

### Changed
- Faster flow, same checks. The final review and the tests are dispatched together: each framework's review step and its tests step are an unordered pair that `board.py step`, the gate, evidence and archive accept in either order. The branch is rebased before the fix wave, so the tests role runs once in QA on the commit that ships (again only if main moves). Project cards review small related plan tasks in batches of 2-3, with one fix round per batch. The lead commits the card and scratchpad at checkpoints (intake, pick, spec and plan, build done, review done, ship) instead of every step, and `verify` now also reports an uncommitted backlog.md. The selftest's fixed waits became polls plus an instant timeout check (about 5 s). Old step logs of shipped cards stay valid.

## [0.26.0] - 2026-11-29

### Added
- Ready for review and QA columns: `## Ready for review` and `## QA` sections in backlog.md, shown by `board.py status` (with an `In flight: 1/1 (<column>)` line), the web board and the Claude Code band. The lead moves the card in flight with `board.py move <slug> review|qa|doing`: Doing to Ready for review for the final review, to QA for the tests role's full run, back to Doing on a finding or a red run; a card ships (archive) only from QA. One card is in flight across Doing, Ready for review and QA; the user cannot edit, drag or remove a card in those columns. Old backlog.md files open unchanged and get the sections on the first move.

## [0.25.0] - 2026-11-29

### Added
- The Doing card on the web board shows the card's next framework step next to its Phase (e.g. "Phase: build · next: implement"), in the chosen framework's own words; selftests prove Spec Kit and BMAD cards get their own steps in `/api/card`, `gate` and `step`.

### Changed
- A fresh setup turns graphify on by default (code-only map, no model) when graphify, uv or pipx is on PATH: the setup page preselects it and the chat setup offers yes. Superpowers stays the preselected framework. A saved project's answers are never changed, and projects without `.claude/kanban.json` keep the plain flow.

## [0.24.1] - 2026-11-29

### Fixed
- The web board and setup page name the project after its git remote (the last part of origin's URL, without .git) instead of the folder, so a repo cloned into a folder with another name shows its real name; with no remote the folder name stays. The name never carries a password or token from the URL, skips ports and odd segments, decodes percent-encoding, and is worked out once per server instead of on every 2-second poll.

## [0.24.0] - 2026-11-28

### Changed
- The web board header has one control instead of Start, Pause, Pause now and Resume buttons: it reads Start when the board is paused or idle, and Pause while it runs. Pause opens a small menu with Pause on next ticket and Pause now (which asks to confirm, as before); while pausing it offers Pause now and Start. No Start shows while a card is being worked; when the board is running but Doing is empty and a card is ready, it shows Start and the label reads Idle (Ready — press Start). Otherwise the label stays Running, Pausing or Paused. The menu works from the keyboard (Enter or Space, arrows, Esc), closes on an outside click, and has 44 px targets on phones.

## [0.23.0] - 2026-11-28

### Added
- Framework steps: each framework (Superpowers, Spec Kit, BMAD, plain) has a table of required steps; `board.py step <slug> <name> [--note] [--skip "<why>"]` logs each in the scratchpad's `## Steps`, `board.py brief` prints the subagent brief header naming the skill to invoke, the card modal shows the steps, `steps: false` in kanban.json turns the checks off, and hook reminders nudge briefs that name no framework skill.

### Fixed
- `--adopt` cannot adopt `tests`, `verification` or `finishing-a-development-branch`, works only on a scratchpad with no `## Steps`, writes a Decisions line, and is counted in `status` and warned about in `retro`. `evidence` needs the latest `tests` and verification entries on the (rebased) branch tip. A card asked strictly after 2026-11-28 must keep a Steps record (`steps: false` still turns this off); older cards keep the warning. The card's `Branch:` wins over the scratchpad's; the Spec Kit specs proof is scoped to the card's `Spec:` folder.
- The selected framework's process is now followed and recorded per card; `evidence`, `approval <slug> ship` and `archive` refuse when a required step is missing (with `--skip "<why>"` as the recorded escape).

## [0.22.0] - 2026-11-28

### Fixed
- Start on the web board starts an open Claude Code session, or says what to do. The band mod now beats a heartbeat and, on a new web Start (`kanban-start.json`, an id consumed once, ignored if a card is in Doing, another session claimed it, or it is over 10 minutes old), submits a start prompt once the session is idle; sessions claim the event with their own id and only the one whose claim survives submits. A Start on an idle board drops a stale lead lock (one left by a shipped card), and the mod no longer looks at the lock. `/api/board` reports `listener`; the page says "Starting" when a session listens and, when none does, tells you to open Claude Code in the project or run `/kanban start`.

## [0.21.0] - 2026-11-28

### Added
- Notifications on Blocked and ship: `board.py notify <shipped|blocked|gate> "<title>" [--detail "<text>"]` logs the event (last 200, in the git common dir, never committed) and, only when `.claude/kanban.json` `notify` turns them on, rings the terminal bell, shows a desktop message, or runs your own command (card text reaches it only as KANBAN_EVENT, KANBAN_TITLE, KANBAN_DETAIL; 10 s limit; a failure never fails the board). All off by default; set them in `/kanban setup`. Claude notifies after a release and when it moves a card to Blocked by hand; an approval gate notifies by itself. The web board shows a Needs you badge (cards in Blocked) and a dismissible since-you-last-looked panel (`GET /api/digest?since=<ts>`).

## [0.20.0] - 2026-11-28

### Added
- Retro and lessons: at ship the lead runs `board.py retro <slug> --line "<what slowed us>" [--candidate "<lesson>"]` (0-2 candidates, one line, 10-160 characters); the `## Retro` block with a few facts (fix waves, open findings, blocked waits) stays in the card's story. `board.py lessons` lists the candidates across archived stories, most repeated first; `lessons accept <id> [--text "<edited>"]` and `lessons reject <id>` are yours alone: accepted lessons go to `.claude/kanban-lessons.md` (30 lines at most, committed), rejected ones to `.claude/kanban-lessons-rejected.txt`, and each is its own commit. Every brief includes the accepted lessons. The web board has a Lessons button (count of open candidates) and window to accept (with the text editable) or reject (`GET`/`POST /api/lessons`). The agent never writes the lessons files or accepts a lesson.

## [0.19.0] - 2026-11-28

### Added
- Follow-up asks on shipped cards: the window of a Shipped card has a Follow up section (Feature or Bug, and what should change). It adds a Backlog card `Follow-up: <title>` in the usual card format with two fields, `Follow-up of:` (the archived story and release) and `Kind:` (bug or feature); your words stay verbatim, the Shipped card is unchanged and lists its follow-ups (`POST /api/followup`, also `board.py add <words> --follow-up <slug> [--kind bug|feature]`). Claude reads the story first, picks a `fix/` or `feat/` branch from the kind, gives the prompt optimizer the story's summary, and gets the card as a web board change. Flow metrics count a card as reopened by its `Follow-up of:` field instead of matching title text.

## [0.18.0] - 2026-11-28

### Added
- Add button on the Backlog column of the web board: an inline form (your words, optional title) adds a card at the bottom of Backlog in the `/kanban backlog add` format (`POST /api/add`, also `board.py add <words> [--title T]`). The title is made from your first words when empty; a duplicate title or empty words is refused. The card is its own commit and reaches Claude as a web board change, so the prompt optimizer can run.

## [0.17.0] - 2026-11-28

### Added
- Flow metrics: `board.py metrics [--json] [--days N]` and a collapsible strip on the web board (`GET /api/metrics`) show shipped per week, median and p85 cycle time (Doing to Shipped), blocked share, fix-round rate (an approximation from story text), reopened cards and rollbacks, each with its sample size and "too few cards" under 5. Everything is derived from one `git log -p` pass over `backlog.md` plus the archived stories, with no new fields on cards; the result is cached in the git directory (`kanban-metrics.json`, shared by worktrees, never in a working tree). Rollbacks count only `### Reverted` changelog sections and `Revert` commits; a card back in Backlog or Doing after shipping counts as reopened and its next cycle is measured. It is not a score and Claude does not use it.

## [0.16.0] - 2026-11-28

### Added
- Approval gates by risk: `gates` in `.claude/kanban.json` (`spec`, `ship`, `dependency`, `migration`; default none, so the board stays autonomous). `board.py approval <slug> <gate>` blocks the Doing card with "Waits on you: approve <gate>" unless the gate is off, not touched (dependency and migration look at the branch diff), or already approved. The web board shows an Approve button on such a card (`POST /api/approve`): it writes an `Approved` line and returns the card to the top of Backlog. Setup (terminal and web page) offers the gates; the flows call `board.py approval` at the end of step 4 and the start of step 8.

## [0.15.0] - 2026-11-28

### Added
- Evidence block at ship: `board.py evidence <slug> --tests "<cmd>" --result "<line>" [--check "<criterion> :: <proof>"]` writes a short `## Evidence` block into the card's scratchpad from git and test output (tests command, result and sha, diff stat, commits, open findings, ticked checks). The archive keeps it and the card modal shows it for Doing and Shipped cards.

## [0.14.0] - 2026-11-28

### Changed
- Card details open in a modal window instead of the right-side panel: a header with the title, column and chips, a story column (your words, prompt, notes, decisions, findings, tests) next to a facts column (release, timeline, plan tasks, done, files), Esc or a click outside to close, and full screen on phones. The board columns keep the full width.

## [0.13.0] - 2026-11-28

### Changed
- Edit and Remove are on the card itself: Backlog and Blocked tiles open an inline form (title and prompt) or an inline confirm, and the details panel no longer has them.

## [0.12.0] - 2026-11-28

### Added
- A board band above the chat prompt (state, the Doing card and its step, card counts, and an Open board button) and `/kanban-board` to toggle it and print a compact status. It is a Claude Code mod in `hooks/register.tsx`, loaded next to the command hooks. It needs a Claude Code build with mod support (built and tested on 2.1.332). It shows only in a project with a real board (a `backlog.md` whose top has a `Board:` line), never runs two refreshes at once, stops polling while hidden with `/kanban-board`, and Open board opens the running board in the browser (`board.py web-url --open`), starting the server when none runs.

## [0.11.0] - 2026-11-28

### Changed
- The web board uses the full window width: the header and the four columns stretch across wide screens. The setup page keeps its narrow width.

## [0.10.0] - 2026-11-28

### Added
- Respond to held cards from the web board: save a note or release the card to be built.
## [0.9.0] - 2026-11-28

### Changed
- The project is now openKanban (it was claude-kanban). GitHub: https://github.com/starskrime/openKanban. The old URL redirects, so existing installs keep updating and need no reinstall.
- The update check now asks `starskrime/openKanban`.
- `board.py gitignore` writes `# openKanban` and still recognises an existing `# claude-kanban` block.
- The marketplace `kanban-plugins`, the plugin `kanban` and the `/kanban` command are unchanged.

## [0.8.0] - 2026-11-28

### Added
- Web board: edit a Backlog or Blocked card's title and prompt in its details panel, and remove a card (asks to confirm; git history keeps it). Your original words stay as written. Doing and Shipped cards are read-only there. Each change is a commit and reaches Claude.
- `POST /api/edit` and `POST /api/remove`: they act only on the card you opened (its column and current title are checked, so a stale page or a duplicate title can never change another card), refuse titles that would clash with a shipped card or look like card fields, and never touch a nested card's prompt.

## [0.7.0] - 2026-11-28

### Added
- Web board: a Start button in the header, shown when nothing is in Doing and a card is ready. It records a start request that reaches Claude as "Changed on the web board: start (the user asked to start the board: run /kanban start)", resumes a paused board first, and tells you to run `/kanban start` if no Claude Code session is open. It never resumes a card you paused in Doing (use Resume for that).
- `/api/board` reports `pickable` (a Backlog card without HOLD exists).

## [0.6.0] - 2026-11-28

### Added
- `board.py cleanup <branch> [--check]`: after a card ships, removes its worktree and its merged branch, locally and on origin, prunes stale worktree records, and verifies nothing is left. It refuses anything that could lose work: an unmerged branch, a dirty worktree, the default branch or a branch checked out in the main checkout, a missing local branch, a tag shadowing the branch, or an origin branch with commits not in the default branch.

### Changed
- Every card works on a feature branch named `feat/<slug>` or `fix/<slug>`, cut from the up-to-date main in its own worktree. Ship is: rebase onto main, rerun the tests, state "Tests passed: <command> on <sha>", fast-forward merge, push, `board.py cleanup <branch>` (SKILL.md and all four flows).

## [0.5.0] - 2026-11-28

### Added
- Web board: a small "Code map" button in the header opens graphify's interactive graph (`graphify-out/graph.html`) in a new tab. It shows only when graphify is installed and the graph exists.

### Security
- The code map page is served in a sandbox (`Content-Security-Policy: sandbox allow-scripts`, opaque origin), so its scripts cannot read the board's token or call the board's API; every other page keeps `default-src 'self'`.

## [0.4.7] - 2026-11-28

### Fixed
- `.claude/kanban.json` and `.claude/settings.json` are written atomically; a symlinked settings file stays a symlink, keeps its mode and its other keys.
- `board.py set-model` accepts real model names (`opus`, `sonnet`, `haiku`, `default`, `opusplan`, `claude-…`, with `[1m]`), does nothing for `inherit`, and refuses anything else.
- A pausing board whose Doing card was renamed now pauses with a message naming that card.
- A section heading with a trailing space no longer breaks web moves or shipping.
- A web move that changes nothing answers "Already there." instead of a failed commit.
- The command list in `board.py`'s help includes `json`.

## [0.4.6] - 2026-11-28

### Fixed
- `board.py tokens` reads transcripts newest first and stops at the first `/kanban` session, instead of reading every transcript (same result, much faster on big histories); a folder or unreadable file named `*.jsonl` no longer crashes it.

### Removed
- Dead code: an unreachable `version` branch in `run()` and duplicate imports in `selftest()`.

## [0.4.5] - 2026-11-28

### Fixed
- A pattern in `release_commands` can no longer block every command: each pattern is checked on its own (so `(?i)npm publish` works), and a non-list value, a pattern that fails to compile or one that matches every command is skipped; setup rejects the last two with a clear message.
- While paused, `git merge-base`, `git mergetool` and `gh pr list` are no longer blocked, and `git -C "my dir" push`, `git --git-dir x push`, `gh -R o/r pr merge` and `hub merge` now are.

## [0.4.4] - 2026-11-28

### Fixed
- Pause and Resume (web and terminal) always work and commit only the `Board:` line: Claude's uncommitted board edits stay uncommitted in the file, your staged changes are left as they are, a commit that lands at the same moment is never dropped, CRLF files change one line, `commit.gpgsign` is honoured, and nothing is committed during a rebase or merge (a warning says so).
- Board commits retry when git's `index.lock` is briefly held instead of leaving web moves stuck.

## [0.4.3] - 2026-11-28

### Fixed
- Moving a card on the web board keeps all of it: indented lines after a blank line inside a card (sub-cards, notes) move with the card instead of staying behind. The board reader and the web move share one rule for where a card ends.

## [0.4.2] - 2026-11-28

### Fixed
- Two sessions no longer work the same Doing card: the first session whose board subagent call is allowed owns the card (`.claude/kanban-lead`, git-ignored); board subagent calls from another session are refused with how to take over. `/kanban resume`, `start` or `continue` hands the card to the session that types it; `resume` and `pause now` release the lock; a refused call never claims it.

## [0.4.1] - 2026-11-28

### Fixed
- Hooks in projects that do not use the board: one check everywhere (a real `Board: running|pausing|paused` line before the first `## ` heading). A plain `backlog.md` with a `Board:` line under a heading, or a heading on line 1, no longer blocks Agent and release commands; `title` no longer renames the session; `recall` prints nothing after compaction in projects without a board; a `backlog.md` that is not valid UTF-8 counts as no board.

## [0.4.0] - 2026-11-28

### Added
- Board page: four columns (Backlog, Doing, Blocked, Shipped) and a search box that filters cards.
- Card details panel with the card's full story: your words, the task prompt, a timeline, plan tasks, what was done and why, decisions and why, and the release with its changelog section.
- Drag and drop with pointer events (mouse, touch, pen): move cards between Backlog and Blocked, and reorder the backlog. Doing and Shipped are run by Claude.
- `board.py archive <slug> [--from <sha>]`: keeps a card's story in `docs/superpowers/cards/`.
- `GET /api/card`: returns a card's story, read-only.
- `/api/move` takes `before` to place a backlog card ahead of another.

### Changed
- Ship archives the card's scratchpad to `docs/superpowers/cards/` and adds a structured Shipped line to `backlog.md`.
- Scratchpad template: Done and Decisions entries carry `why:`, and there is a new Release section.
- The Recent releases list on the board page is replaced by the Shipped column.

### Fixed
- Legacy shipped clauses in `backlog.md` are parsed whole.

## [0.3.0] - 2026-11-28

### Added
- Board page: a status sentence and actions that fit the state, a Now panel, a Needs you list, Block… (asks for a reason), Unblock and To top, the held reason on Blocked cards, and tasks planned.
- Board page: live updates that keep focus, an offline state, a reload that keeps working, and the project name in the tab title.
- Setup page: role help, Superpowers preselected on a new project, release commands that block while paused (with suggestions), and a note on what happens after Save.
- `/api/ping`; the setup server stops after about 5 minutes without the page.

### Changed
- Pause now asks to confirm on the board page.
- Setup page: one-shot save.
- Both pages share one design: light and dark, AA contrast, keyboard and screen reader support.
- `/api/move` checks the source column and needs a reason to move a card to Blocked.
- Pause and resume reply with `ok`, `state` and `message`; web events are written only on a real change.
- `v`-prefixed versions (v0.2.0) are recognised, newest first, in `status` and on the web.
- The API token is read only from the `X-Token` header.

### Fixed
- The events file no longer loses events after a crash or keeps events already read.
- One board server per repo.
- `release_commands` are validated; blank patterns are rejected.
- The Waits clause is read only at the end of a card's first line, and only the board's own marker counts.

### Security
- Static page files are served with a CSP, `nosniff` and a referrer policy.

## [0.2.0] - 2026-11-28

### Added
- `/kanban update`: updates the plugin, then the project's framework and tools (`UPDATES` table, `board.py updates`), offers automatic updates once (`auto_update_offered` in `.claude/kanban.json`), ends with `/reload-plugins`.
- Update check: a SessionStart hook (`board.py update-check`) prints one line when a newer GitHub release exists; at most once per 24 h, 3 s timeout, silent on errors, off with `KANBAN_NO_UPDATE_CHECK=1`.
- Models per role: each role in `.claude/kanban.json` `models` has a `model` and a `mode` (`native` or `subagent`); new `orchestrator` and `optimizer` roles. Setup asks per role with defaults preselected, and writes the orchestrator model to `.claude/settings.json` without touching other keys (`board.py set-model`).
- Prompt optimizer (`prompt_optimizer`, off by default): intake rewrites the user's words as a task prompt, kept on the card as `Prompt:` and in the scratchpad, with a drift check against the verbatim words.
- `TOOLS` table in board.py (graphify, ponytail), `board.py tools`, and ponytail as an optional setup install.

- `board.py serve --setup`: the setup page in the browser (`skills/kanban/web/setup.html`); `/kanban setup` asks whether to continue in the terminal or in the browser.
- `/kanban web` and `/kanban web stop`: a live board in the browser (`board.py serve`, polls every 2 s) with Pause, Pause now, Resume and moving Backlog and Blocked cards (committed as `backlog.md: <title> moved to <column> (web)`). 127.0.0.1 only, a random token on every request, size-capped POSTs. Web changes reach Claude as "Changed on the web board: …" once, from the UserPromptSubmit hook and `board.py gate`.

### Fixed
- Setup page: "Use defaults" no longer clears the test command and ship steps.

### Changed
- The role `code` is now `implement`. The 0.1.0 string form still loads and is migrated.

## [0.1.0] - 2026-11-28

### Added
- The `/kanban` skill: works a project's `backlog.md` board one card at a time (WIP 1) through size, spec, isolate, build, review and ship; pause, pause now, resume, status.
- `/kanban setup`: per-project, interactive choice and install of the latest Superpowers, GitHub Spec Kit or BMAD Method (or none); optional graphify; test command and ship steps.
- Framework flows for Superpowers, Spec Kit, BMAD and no framework, with the board's review limits and model table.
- `.claude/kanban.json` per-project config; `board.py config`, `init`, `gitignore` and `version` commands.
- Pause gate hooks (`PreToolUse`, `UserPromptSubmit`, `SessionStart` after compaction).
- `scripts/release.sh` for versioned releases.
