# Scratchpad: Every agent a lazy principal engineer

## Card
user (asked 2026-12-01): "I want you make sure all agents followint lazy principal engineer character which not rushing to write bunc of code but trying to understand current and then deciding". Kind: feature. Size: small. Earlier user words that bind: "Todays model powerfull they do not need more than 20 sentence guidance"; "It is plugin level".

## Prompt
In skills/kanban/SKILL.md, make every role (Lead, Card lead, implement, review, final_review, research, optimizer) act as a lazy principal engineer who first reads and understands the current code and then decides, instead of rushing to write a lot of code, by adjusting each role's Character line or an existing rule rather than adding new ones, keeping the file at or under 2,000 words and each role at one Character line plus at most 20 one-sentence rules, with the security rule untouched; done when the tests pass and every role's text says to understand the existing code before deciding what to write.

## Branch
feat/lazy-principal

## Worktree
.claude/worktrees/lazy-principal

## Head
none

## Step
6 Build (lead edits directly: doc wording)

## Steps
none

## Plan
my call: small (2 docs + 1 test check, no new design) — why: wording edits in SKILL.md Role rules and reference.md card-lead brief plus one assert in tests/test_git_safety.py.
1. Worktree feat/lazy-principal.
2. Rewrite 7 Character lines with the shared phrase "lazy principal engineer" + "understand"; extend review r3, final_review r4 (flag what could be deleted), Card lead r6 (understand first), implement r3 (least code), Lead r6 (Character line included).
3. Card-lead brief in reference.md: name the Character line.
4. Trim wording to keep SKILL.md <=2,000 words.
5. Test: each Character line has both phrases; run `board.py selftest git`.
6. Lead checks diff (no separate review: <300 lines, doc only).

## Done
- [x] Size + Accept + plan (card lead)
- [ ] Edit SKILL.md Character lines and rules
- [ ] Card-lead brief in reference.md
- [ ] git-group check
- [ ] Drift check (research) at size and before ship

## In flight
Card lead (opus) dispatched by the run lead.

## Next action
Card lead: read the 7 Character lines in SKILL.md Role rules; size.

## Decisions
- my call: no separate review — why: doc card, well under 300 lines, no risk trigger.
- my call: keep step_brief code unchanged — why: Lead rule 6 already pastes the role's section, now explicitly with its Character line.

## Open findings
- Drift (research): Prompt added file scope, caps, done-test (fair readings of binding words); dropped nothing. Run-lead extras (reference.md brief, selftest check) are beyond the Prompt. my call: keep both — why: verbatim says "all agents", and a Character that never reaches a subagent is not followed; the check is a test, not guidance text.

## Tests
none yet

## External state
none

## Notes
- SKILL.md 1,999 words (cap 2,000, git-group test); role rule counts capped at 20; one security rule.

## Release
none

## Ledger
none
