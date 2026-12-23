# Backlog

Board: running (2026-12-22) — cards left: 0
Run goal: Quality, customer, delivery: the 2026-12-22 review cards, one by one

## Doing

- **Examples for Accept, findings and scratchpad** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: ?. Phase: intake.
  Prompt: Add one good Accept line, one good review finding and one good scratchpad example, and drop the rules they make needless.

## Ready for review

## QA


## Backlog

- **Idea: Per-card token and cost budget with a circuit breaker** (asked 2026-11-28) — user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution.". Size: small. Phase: intake. HOLD: proposal, remove this HOLD to build it. Idea 3 in `docs/ideas/2026-11-28-agentic-sdlc-ideas.md`.
- **Idea: Security checks: secrets, dependencies, SAST** (asked 2026-11-28) — user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution.". Size: project. Phase: intake. HOLD: proposal, remove this HOLD to build it. Idea 5 in `docs/ideas/2026-11-28-agentic-sdlc-ideas.md`.
- **Idea: CI integration and flaky-test handling** (asked 2026-11-28) — user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution.". Size: project. Phase: intake. HOLD: proposal, remove this HOLD to build it. Idea 7 in `docs/ideas/2026-11-28-agentic-sdlc-ideas.md`.
- **Idea: Release notes, version bump and rollback plan** (asked 2026-11-28) — user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution.". Size: small. Phase: intake. HOLD: proposal, remove this HOLD to build it. Idea 8 in `docs/ideas/2026-11-28-agentic-sdlc-ideas.md`.
- **Idea: Requirement traceability: words to criteria to commits to tests** (asked 2026-11-28) — user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution.". Size: small. Phase: intake. HOLD: proposal, remove this HOLD to build it. Idea 9 in `docs/ideas/2026-11-28-agentic-sdlc-ideas.md`.
- **Idea: Provenance and audit trail per card** (asked 2026-11-28) — user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution.". Size: small. Phase: intake. HOLD: proposal, remove this HOLD to build it. Idea 10 in `docs/ideas/2026-11-28-agentic-sdlc-ideas.md`.
- **Fewer tools for the card agent** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: ?. Phase: intake. HOLD: measured, not kept (see the note).
  Note: Measured 2026-12-22 on this machine with 315 MCP tools connected: 28,276 tokens at start with them, 21,806 without. My call: not kept for the card agent, because it would lose the browser QA needs and any database or design tool a build uses. The read-only reviewer agent has none of them already. Remove HOLD to build it anyway.
  Prompt: Try withholding MCP tools from the card agent (disallowedTools mcp__*), measure the starting context before and after, and keep it only if it saves enough and does not take a browser tool that QA needs.
- **README matches how cards are worked** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: ?. Phase: intake.
  Prompt: README still says one agent works the whole card and compacts at 100k; describe the current flow in words a new user understands.
- **Web board shows the whole flow** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: ?. Phase: intake.
  Prompt: At 1440px only three columns fit, so QA, Blocked and Shipped fall below Backlog; show all six on a laptop screen, with empty columns narrow, and keep phone and keyboard use working.
- **Needs you comes first on the web board** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: ?. Phase: intake.
  Prompt: Show what waits on the user at the top of the web board with its Approve or Respond button, instead of a small link to a column off screen.
- **Metrics as one line on the web board** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: ?. Phase: intake.
  Prompt: The flow metrics take a large strip above the board; show one line that opens on click and remembers the choice.
- **One main button per card** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: ?. Phase: intake.
  Prompt: Web board cards show up to five buttons; keep one main action and put the rest in a keyboard-friendly menu.
- **Held ideas apart from ready work** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: ?. Phase: intake.
  Prompt: Show held Backlog cards in their own collapsed group with a count, so the Backlog shows what can start now.
- **Empty orange pill and double progress** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: ?. Phase: intake.
  Prompt: The header shows an empty orange pill when nothing needs the user (the hidden attribute loses to .badge), and a card shows its progress twice; fix both.
- **Tokens, agent and diff on the card** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: ?. Phase: intake.
  Prompt: Show on a web board card the tokens used so far, the current agent and phase, and a way to see the branch diff; related to the held idea about a token budget.

