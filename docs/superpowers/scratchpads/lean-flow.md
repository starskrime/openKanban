# Scratchpad: Follow-up: we need to make sure if user select

## Card
user: "something wrong after this implies. simple task takes hours to complete. do research and revert that back" + their prompt: "so many agents creates and process i svery slow simple task takes hours to complete and everthing started after this shipped. eats so many toklen and very slow also does not folow the agent-model configurations. something is wrong and bad." (asked 2026-11-29). Follow-up of docs/superpowers/cards/framework-adopt-defaults.md (v0.25.0). Kind: bug. Size: small.

## Branch
fix/lean-flow

## Worktree
.claude/worktrees/lean-flow

## Head
none

## Step
6 Build

## Done
- [ ] Docs: SKILL.md + 4 flows back to the v0.22.0 flow (implementer + reviewer, lead runs tests), keeping columns, move, Configuration, parallel-cards-free
- [ ] Code: DEFAULTS steps False; step reminders/blocks only when steps is true; selftests updated
- [ ] One review (review role, sonnet)
- [ ] Lead runs the tests, ship

## In flight
implementer (sonnet)

## Next action
On the implementer's report: one review, then the lead runs the tests and ships.

## Decisions
- user's answer (2026-11-29): "Revert v0.23.0" (of: lean flow / revert v0.23.0 / only steps off).
- my call: revert the behaviour, not the git history: a git revert of v0.23.0 conflicts with v0.24-v0.28 built on it. Flow back to v0.22.0 (one implementer + one reviewer, lead runs tests, no step log, no required brief header, no separate tests role); step code kept dormant behind `steps: true` (opt-in), default false. Later features (Ready for review/QA columns, move, Configuration page, faster flow pairs) stay.
- my call: this project's .claude/kanban.json set to steps: false now (the user's decision), so this card runs lean.
- admitted: task 7 review of parallel-cards ran on opus though config says review = sonnet; agent models strictly from config from now on.
- research: report "Why the board got slower" (docs/superpowers/cards/slowdown-report.md): v0.23.0 caused the slowdown; v0.25.0 added no agents.

## Open findings
none

## Tests
none

## External state
none

## Notes
- v0.22.0 flow text: git show v0.22.0:skills/kanban/SKILL.md and git show v0.22.0:skills/kanban/flows/superpowers.md (and plain/speckit/bmad).

## Release
none

## Ledger
none
