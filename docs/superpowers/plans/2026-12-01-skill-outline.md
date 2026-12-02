# Plan: Cut SKILL.md to a short outline around the role rules

Spec: `docs/superpowers/specs/2026-12-01-skill-outline-design.md`. Branch `feat/skill-outline`, worktree `.claude/worktrees/skill-outline`.

## Task 1 reference.md
Create `skills/kanban/reference.md` with sections: Intake (card format, commit command, optimizer brief), Pick outcomes, Card-lead brief (verbatim, `card:<slug>: lead`), Steps 3 to 8 commands (Accept line, approval, isolate, move, evidence, retro, ship, Shipped line, cleanup, notify, graphify update), Pause now (full 7 steps + the nothing-in-flight / other-session paragraph), Resume (full 6 steps), Scratchpad template (every heading). Move text from today's SKILL.md; do not reword commands.

## Task 2 SKILL.md outline
Rewrite SKILL.md per spec Design 1-5: intro, `## Route` table (all 14 rows), `## Outline` steps 0-9 (numbers kept), `## Scratchpad`, `## Pause now`, `## Resume`, `## Blocked`, `## Role rules` unchanged. Enforced rules as one-line pointers. 1,500-2,000 words (`wc -w`).

## Task 3 selftest
In `skills/kanban/tests/test_git_safety.py` docs block: assert SKILL.md word count in 1500..2000; reference.md has every `base.HEADINGS` heading as `## <h>` and `card:<slug>: lead`. Check it fails on a 2,001-word file. Run `board.py selftest git`.

## Task 4 final review (final_review, opus)
38-row map, every route row runnable from the outline + reference.md, word count, role counts.
