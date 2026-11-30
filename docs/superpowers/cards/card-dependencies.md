# Scratchpad: Idea: Dependency and cross-card ordering

## Card line

- ~~**Idea: Dependency and cross-card ordering**~~ (asked 2026-11-28) — user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution.". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/card-dependencies.md`. Branch: `feat/card-dependencies`. Idea 13 in `docs/ideas/2026-11-28-agentic-sdlc-ideas.md`.
  Accept: pick skips a Backlog card whose After: card is not in Shipped and says why; pick takes it once that card is in Shipped (by slug or title); SKILL.md documents the After: field
  Note (you, 2026-11-29): go

## Card

user (asked 2026-11-28): "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution.". Size: small (proposal's estimate). Idea 13 in docs/ideas/2026-11-28-agentic-sdlc-ideas.md. Note (you, 2026-11-29): "go" — the user released the HOLD on the web board.

## Steps

none

## Done

- [x] Size + Accept + plan (card lead)
- [x] Build: After: filter in pick + test + SKILL.md — d5f17f7
- [x] Review (lead checks diff), rebase, QA tests — c464994
- [ ] Ship

## Decisions

- my call: core = `After: <slug or title>` card field (backticks for a title with spaces); pick skips the card until a Shipped entry has that slug or title — why: Idea 13's first bullet, smallest version.
- my call: skipped the same-files conflict warning and web drag-and-drop ordering — why: the idea says WIP is 1 (parallel: 1 here) so conflicts are rare; add later if parallel cards are used.
- my call: an After: naming a card that does not exist keeps the card waiting (pick prints the name it waits on) — why: a typo shows up in pick's output; guessing is worse.
- my call: the HOLD clause was already gone from the card line (the web board removed it); nothing to do.

## Open findings

none

## Tests

selftest parallel: passed (red first on the new asserts); selftest board: passed — on c464994 (rebased)

## External state

none

## Notes

- pick filter: skills/kanban/kanban/flow.py _pick (next to pad_blocked); test: tests/test_parallel.py selftest_parallel_pick.
- skipped lines now carry their own reason; the scratchpad-blocked line text is unchanged.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest parallel board` -> board.py: selftest passed (board parallel) (on c464994)
- Diff: 3 files changed, 30 insertions(+), 5 deletions(-)
- Commits: c464994 pick: skip a card whose After: card has not shipped
- Open findings: none
- Note: branch not rebased on main
- [x] pick skips a Backlog card whose After: card is not in Shipped and says why — test_parallel selftest_parallel_pick: 'skipped "A": waits on "Some Feature" to ship' with B picked, and exit 1 when it is the only card
- [x] pick takes it once that card is in Shipped (by slug or title) — test_parallel: After: feat-x, `Some Feature`, `some feature` each picked once a Shipped entry has that slug/title
- [x] SKILL.md documents the After: field — skills/kanban/SKILL.md step 2 Pick names After: <slug> / After: `<title>`

## Retro

- Slowed us: Nothing slowed us.
- Fix waves: 0
- Open findings at ship: none

## Release

- Cards can wait on another card: put `After: <slug>` (or ``After: `<title>` ``) after `Size:` and `board.py pick` skips the card until that card is in Shipped, printing what it waits on.
