# Plan: rename the plugin to openKanban

Spec: `docs/superpowers/specs/2026-12-05-rename-openkanban-design.md`. Worktree `.claude/worktrees/rename-the-plugin-to-openkanban-and-refresh-the-readme`, branch `feat/rename-the-plugin-to-openkanban-and-refresh-the-readme`.

## Task 1 Failing tests
- `test_git_safety.py` check_17: names (`openkanban:card-lead`, `subagent_type: openkanban:card`), manifests, no old names in shipped files, one migration command set in README, update.md and `config.MIGRATE`, README word count.
- `test_archive_steps.py`: brief names `openkanban:card-lead`.
- `test_gates_metrics.py` check_13: `old_install_note()` from a fake installed_plugins.json.
- `test_tokens.py`: session with `/openkanban:kanban`.
Run `board.py selftest git archive gates tokens`: red.

## Task 2 Rename
`sed` over the files in the scratchpad Notes: `kanban:<role>` → `openkanban:<role>`, manifests, `docs/spec.md`; the title-hook regex in `cli.py`.

## Task 3 Migration
`config.py`: `MIGRATE` (the four commands) and `old_install_note()`; `update_check()` returns it first. `update.md` step 1 and 3: new names, the old-install branch.

## Task 4 README and CHANGELOG notes
Rewrite README (under 2,173 words) with the Upgrading section; `## Release` in the scratchpad starts with **Breaking**.

## Task 5 Verify
Targeted groups green; `claude plugin validate .`; throwaway-HOME install shows `openkanban:card`.
