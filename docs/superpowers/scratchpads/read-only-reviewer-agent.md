# Scratchpad: Read-only reviewer agent

## Card

user: "Okay, so create a ticket for each of them and start to work on it one by one, but make sure you're always thinking quality, you're always thinking customer, and you're always thinking delivery. So go ahead." Asked 2026-12-22. Size: small. Spec and plan: none.

## Prompt

Review runs in its own openkanban:reviewer agent with only Read, Grep and Glob, so the reviewer cannot edit the code it judges; the diff and test result reach it in its brief.

## Branch

feat/read-only-reviewer-agent

## Worktree

.claude/worktrees/read-only-reviewer-agent

## Head

18ed9812e082d01412eb92fd37af6b164b5bada3

## Step

8 Ship

## Steps

none

## Done

- [x] size
- [x] build — 18ed981
- [x] review
- [x] tests
- [ ] ship

## In flight

none

## Next action

board.py ship read-only-reviewer-agent

## Decisions

- my call: the diff goes in a file in the git dir, because the Lead must not read it and a hook may only pass 10,000 characters
- my call: the hand-over check now looks at the agent's type, or it would ask a read-only reviewer to update a file

## Open findings

Two separate read-only reviews found 17 problems, all fixed here: among them a card could reach QA unreviewed, a report went through shell quotes, a reviewer's reads counted as a loop, and a message without a review counted as one.

## Tests

python3 skills/kanban/board.py selftest archive & a=$!; python3 skills/kanban/board.py selftest git watch moves & b=$!; wait $a && wait $b -> board.py: selftest passed (archive); board.py: selftest passed (git watch moves)

## External state

none

## Notes

A live reviewer started at 7.7k tokens; a card agent starts at about 28k on the same demo.

## Release

Reviews now come from an agent that did not write the code and cannot change it. `openkanban:reviewer` has only Read, Grep and Glob; it gets the branch diff, your words and the Accept items, and replies with findings. `board.py reviewed` puts them on the card for the agent that fixes and ships, and a card cannot move to QA before its review.

## Ledger

none