## Blocked


## Shipped

- **Reasons beside the odd rules** — v0.77.1 (2026-12-22): Rules that looked arbitrary now say why in a few words, so the model can apply them sensibly in a new case. Story: `docs/superpowers/cards/reasons-beside-the-odd-rules.md`.
- **Effort set by role** — v0.77.0 (2026-12-22): The card agent works at medium effort and the reviewer at high effort, whatever your session is set to. Story: `docs/superpowers/cards/effort-set-by-role.md`.
- **Lead and card instructions apart** — v0.76.0 (2026-12-22): The Lead and the card agent each get only their own instructions. A card agent is now sent about half as much text as before. Story: `docs/superpowers/cards/lead-and-card-instructions-apart.md`.
- **Say each role rule once** — v0.75.1 (2026-12-22): Each role says its rules once: the opening paragraph that repeated them is gone, and the points only it made became rules. Story: `docs/superpowers/cards/say-each-role-rule-once.md`.
- **Faster hook on Read and Bash** — v0.75.0 (2026-12-22): The hook that runs before each Read and Bash is about 40 ms faster, because it loads only what it needs and starts git less often. Story: `docs/superpowers/cards/faster-hook-on-read-and-bash.md`.
- **Fewer board commits** — v0.74.0 (2026-12-22): Fewer bookkeeping commits: a card now takes five from start to QA instead of nine. Starting a run is one commit, picking a card and lowering the budget is one, and a move commits the card's notes with it. Story: `docs/superpowers/cards/fewer-board-commits.md`.
- **One release per run as an option** — v0.73.0 (2026-12-22): A new setting, `release_per: "run"`, makes one release for a whole run: each card is still tested and merged on its own, and one version with one changelog section goes out when the run's cards are done (`board.py release`). The default stays one release per card. It is on the setup page as "One release per run". Story: `docs/superpowers/cards/one-release-per-run-as-an-option.md`.
- **Card state as JSON beside the notes** — v0.72.0 (2026-12-22): The board now keeps what it relies on (a card's phase, its tasks, the proof for each Accept item and the last test run) in a small file only `board.py` writes, so an agent rewriting its notes cannot lose it. `board.py task` adds and ticks tasks. A proof counts only for the Accept item it names. Cards already in flight keep working. Story: `docs/superpowers/cards/card-state-as-json-beside-the-notes.md`.

- **when ticket has multiple tasks it should create** — no release, already shipped (2026-11-29): a card's tasks show as a checklist in its window and as "n of m done" on its tile, ticked live from the scratchpad; this was already in the plugin since the live-checklist release (a5cc46e), so nothing new was built. Story: `docs/superpowers/cards/card-task-checklist.md`.
- **Hide the ponytail board from the chat** — no release, user-level (2026-11-29): the ponytail band no longer shows above the prompt (ponytail's own switch, ~/.claude/.ponytail-band = off; `/ponytail band on` brings it back); nothing changed in openKanban. Story: `docs/superpowers/cards/hide-ponytail-band.md`.
- **Idea: Definition of Ready and Definition of Done checklists** — v0.33.1 (2026-11-29; v0.33.0 went out without its code): a card is not built until it is sized and has its Done-when criteria, and it is not shipped until its tests ran, every criterion has a proof and its release notes are written; both checklists can be trimmed on the Configuration page. Story: `docs/superpowers/cards/ready-done.md`.
- **development process slowed. Somthing go chnaged and no** — report (2026-11-29), no release: the doc "Why the board got slower" (https://claude.ai/artifact/Hru7RAQAU2fcCrHjWK2QqE) shows v0.23.0's enforced framework steps doubled project cards (28 to 57-64 min) and slowed small ones (14 to 17 min), with the causes and their numbers; no code changed. Story: `docs/superpowers/cards/slowdown-report.md`.

v0.2.0 (2026-11-28): models per role (native or subagent), the setup page and live board in the browser, the prompt optimizer, and `/kanban update` with a daily update check. v0.1.0 (2026-11-28): the plugin, `/kanban setup` and the framework flows.