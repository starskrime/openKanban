# Scratchpad: Context limit: auto-restart on autocompact thrash

## Card line

- **Context limit: auto-restart on autocompact thrash** (asked 2026-12-06) — user: "i did face with an issue. i did give a card which context did increase the limit of single agent. what can we do ? what options we have ? / agree with your recomendation". Size: small. Phase: size. Scratchpad: `docs/superpowers/scratchpads/context-limit-auto-restart-on-autocompact-thrash.md`. Branch: `feat/context-limit-auto-restart-on-autocompact-thrash`.
  Accept: `board.py brief <slug> --restart` prints the card brief plus a stricter context line (line ranges, graphify first, tail long output); Lead rule 12 and ref § Card lead send an `Autocompact is thrashing` failure to a fresh card agent with that brief, and a second one to a split or Blocked; a selftest covers `brief --restart`.
  Prompt: When a card agent's notification says it failed with Autocompact is thrashing, the Lead dispatches a fresh card agent from the scratchpad with a stricter brief (line ranges, tail output); on a second failure it splits the card or sends it to Blocked; fits Lead rule 12; done when the rule and brief text exist and a test covers the brief.

## Card

user: "i did face with an issue. i did give a card which context did increase the limit of single agent. what can we do ? what options we have ? / agree with your recomendation" Asked 2026-12-05. Size: small. Spec and plan: none (small).

## Prompt

When a card agent's notification says it failed with Autocompact is thrashing, the Lead dispatches a fresh card agent from the scratchpad with a stricter brief (line ranges, tail output); on a second failure it splits the card or sends it to Blocked; fits Lead rule 12; done when the rule and brief text exist and a test covers the brief.

## Steps

none

## Done

- [x] size
- [x] build (a01149f)
- [x] review
- [x] tests (archive git, after rebase on main)
- [ ] ship

## Decisions

- my call: Size small; drift check clean (plan adds nothing to the Prompt) — why: 5 files, no new design.

## Open findings

none (review and final review of a01149f clean: each Accept item covered, no guard removed)

## Tests

selftest archive, git: passed (brief --restart covered in test_archive_steps)

## External state

none

## Notes

Parallel with 3 sibling context-limit cards; they touch hooks.py, the Lead SKILL.md and card-lead SKILL.md, so rebase before ship. The thrash that motivated this: one oversized read made autocompact thrash 3 times.

## Evidence

- Tests: `board.py selftest archive git` -> board.py: selftest passed (archive git) (on b5f0eb8)
- Diff: 6 files changed, 11 insertions(+), 7 deletions(-)
- Commits: b5f0eb8 brief --restart: fresh card agent after an autocompact thrash
- Open findings: none (review and final review of a01149f clean: each Accept item covered, no guard removed)
- Note: branch not rebased on main
- [x] brief --restart prints the card brief plus a stricter context line — kanban/flow.py card_brief(restart), kanban/cli.py brief branch
- [x] Lead rule 12 and ref § Card lead send a thrash to a fresh agent with that brief, a second to a split or Blocked — SKILL.md rule 12, reference.md § Card lead
- [x] a selftest covers brief --restart — tests/test_archive_steps.py check_11

## Retro

- Slowed us: Build was small; the only slowdown was shell quoting of the board.py path in zsh.
- Fix waves: 0
- Open findings at ship: none (review and final review of a01149f clean: each Accept item covered, no guard removed)
Lesson candidate: In zsh call board.py as B=<path>; python3 $B, never a quoted command in a variable.

## Release

`board.py brief <slug> --restart` briefs a fresh card agent after an `Autocompact is thrashing` failure: resume from the scratchpad, read by line range, pipe long output; a second thrash splits the card or sends it to Blocked.
