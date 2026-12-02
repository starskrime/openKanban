# Scratchpad: Every agent a lazy principal engineer

## Card line

- **Every agent a lazy principal engineer** (asked 2026-12-01) — user: "I want you make sure all agents followint lazy principal engineer character which not rushing to write bunc of code but trying to understand current and then deciding". Size: small. Phase: build. Scratchpad: `docs/superpowers/scratchpads/lazy-principal.md`. Kind: feature. Branch: `feat/lazy-principal`.
  Prompt: In skills/kanban/SKILL.md, make every role (Lead, Card lead, implement, review, final_review, research, optimizer) act as a lazy principal engineer who first reads and understands the current code and then decides, instead of rushing to write a lot of code, by adjusting each role's Character line or an existing rule rather than adding new ones, keeping the file at or under 2,000 words and each role at one Character line plus at most 20 one-sentence rules, with the security rule untouched; done when the tests pass and every role's text says to understand the existing code before deciding what to write.
  Accept: every role Character line in SKILL.md names a lazy principal engineer who understands before deciding, review roles flag what could be deleted, security rule untouched; the card-lead brief and Lead rule 6 carry each Character line to its subagent; a git-group check fails when a Character line drops the trait, SKILL.md at most 2,000 words, `board.py selftest git` passes.

## Card

user (asked 2026-12-01): "I want you make sure all agents followint lazy principal engineer character which not rushing to write bunc of code but trying to understand current and then deciding". Kind: feature. Size: small. Earlier user words that bind: "Todays model powerfull they do not need more than 20 sentence guidance"; "It is plugin level".

## Prompt

In skills/kanban/SKILL.md, make every role (Lead, Card lead, implement, review, final_review, research, optimizer) act as a lazy principal engineer who first reads and understands the current code and then decides, instead of rushing to write a lot of code, by adjusting each role's Character line or an existing rule rather than adding new ones, keeping the file at or under 2,000 words and each role at one Character line plus at most 20 one-sentence rules, with the security rule untouched; done when the tests pass and every role's text says to understand the existing code before deciding what to write.

## Steps

none

## Done

- [x] Size + Accept + plan (card lead)
- [ ] Edit SKILL.md Character lines and rules
- [ ] Card-lead brief in reference.md
- [ ] git-group check
- [x] Drift check (research) at size and before ship

## Decisions

- my call: keep the trims the pre-ship drift check named (full-suite reminder, Read little) — why: each role still says run only the touched or targeted groups, which rules out the full suite; Read little contradicts understand-first. Old traits stay in rules (Lead r1 calls, Card lead r5 git, optimizer r2, research r1, final_review r2).
- my call: no separate review — why: doc card, well under 300 lines, no risk trigger.
- my call: keep step_brief code unchanged — why: Lead rule 6 already pastes the role's section, now explicitly with its Character line.

## Open findings

none open (both drift checks settled as my calls under Decisions)

## Tests

none yet

## External state

none

## Notes

- SKILL.md 1,999 words (cap 2,000, git-group test); role rule counts capped at 20; one security rule.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest git` -> board.py: selftest passed (git) (on 5de73ef)
- Diff: 3 files changed, 23 insertions(+), 22 deletions(-)
- Commits: 5de73ef kanban: every role a lazy principal engineer who understands before deciding
- Open findings: - Drift (research): Prompt added file scope, caps, done-test (fair readings of binding words); dropped nothing. Run-lead extras (reference.md brief, selftest check) are beyond the Prompt. my call: keep both — why: verbatim says "all agents", and a Character that never reaches a subagent is not followed; the check is a test, not guidance text.
- Note: branch not rebased on main
- [x] every role Character line names a lazy principal engineer who understands before deciding, review roles flag deletions, security rule untouched — 5de73ef SKILL.md Role rules; security rule line unchanged in diff
- [x] card-lead brief and Lead rule 6 carry each Character line — 5de73ef reference.md Card lead brief + SKILL.md Lead rule 6
- [x] git-group check fails when a Character line drops the trait, SKILL.md at most 2,000 words, selftest git passes — red AssertionError Lead on a stripped line, then board.py: selftest passed (git); SKILL.md     2000 words

## Retro

- Slowed us: Accept line failed the gate twice: items over 200 chars and an apostrophe; write Accept items short and plain.
- Fix waves: 0
- Open findings at ship: - Drift (research): Prompt added file scope, caps, done-test (fair readings of binding words); dropped nothing. Run-lead extras (reference.md brief, selftest check) are beyond the Prompt. my call: keep both — why: verbatim says "all agents", and a Character that never reaches a subagent is not followed; the check is a test, not guidance text.
Lesson candidate: Write each Accept item under 200 characters with no quote characters, or the Ready gate refuses it.

## Release

- Every role in SKILL.md (Lead, Card lead, implement, review, final_review, research, optimizer) is now a lazy principal engineer who understands the code or state before deciding; implement writes the least code that passes, and review and final_review flag what could be deleted.
- Lead rule 6 and the card-lead brief in reference.md carry each role's Character line to its subagent.
- A selftest (git group) fails when a role's Character line drops the understand-before-deciding trait.
