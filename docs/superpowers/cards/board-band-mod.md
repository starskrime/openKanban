# Scratchpad: Board pane mod (/kanban-board)

## Card line

- **Board pane mod (/kanban-board)** (asked 2026-11-28) — user: "later: a pane that shows the board beside the chat, and a compact /kanban-status". Size: small. Phase: build. Branch: feat/board-band-mod. Scratchpad: `docs/superpowers/scratchpads/board-band-mod.md`.
  Prompt: i need that plugin panel near in chat input and have all required view and button to open board as well
  Note (you, 2026-11-28): go

## Card

user: "later: a pane that shows the board beside the chat, and a compact /kanban-status" (asked 2026-11-28; was HOLD). The user later wrote the card's Prompt on the web board: "i need that plugin panel near in chat input and have all required view and button to open board as well", and released the HOLD with the note "go" (2026-11-28). Size: small. Spec/plan: none.

## Prompt

i need that plugin panel near in chat input and have all required view and button to open board as well

## Done

- band + /kanban-board (659d540), URL file + web-url (8fc3cc3), review fixes (a9c5878: no polling without a real board, in-flight guard, no polling while hidden, web-url --open, stderr toast), type fix (aa16f62). Reviews: task + final; scoped check pass; 12/12 module tests; selftest passed.

## Decisions

- my call: "near the chat input" = a Claude Code mod band (ui.render on component AbovePrompt), not a separate pane: it sits right above the prompt. It shows: board state (running/pausing/paused), the Doing card title + its step, counts (Backlog/Doing/Blocked/Shipped), and a button "Open board" that opens the web board (starts `board.py serve` if none is running and opens its URL).
- my call: also a slash command `/kanban-board` (the original words asked for a compact status) that toggles the band / prints a compact status.
- my call: data from `python3 <plugin>/skills/kanban/board.py json` (check the exact command) via $.process, refreshed on a $.clock timer (~5 s) and after prompts; hidden when the project has no board.
- my call: develop under /Users/bakirtalibov/.claude/dev-mods/106d23df-dcad-48fd-847d-b84002bcb590/kanban-board/ (hot reload in this session), then ship inside the kanban plugin (plugin hooks.json `modules` entry, if the engine allows modules next to command hooks — verify in reference.md) so every install gets it.
- my call: release v0.12.0.
- Skill docs: /private/tmp/claude-501/bundled-skills/2.1.332/9a3c3d45a4b14832fb9e70bd6f6b3785/plugin-authoring/ (SKILL.md text in the lead's context; reference.md; examples/band.tsx, band-state.d.ts, pane.tsx, pane.test.tsx; types/claude-code.d.ts).

## Open findings

none

## Tests

selftest for board.py; `claude plugin validate`, `tsc -p`, `claude plugin test` for the mod.

## External state

v0.11.0 released.

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout except through the mod's own Open-board path; no `timeout` binary.
- Board order: the user released 6 held cards (go); they come before the remaining UI cards (modal, Start fix, card buttons) unless the user reorders.

## Release

v0.12.0 (2026-11-28). Commits: feat: board band…, fix: Open board reopens…, fix: band polls only real boards…, fix: band type check (aa16f62). Released with scripts/release.sh 0.12.0; dev mod copy removed; cleaned with board.py cleanup.
