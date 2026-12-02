# Scratchpad: One security rule and the factory purpose in SKILL.md

## Card
user (2026-12-01): "Only 1 security rule should be . Nothing not reversible should do without user approval" / "Approve once per run" (answer to: should push, tag and release wait for approval?) / "Purpose of this plugin  to build factotry which has capability to drive development process". Earlier: "Todays model powerfull they do not need more than 20 sentence guidance"; "It is plugin level". Follow-up of: docs/superpowers/cards/skill-outline.md (v0.42.0). Kind: feature. Size: ?.

## Prompt
Make the plugin's purpose a factory that drives the development process, and cut its safety rules to one rule: nothing irreversible happens without user approval. Starting a run (/kanban start, resume, resume <N>, or a card's or the whole board's Start on the web board) approves that run's ships (push, tag, release) once. Any other irreversible act (deleting user data, force-push, rewriting pushed history, publishing outside the repo, changing files outside this repo) sends the card to Blocked as Waits on you: approve <what>. Scope is plugin level only: skills/kanban/SKILL.md (state the purpose and the one rule, replacing the many Never/safety sentences in the Lead rules and the other roles, each role staying at 20 sentences or fewer), reference.md and the spec that maps the 38 safety rules; code-level guards in board.py and the hook stay as code. Add nothing beyond this. Done when SKILL.md has the purpose line and exactly one security rule, no role exceeds 20 sentences, reference.md and the spec match, and an irreversible act outside an approved run's ships lands in Blocked as Waits on you.

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size (card lead)

## Steps
none

## Plan
pending (card lead sizes)

## Done
- [ ] Size + Accept + plan (card lead)

## In flight
Card lead (opus) dispatched by the run lead.

## Next action
Card lead: read the skill-outline story and spec; size.

## Decisions
- "Approve once per run" = starting a run (start, resume, resume <N>, a card's or the board's Start) approves that run's push, tag and release; any other irreversible act -> Blocked "Waits on you: approve <what>".

## Open findings
- From v0.42.0: SKILL.md has 6 words to spare under its 2,000-word check; reference.md is ~2,100 words (optional trim to command data only, run lead's offer).

## Tests
none yet

## External state
none

## Notes
none

## Release
none

## Ledger
none
