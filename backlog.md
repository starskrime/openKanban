# Backlog

Board: running
Run goal: Quality, customer, delivery: the 2026-12-22 review cards, one by one

## Doing

- **Setup chooses which skills a project uses** (asked 2026-12-27) — user: "also platform has skill framework slection on beginning, and use select multiple and skills which not selected should be part of context att all". Size: ?. Phase: intake. After: `Card agents get only the skills the orchestrator names`. Scratchpad: `docs/superpowers/scratchpads/setup-chooses-which-skills-a-project-uses.md`.
  Prompt: In /kanban setup, terminal and browser, let the user select several of the skill sets found on the machine (plugins, Claude's built-in skills, the anthropic-skills group, claude.ai connectors); what is not selected must not be in the project's context at all (read from the words: should NOT be part of context). openKanban and the chosen framework always stay. Write the choice to .claude/settings.local.json (enabledPlugins, disableBundledSkills, syncClaudeAiSkills, disableClaudeAiConnectors), keeping its other keys. Check: a new session lists only the selected sets, and setup shows the starting context before and after. Open question for the user: one framework per project, or several.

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

- **Card agents get only the skills the orchestrator names** — v0.86.0 (2026-12-27): Card agents start with about half the context: they no longer see your installed skills. Their brief names, by file path, the few skill files the card needs (`board.py brief <slug> --skill <name>` adds one). Story: `docs/superpowers/cards/card-agents-get-only-the-skills-the-orchestrator-names.md`.
- **README matches how cards are worked** — v0.84.1 (2026-12-22): The README describes the board as it works now: three agents per card, the new web board, and the real default settings. Story: `docs/superpowers/cards/readme-matches-how-cards-are-worked.md`.
- **Tokens, agent and diff on the card** — v0.84.0 (2026-12-22): A card being worked shows which agent has it, the tokens used so far and when it was last active. Its window has a Diff tab with everything changed so far, files not yet in git included. Story: `docs/superpowers/cards/tokens-agent-and-diff-on-the-card.md`.
- **Empty orange pill and double progress** — v0.83.1 (2026-12-22): The empty pill in the header is gone, and a card shows its progress once. Story: `docs/superpowers/cards/empty-orange-pill-and-double-progress.md`.
- **Held ideas apart from ready work** — v0.83.0 (2026-12-22): Ideas on HOLD sit in their own closed group under the Backlog, so the list and its count show what can start now. Search still finds them. Story: `docs/superpowers/cards/held-ideas-apart-from-ready-work.md`.
- **One main button per card** — v0.82.0 (2026-12-22): Each card on the web board has one main button; the rest sit under More, which works from the keyboard. The header's Pause menu uses the same code. Story: `docs/superpowers/cards/one-main-button-per-card.md`.
- **Metrics as one line on the web board** — v0.81.0 (2026-12-22): The flow metrics are now one line on the web board that you can open; the board remembers your choice. Story: `docs/superpowers/cards/metrics-as-one-line-on-the-web-board.md`.
- **Needs you comes first on the web board** — v0.80.0 (2026-12-22): What waits on you now comes first on the web board: a Needs you panel lists each card with the button that moves it on. Story: `docs/superpowers/cards/needs-you-comes-first-on-the-web-board.md`.

- **when ticket has multiple tasks it should create** — no release, already shipped (2026-11-29): a card's tasks show as a checklist in its window and as "n of m done" on its tile, ticked live from the scratchpad; this was already in the plugin since the live-checklist release (a5cc46e), so nothing new was built. Story: `docs/superpowers/cards/card-task-checklist.md`.
- **Hide the ponytail board from the chat** — no release, user-level (2026-11-29): the ponytail band no longer shows above the prompt (ponytail's own switch, ~/.claude/.ponytail-band = off; `/ponytail band on` brings it back); nothing changed in openKanban. Story: `docs/superpowers/cards/hide-ponytail-band.md`.
- **Idea: Definition of Ready and Definition of Done checklists** — v0.33.1 (2026-11-29; v0.33.0 went out without its code): a card is not built until it is sized and has its Done-when criteria, and it is not shipped until its tests ran, every criterion has a proof and its release notes are written; both checklists can be trimmed on the Configuration page. Story: `docs/superpowers/cards/ready-done.md`.
- **development process slowed. Somthing go chnaged and no** — report (2026-11-29), no release: the doc "Why the board got slower" (https://claude.ai/artifact/Hru7RAQAU2fcCrHjWK2QqE) shows v0.23.0's enforced framework steps doubled project cards (28 to 57-64 min) and slowed small ones (14 to 17 min), with the causes and their numbers; no code changed. Story: `docs/superpowers/cards/slowdown-report.md`.

v0.2.0 (2026-11-28): models per role (native or subagent), the setup page and live board in the browser, the prompt optimizer, and `/kanban update` with a daily update check. v0.1.0 (2026-11-28): the plugin, `/kanban setup` and the framework flows.