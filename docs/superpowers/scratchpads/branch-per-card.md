# Scratchpad: Feature branch and worktree per card, tested, merged, cleaned up

## Card
user: "And what I just realized, actually each development should be in isolated work tree in a future branch. And the future branch creation also should go by best practices, latest best practices. And when testing done everything, at the end it can say, okay, testing done, and merge it back to master and pick next card and work on it again, isolated. But we need to make sure that isolated work tree will be cleaned. I don't want to have a trash also. So isolated work tree, feature branch, and tester, see how it works, good, working, merge back. So that's also I want to bring it here." (asked 2026-11-28). Size: small. Spec/plan: none (small).

## Prompt
Make every card's development run in an isolated git worktree on a feature branch, and make that flow follow current best practices. Keep today's Isolate, review and Ship steps. Name branches with current best practice (a type prefix such as feat/ or fix/ plus a short kebab-case slug, cut fresh from an up-to-date main). The main branch is main, not master. Before merging, run the full tests and say plainly that testing is done and passed. Then merge to main, push, and pick the next card in a new isolated worktree. Clean up every time: remove the worktree, delete the merged branch locally (and on the remote if it was pushed), run git worktree prune, and check that no leftover worktrees or merged branches remain. Add nothing else. Acceptance: after a card ships, git worktree list shows only the main checkout, no merged feature branch remains, and the next card starts isolated.

## Branch
feat/branch-per-card

## Worktree
.claude/worktrees/branch-per-card

## Head
none yet

## Step
6 Build (small: tests role then one implementer)

## Done
none

## In flight
none

## Next action
Tests role writes failing selftests for `board.py cleanup`.

## Decisions
- my call: what exists already stays (isolate in .claude/worktrees/, final review + tests before ship, merge, remove worktree). This card makes it best-practice and checkable.
- my call: branch naming `feat/<slug>` for new features, `fix/<slug>` for fixes (Conventional-Commit-style prefixes), cut from the up-to-date main: `git fetch` when a remote exists, fast-forward local main, then `git worktree add -b <branch> .claude/worktrees/<slug> main`.
- my call: before merging, the lead states the evidence in one line: "Tests passed: <command> on <sha>" (the tests role's result); no merge without it.
- my call: new `board.py cleanup <branch>`: refuse (exit 1) unless the branch is merged into main (`git merge-base --is-ancestor`); remove its worktree (by `git worktree list --porcelain` lookup); `git branch -d`; if `origin/<branch>` exists, `git push origin --delete <branch>`; `git worktree prune`; then verify: no worktree left for it, no local branch, prints `Clean: <branch> removed; worktrees: main only.` or lists leftovers with exit 1. Optional `--check` only verifies.
- my call: SKILL.md step 5 + 8 and all four flows reference the naming and `board.py cleanup`.
- my call: release v0.6.0 (new command, changed lifecycle).

## Open findings
none

## Tests
command: python3 skills/kanban/board.py selftest

## External state
v0.5.0 released. User's live board on port 62507.

## Notes
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout. No `timeout` binary.

## Release
none yet

## Ledger
none
