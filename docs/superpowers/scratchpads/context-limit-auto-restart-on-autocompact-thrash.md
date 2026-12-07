# Scratchpad: Context limit: auto-restart on autocompact thrash

## Card
user: "i did face with an issue. i did give a card which context did increase the limit of single agent. what can we do ? what options we have ? / agree with your recomendation" Asked 2026-12-05. Size: small. Spec and plan: none (small).

## Prompt
When a card agent's notification says it failed with Autocompact is thrashing, the Lead dispatches a fresh card agent from the scratchpad with a stricter brief (line ranges, tail output); on a second failure it splits the card or sends it to Blocked; fits Lead rule 12; done when the rule and brief text exist and a test covers the brief.

## Branch
feat/context-limit-auto-restart-on-autocompact-thrash

## Worktree
.claude/worktrees/context-limit-auto-restart-on-autocompact-thrash

## Head
a01149f

## Step
8 QA

## Steps
none

## Done
- [x] size
- [x] build (a01149f)
- [x] review
- [ ] tests
- [ ] ship

## In flight
none

## Plan
1. flow.card_brief(board, slug, restart=False): restart appends a stricter context line.
2. cli: `brief <slug> --restart`.
3. SKILL.md Lead rule 12 + reference.md § Card lead: thrash -> `brief --restart` fresh agent; second -> split or Blocked.
4. test_archive_steps: `brief fx --restart`.

## Next action
Rebase, evidence, retro, ship (step 8).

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

## Release
none

## Ledger
none
