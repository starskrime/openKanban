# Plan: Setup chooses which skills a project uses

Spec: `docs/superpowers/specs/2026-12-27-setup-skill-sets-design.md`. Worktree `.claude/worktrees/setup-chooses-which-skills-a-project-uses`, branch `feat/setup-chooses-which-skills-a-project-uses`. Test first; `python3 skills/kanban/board.py selftest skillsets web board paths groups`.

### Task 1 Find, save and measure (`kanban/skillsets.py`, command `skill-sets`)
- [ ] `tests/test_skillsets.py`, group `skillsets`, with a throwaway config folder and a fake `claude`.
- [ ] `skill_sets(root)`, `save_skill_sets(root, off, keep)`, `starting_context(root, settings)`; share the settings reader with `set_session_model`, the installed-plugin reader with `skills.py`, the ignore writer with `gitignore`.
- [ ] `board.py skill-sets` and `board.py skill-sets set [<id>...] [--keep <tool>]...`; USAGE.

### Task 2 Setup page
- [ ] `/api/setup` lists the sets, `/api/save` takes `skills_off` (before kanban.json is written), `/api/context` measures outside the lock.
- [ ] "Skill sets" checkbox list with locked rows, the context line, the after-Save text and the result summary; not on the board's Configuration page.

### Task 3 Terminal setup and docs
- [ ] `setup.md` 4b (ask) and 6 (write), README.
- [ ] Live check in a throwaway project; page seen at laptop and phone width.
