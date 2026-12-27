# Scratchpad: A stuck card never ends the run

## Card line

- **A stuck card never ends the run** (asked 2026-12-27) — user: "platform should be autonom and not ask me , it has main orchetsrator agent and model which can make a direction , go ahead". Size: small. Phase: qa. Scratchpad: `docs/superpowers/scratchpads/a-stuck-card-never-ends-the-run.md`. Branch: `fix/a-stuck-card-never-ends-the-run`.
  Prompt: Close the two known ways a run still stops or waits for the user when a card agent fails, both left open by v0.89.0: a card with three stuck verdicts in a `--cards` run gives its slot back once, as after a third limit stop, so the smaller cards start; a second `Autocompact is thrashing` makes the Lead split the card and go on, never Blocked for the user.
  Accept: on a `--cards 1` run, `board.py pick` after a third stuck verdict (`HOLD: stuck 3 times in <phase>.`) or a second thrash (`HOLD: thrashed 2 times in <phase>.`) starts the smaller card, and a second pick gives no further slot; a HOLD the user set gives no slot back; Lead rule 12 and reference.md say so, and no text sends a second thrash to Blocked.

## Card

user: "platform should be autonom and not ask me , it has main orchetsrator agent and model which can make a direction , go ahead" (asked 2026-12-27). Size: small. Spec and plan: none (small). Card added by the lead from known limits of v0.89.0.

## Prompt

Close the two known ways a run still stops or waits for the user when a card agent fails, both left open by v0.89.0: a card with three stuck verdicts in a `--cards` run gives its slot back once, as after a third limit stop, so the smaller cards start; a second `Autocompact is thrashing` makes the Lead split the card and go on, never Blocked for the user.

## Steps

none

## Done

- [x] size
- [x] build — ef044b6
- [x] review — report in, its three findings fixed in 6d71292
- [x] tests — touched groups and a live pick
- [ ] ship

## Decisions

- my call (lead): reuse the slot-back of the third limit stop, no second mechanism — why: the same event, a card taken out whose work goes on in smaller cards
- my call (lead): only these two; the other two known limits of v0.89.0 stay as they are — why: they are rare and do not wait for the user
- my call: a second thrash takes the card out with `HOLD: thrashed 2 times in <phase>.`, and that gives the slot back too — why: "go on in the same way"; without it a `--cards 1` run would end there
- my call: "once" rests on the card's counted agent use, which forget deletes at the pick — why: it exists, and an agent of a card out of flight is not counted anew
- my call: rule 12 says "smaller cards, once per cause" — why: without it the rule would tell the Lead to split again

## Open findings

- Fixed in 6d71292: findings 1 (reworded HOLD, test red first), 2 and 3 (text) of the review below.
- Known limit: that one cause splits a card only once is a rule in rule 12, § Limits and the hook's third-stop message; no code enforces it.
- Known limit: a card whose agents never made one tool call has no counted use, so its slot is not given back (limits.gave_up).
- Review: ship, no must-fix; its full text is in 12b95a8.

## Tests

`python3 skills/kanban/board.py selftest limits`: "board.py: selftest passed (limits)" on b0ec4d8 (the message's added sentence).
`python3 skills/kanban/board.py selftest limits git parallel watch`: "board.py: selftest passed (git limits parallel watch)" on 6d71292, rebased on main. The reworded case "Stuck 4 times" was red before the fix.
`python3 skills/kanban/board.py selftest limits git`: "board.py: selftest passed (git limits)" on ef044b6; `selftest limits watch parallel` passed before the last wording edit of reference.md. The new test in selftest_third_stop was red before the fix ("a --cards 1 run goes on", "stuck 3 times in build"). No live run: the test makes the real hook count an agent and runs the real pick on a budget of 1.

## External state

none

## Notes

- Both limits are named in docs/superpowers/cards/ui-checks-have-a-limit-and-waits-cost-one-call.md, Open findings.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest limits git parallel watch` -> board.py: selftest passed (git limits parallel watch) (on 6d71292)
- Diff: 5 files changed, 21 insertions(+), 7 deletions(-)
- Commits: 6d71292 fix(limits): a reworded stuck or thrashed HOLD gives the slot back too, and one cause splits a card only once; 0fa74c3 fix(limits): a stuck or thrashed card taken out gives its slot back once, and a second thrash never waits for the user
- Open findings: - Fixed in 6d71292: findings 1 (reworded HOLD, test red first), 2 and 3 (text) of the review below. - Known limit: that one cause splits a card only once is a rule in rule 12, § Limits and the hook's third-stop message; no code enforces it.
- [x] on a `--cards 1` run, `board.py pick` after a third stuck verdict (`HOLD: stuck 3 times in <phase>.`) or a second thrash (`HOLD: thrashed 2 times in <phase>.`) starts the smaller card, and a second pick gives no further slot — ran the branch's board.py pick in a throwaway repo with "cards left: 0" and a hand-written agent count: Next: "Small" for both texts and for "Stuck 4 times."; the same board picked again: Paused: the run's cards are done.
- [x] a HOLD the user set gives no slot back — same repo, "HOLD: wait for me." gave Paused: the run's cards are done, exit 1, on the first pick
- [x] Lead rule 12 and reference.md say so, and no text sends a second thrash to Blocked. — read rule 12, Card lead, Stuck watch and Limits; grep for thrash over the md and py files finds no text that sends it to Blocked

## Retro

- Slowed us: The slot-back matched one exact HOLD wording, which only the review saw; one fix round.
- Fix waves: 0
- Open findings at ship: - Fixed in 6d71292: findings 1 (reworded HOLD, test red first), 2 and 3 (text) of the review below. - Known limit: that one cause splits a card only once is a rule in rule 12, § Limits and the hook's third-stop message; no code enforces it.
Lesson candidate: Code that matches text an agent writes must accept a reworded form, with a test for it.

## Release

- A card whose agent gets stuck three times no longer ends a run with a card budget (`--cards`). The orchestrator takes the card out, adds what is left as smaller cards, and the run starts the first of them. The card's place in the budget is given back once.
- The same now happens when a card's agent runs out of context a second time ("Autocompact is thrashing"). Before, that card could wait for you in Blocked.
- One cause splits a card only once. If a smaller card fails for the same reason, it stays on HOLD, the run's report names the cause, and the run goes on with the other cards. This is a rule the orchestrator follows, and the message at a third limit stop now says it too; no code enforces it.
- A card you put on HOLD yourself while it is within its limits gives no place back.
- Known limit: if a card's agents hang before their first tool call, the place is not given back, so a run on its last card can still end there.
