# Plan: simplify agents and skills

Spec: `docs/superpowers/specs/2026-12-01-simplify-agents-design.md`. Worktree `.claude/worktrees/simplify-agents`, branch `feat/simplify-agents`. One commit per task.

## Task 1 Role rules in SKILL.md + selftest
- Add `## Role rules` to `skills/kanban/SKILL.md` (after `## Roles`) with the seven role texts from the spec, copied as written.
- Test first: in `skills/kanban/tests/test_git_safety.py`, next to the "docs:" check (~line 494), parse `## Role rules`: the 7 `###` headings exist; each has exactly one `Character:` line counting 1 sentence; its numbered items count 1 to 20 sentences (strip `` `code` `` spans; count `[.!?]` followed by whitespace or end of line).
- Check: `python3 skills/kanban/board.py selftest git`.

## Task 2 Simplify SKILL.md around the role rules
- Remove `## Never` (its rules are Lead rules 4 to 9 and 12). Card-lead brief: "the same gates, roles, scratchpad, checkpoints and Never rules" becomes "... and the `### Card lead` rules".
- Cut explanation a strong model does not need; shorten rules board.py or the hook enforce to pointers. Keep every row of the spec's inventory reachable; keep headings `Pause now`, `Scratchpad`, `Resume`, `Blocked`, the bold `Live checklist`, the scratchpad template, the Route table and every command.
- Steps 3 to 8 become the one common procedure (the flows point here).
- Check: `wc -w`, `selftest git`.

## Task 3 Slim the four flows
- `skills/kanban/flows/{superpowers,speckit,bmad,plain}.md`: keep the framework's own tools and limits per step (skills to invoke, Spec Kit isolate-before-specify and never touching the main checkout, BMAD names v6/v7, superpowers' review limits); everything common says "as SKILL.md step N".
- Each flow still names `board.py move`, `board.py retro` and `board.py archive`.
- Check: `selftest git`.

## Task 4 Trim setup.md and update.md
- Wording only; every user-safety step stays (inventory rows 29, 30).

## Then
- final_review (opus): whole branch vs spec, inventory mapping row by row, sentence counts, nothing the user did not ask for.
- QA: `board.py selftest git` (and `board`, `parallel` if touched) on the rebased tip; ship.
