# Backlog

Board: running
Run goal: Quality, customer, delivery: the 2026-12-22 review cards, one by one

## Doing

- **Drag a card out of Doing** (asked 2026-12-31) — user: "i do not have drag option on doing card to move to backlog or blocked". Size: ?. Phase: intake. UI: yes. Scratchpad: `docs/superpowers/scratchpads/drag-a-card-out-of-doing.md`.
  Prompt: On the web board let the user drag a card in Doing to Backlog or Blocked, and do the same from its More menu for keyboard users. Today only Claude moves cards in flight. The move must stop the agent working on the card, keep its branch, worktree and unsaved files, and not let the run pick the card again by itself until the user releases it.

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

## Blocked


## Shipped

- **A stuck card never ends the run** — v0.89.1 (2026-12-27): A card whose agent gets stuck three times no longer ends a run with a card budget (`--cards`). The orchestrator takes the card out, adds what is left as smaller cards, and the run starts the first of them. The card's place in the budget is given back once. Story: `docs/superpowers/cards/a-stuck-card-never-ends-the-run.md`.
- **UI checks have a limit and waits cost one call** — v0.89.0 (2026-12-27): This version replaces v0.88.0. Story: `docs/superpowers/cards/ui-checks-have-a-limit-and-waits-cost-one-call.md`.
- **A card cannot run away with tokens** — v0.88.0 (2026-12-27): A card can no longer run away with tokens. Each card has a limit over all its agents, reviews included: 20M tokens (cached reads count) or 240 minutes of work. Change it in `.claude/kanban.json`: `"limits": {"tokens": 20000000, "minutes": 240}`; `0` means no limit. Story: `docs/superpowers/cards/a-card-cannot-run-away-with-tokens.md`.
- **Setup chooses which skills a project uses** — v0.87.0 (2026-12-27): `/kanban setup` now asks which skill sets this project needs, in the terminal and on the browser page: your plugins, Claude's built-in skills, the skills from your claude.ai account and your claude.ai connectors. All are on at first. What you switch off is no longer loaded in this project, and setup shows the starting context before and after (Claude Code's own estimate). Story: `docs/superpowers/cards/setup-chooses-which-skills-a-project-uses.md`.
- **Card agents get only the skills the orchestrator names** — v0.86.0 (2026-12-27): Card agents start with about half the context: they no longer see your installed skills. Their brief names, by file path, the few skill files the card needs (`board.py brief <slug> --skill <name>` adds one). Story: `docs/superpowers/cards/card-agents-get-only-the-skills-the-orchestrator-names.md`.
- **README matches how cards are worked** — v0.84.1 (2026-12-22): The README describes the board as it works now: three agents per card, the new web board, and the real default settings. Story: `docs/superpowers/cards/readme-matches-how-cards-are-worked.md`.
- **Tokens, agent and diff on the card** — v0.84.0 (2026-12-22): A card being worked shows which agent has it, the tokens used so far and when it was last active. Its window has a Diff tab with everything changed so far, files not yet in git included. Story: `docs/superpowers/cards/tokens-agent-and-diff-on-the-card.md`.
- **Empty orange pill and double progress** — v0.83.1 (2026-12-22): The empty pill in the header is gone, and a card shows its progress once. Story: `docs/superpowers/cards/empty-orange-pill-and-double-progress.md`.

- **when ticket has multiple tasks it should create** — no release, already shipped (2026-11-29): a card's tasks show as a checklist in its window and as "n of m done" on its tile, ticked live from the scratchpad; this was already in the plugin since the live-checklist release (a5cc46e), so nothing new was built. Story: `docs/superpowers/cards/card-task-checklist.md`.
- **Hide the ponytail board from the chat** — no release, user-level (2026-11-29): the ponytail band no longer shows above the prompt (ponytail's own switch, ~/.claude/.ponytail-band = off; `/ponytail band on` brings it back); nothing changed in openKanban. Story: `docs/superpowers/cards/hide-ponytail-band.md`.
- **Idea: Definition of Ready and Definition of Done checklists** — v0.33.1 (2026-11-29; v0.33.0 went out without its code): a card is not built until it is sized and has its Done-when criteria, and it is not shipped until its tests ran, every criterion has a proof and its release notes are written; both checklists can be trimmed on the Configuration page. Story: `docs/superpowers/cards/ready-done.md`.
- **development process slowed. Somthing go chnaged and no** — report (2026-11-29), no release: the doc "Why the board got slower" (https://claude.ai/artifact/Hru7RAQAU2fcCrHjWK2QqE) shows v0.23.0's enforced framework steps doubled project cards (28 to 57-64 min) and slowed small ones (14 to 17 min), with the causes and their numbers; no code changed. Story: `docs/superpowers/cards/slowdown-report.md`.

v0.2.0 (2026-11-28): models per role (native or subagent), the setup page and live board in the browser, the prompt optimizer, and `/kanban update` with a daily update check. v0.1.0 (2026-11-28): the plugin, `/kanban setup` and the framework flows.