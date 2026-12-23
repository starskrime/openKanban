# Scratchpad: Claude can add a card itself

## Card line

- **Claude can add a card itself** (asked 2026-12-22) — user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead.". Size: small. Phase: build. Scratchpad: `docs/superpowers/scratchpads/claude-can-add-a-card-itself.md`. Branch: `feat/claude-can-add-a-card-itself`.
  Prompt: The CLAUDE.md rule sends dev tasks to /kanban backlog add, but disable-model-invocation stops Claude running that skill; add a small model-invocable skill that only adds a card, point the rule at it, and check the web Start prompt has a path that works.
  Accept: asked in chat, Claude adds a card with the user's exact words and starts nothing; the CLAUDE.md rule names that skill and an older rule is brought up to date; Start on the web board runs the start command in a live session

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

The CLAUDE.md rule sends dev tasks to /kanban backlog add, but disable-model-invocation stops Claude running that skill; add a small model-invocable skill that only adds a card, point the rule at it, and check the web Start prompt has a path that works.

## Steps

none

## Done

- [x] size
- [x] build — 2573303
- [x] review
- [x] tests
- [ ] ship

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

## Evidence

- Tests: `python3 skills/kanban/board.py selftest board && claude plugin test .` -> board.py: selftest passed (board); 38 pass, 0 fail (on 4b8453b)
- Diff: 8 files changed, 49 insertions(+), 8 deletions(-)
- Commits: 4b8453b Claude can add a card itself; web Start runs the start command
- Open findings: I read the diff myself and tested it live; no separate reviewer. The first live run paraphrased the user's words; the skill now says to copy them, and three more runs did.
- Note: branch not rebased on main
- [x] asked in chat, Claude adds a card with the user's exact words and starts nothing — live claude -p runs in a demo project: one chat request became one card with the exact words, two requests in one message became two cards, a plain question added none, and nothing was started
- [x] the CLAUDE.md rule names that skill and an older rule is brought up to date — the CLAUDE.md rule names openkanban:add; selftest board: an older rule is replaced in place and the text around it is kept
- [x] Start on the web board runs the start command in a live session — live session on a demo board: a web Start ran /openkanban:kanban start by itself; before, an earlier session of this project shows the same prompt refused because of disable-model-invocation

## Retro

- Slowed us: Both paths told Claude to run a skill it is not allowed to run; unit tests with stubs could not show that, one live session did.
- Fix waves: 0
- Open findings at ship: I read the diff myself and tested it live; no separate reviewer. The first live run paraphrased the user's words; the skill now says to copy them, and three more runs did.
Lesson candidate: A prompt that tells Claude to use a skill needs one live check that Claude is allowed to run it.

## Release

Claude can now put a task on the board itself. Ask for a change in chat, and with the board's CLAUDE.md rule in place Claude adds it as a card in your exact words with the new `openkanban:add` skill. Starting the board stays yours. Start on the web board now runs `/openkanban:kanban start` directly; before, it asked Claude to run a skill Claude may not run, so the button could do nothing. `/kanban update` brings an older CLAUDE.md rule up to date.
