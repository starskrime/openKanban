# Scratchpad: A stuck card never ends the run

## Card
user: "platform should be autonom and not ask me , it has main orchetsrator agent and model which can make a direction , go ahead" (asked 2026-12-27). Size: small. Spec and plan: none (small). Card added by the lead from known limits of v0.89.0.

## Prompt
Close the two known ways a run still stops or waits for the user when a card agent fails, both left open by v0.89.0: a card with three stuck verdicts in a `--cards` run gives its slot back once, as after a third limit stop, so the smaller cards start; a second `Autocompact is thrashing` makes the Lead split the card and go on, never Blocked for the user.

## Plan
1. Failing test in tests/test_limits.py (selftest_third_stop).
2. limits.gave_up also answers yes for a stuck or thrashed HOLD on a card whose agents were counted; forget already makes it once.
3. SKILL.md rule 12, reference.md Card lead, Stuck watch, Limits.

## Branch
fix/a-stuck-card-never-ends-the-run

## Worktree
.claude/worktrees/a-stuck-card-never-ends-the-run

## Head
ef044b6c9232e46127a954b27e283916d5c67aca

## Step

7 Review: report in

## Steps
none

## Done
- [x] size
- [x] build — ef044b6
- [ ] review
- [ ] tests
- [ ] ship

## In flight
none

## Next action

Fix the findings that are real, in one round; then QA and ship.

## Decisions
- my call (lead): reuse the slot-back of the third limit stop, no second mechanism — why: the same event, a card taken out whose work goes on in smaller cards
- my call (lead): only these two; the other two known limits of v0.89.0 stay as they are — why: they are rare and do not wait for the user
- my call: a second thrash takes the card out with `HOLD: thrashed 2 times in <phase>.`, and that gives the slot back too — why: "go on in the same way"; without it a `--cards 1` run would end there
- my call: "once" rests on the card's counted agent use, which forget deletes at the pick — why: it exists, and an agent of a card out of flight is not counted anew

## Open findings

- Known limit: a card whose agents never made one tool call has no counted use, so its slot is not given back (limits.gave_up).
- Spec and quality reviewed together; nothing found that must be fixed before ship.
- 1. Can wait, but worth taking now (one line): `/Users/bakirtalibov/Desktop/claude-kanban/.claude/worktrees/a-stuck-card-never-ends-the-run/skills/kanban/kanban/limits.py:69`. The match is exact and case-sensitive. If the Lead writes `HOLD: Stuck 3 times in build.`, `stuck 4 times in…` or `stuck 3 times.`, `gave_up` says no. `_pick` then calls `forget`, so correcting the text later cannot bring the slot back, and a `--cards 1` run ends silently. Fix: `re.match(r"(stuck|thrashed) \d+ times\b", hold_reason(card), re.I)`, plus one reworded case in the test.
- 2. Can wait: `skills/kanban/reference.md:37` says the slot comes back "for the limit, stuck and thrashed HOLD texts only", but the limit branch (`limits.py:71`) never reads the text. A HOLD in the user's own words on a card already at its third limit stop still gives a slot. That is old behaviour, but the Accept item excludes it, and the test covers the user's HOLD only with `stops` 0. Fix: say "a card at its third limit stop, or with the stuck or thrashed HOLD text".
- 3. Can wait: nothing bounds the chain. If one cause (a hung service, say) sticks every smaller card, each gives its slot back, so `--cards 1` can go on without end, and more cheaply per round than limit stops. Fix: one sentence in § Limits: a smaller card taken out for the same cause is not split again; name the cause in the report.
- Builder's open finding:** can wait. A thrash needs tool calls, so only an agent hung before its first call is affected. Three in a row points to an outage, with no work to hand on.
- Slot given twice or to the wrong card:** not found. `forget` deletes the counts at the pick, and `_count` starts no new count for a card out of flight.
- Work on the stopped branch:** covered. The agent is stopped first, then § Limits has the Lead commit leftovers and name the branch.
- Accept:** the tests cover both HOLD texts and the second pick. Rule 12 and `reference.md` match, and no skill text I searched sends a second thrash to Blocked.
- Verdict: ship; take finding 1 in the fix stage. I read the code and tests but ran nothing, and no live run has shown a Lead writing these HOLD texts.

## Tests
`python3 skills/kanban/board.py selftest limits git`: "board.py: selftest passed (git limits)" on ef044b6; `selftest limits watch parallel` passed before the last wording edit of reference.md. The new test in selftest_third_stop was red before the fix ("a --cards 1 run goes on", "stuck 3 times in build"). No live run: the test makes the real hook count an agent and runs the real pick on a budget of 1.

## External state
none

## Notes
- Both limits are named in docs/superpowers/cards/ui-checks-have-a-limit-and-waits-cost-one-call.md, Open findings.

## Release
none

## Ledger
none
