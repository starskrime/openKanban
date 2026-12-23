# Scratchpad: Claude can add a card itself

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

The CLAUDE.md rule sends dev tasks to /kanban backlog add, but disable-model-invocation stops Claude running that skill; add a small model-invocable skill that only adds a card, point the rule at it, and check the web Start prompt has a path that works.

## Branch

feat/claude-can-add-a-card-itself

## Worktree

.claude/worktrees/claude-can-add-a-card-itself

## Head

25733033d06548601cdd113d6bd842ef8a65d78b

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — 2573303
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship claude-can-add-a-card-itself

## Decisions

- my call: the skill that runs the board stays the user's alone, because a start approves releases; only adding a card is open to Claude
- my call: web Start runs the real command through the mod, since the user pressed the button

## Open findings

I read the diff myself and tested it live; no separate reviewer. The first live run paraphrased the user's words; the skill now says to copy them, and three more runs did.

## Tests

python3 skills/kanban/board.py selftest board && claude plugin test . -> board.py: selftest passed (board); 38 pass, 0 fail

## External state

none

## Notes

An older project gets the new rule from /kanban update.

## Release

Claude can now put a task on the board itself. Ask for a change in chat, and with the board's CLAUDE.md rule in place Claude adds it as a card in your exact words with the new `openkanban:add` skill. Starting the board stays yours. Start on the web board now runs `/openkanban:kanban start` directly; before, it asked Claude to run a skill Claude may not run, so the button could do nothing. `/kanban update` brings an older CLAUDE.md rule up to date.

## Ledger

none
