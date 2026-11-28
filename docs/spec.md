# claude-kanban v0.1.0: spec

The ask (2026-11-28): turn this Kanban solution into a public plugin with proper versioned GitHub releases, add a per-project `/kanban setup` that installs the latest Superpowers, Spec Kit or BMAD and makes the board follow the chosen framework's steps, optionally add graphify per project for token economy, and keep `.gitignore` in step with the setup.

Facts behind the choices: `docs/research-2026-11-28.md`.

## What ships

A Claude Code plugin, `kanban`, in a repo that is also its own marketplace.

```
.claude-plugin/plugin.json        name "kanban", version "0.1.0" (semver; pins updates until bumped)
.claude-plugin/marketplace.json   name "kanban-plugins", plugins: [{name "kanban", source "./"}]
skills/kanban/SKILL.md            the /kanban skill, made general (no project-specific rules)
skills/kanban/board.py            the board engine (from the original project), plus config/init/gitignore commands
skills/kanban/setup.md            what `/kanban setup` does, step by step
skills/kanban/flows/superpowers.md  steps 3-8 with superpowers (the original project's flow)
skills/kanban/flows/speckit.md      steps 3-8 with GitHub Spec Kit
skills/kanban/flows/bmad.md         steps 3-8 with BMAD Method
skills/kanban/flows/plain.md        steps 3-8 with no framework
hooks/hooks.json                  PreToolUse gate (board.py hook), UserPromptSubmit title
README.md  CHANGELOG.md  LICENSE (MIT)  .gitignore  backlog.md (this repo's own board)
```

Install: `/plugin marketplace add starskrime/claude-kanban`, then `/plugin install kanban@kanban-plugins`.

## Per-project config: `.claude/kanban.json` (committed)

```json
{ "version": 1,
  "framework": "superpowers",          // superpowers | speckit | bmad | none
  "graphify": false,
  "models": { "code": "sonnet", "tests": "haiku", "review": "sonnet", "final_review": "opus", "research": "sonnet" },
  "tests": "",                          // the project's test command, e.g. "npm test"; empty = ask CLAUDE.md
  "release": [],                        // ship steps in words, e.g. ["git push", "npm publish"]; empty = merge + push only
  "release_commands": []                // regexes the pause gate blocks while paused, beyond git push/merge and gh pr merge
}
```

No file means: framework "none", defaults above. `board.py config` prints the merged config as JSON; the skill reads it at step 0.

## `/kanban setup` (my calls)

Interactive (AskUserQuestion), per project, re-runnable:
1. `board.py init`: create `backlog.md` (Board: RUNNING, four columns) if missing; never overwrite.
2. Ask the framework: Superpowers (recommended, uses this board's own configuration), Spec Kit, BMAD, None.
3. Install the latest:
   - Superpowers: `claude plugin install superpowers@claude-plugins-official --scope project` (fallback: tell the user to run `/plugin install superpowers@claude-plugins-official`).
   - Spec Kit: `uv tool install --force specify-cli` then `specify init --here --force --non-interactive --integration claude` (needs uv; on a dirty tree, ask first: `--force` may replace managed files).
   - BMAD: run `npx -y bmad-method@latest install --help`, then install non-interactively with the flags it lists for this directory and Claude Code; if it can only run interactively, tell the user the exact command to run with `!`.
   Each install says what it is doing and shows the version it got.
4. Ask about graphify (token economy, per project): yes → `uv tool install --upgrade graphifyy` (or pipx), `graphify extract . --code-only` with `GRAPHIFY_BACKEND=none`, and a line in CLAUDE.md telling agents to use `graphify query/explain`. Never `graphify claude install`.
5. Ask the test command and the ship steps (offer what it detects: package.json scripts, Makefile, etc.).
6. Write `.claude/kanban.json` and `board.py gitignore` adds the needed lines (idempotent, under a `# claude-kanban` marker): always `.claude/worktrees/`; superpowers `.superpowers/`; graphify `graphify-out/`. Spec Kit's `.specify/`, `specs/` and BMAD's `_bmad*` are committed (not ignored).
7. Print a short summary and "`/kanban backlog add <task>` then `/kanban start`".

## The board follows the framework

SKILL.md keeps what every framework shares: route, intake, pick, gate, scratchpad, WIP 1, pause/resume, blocked, loop. Steps 3-8 say: "read `flows/<framework>.md` and follow it". Each flow maps the framework's own steps onto Size → Spec/plan → Isolate → Build → Review → Ship, and keeps the board's limits (one review per task, at most one fix round, the model table from config, tests only by the tests model).
- superpowers: the original project's flow (brainstorming, writing-plans, worktrees, subagent-driven-development, requesting-code-review, finishing-a-development-branch).
- speckit: `/speckit-specify` (+ `-clarify` answered as "my call"), `-plan`, `-tasks`, `-analyze`, `-implement` in a worktree; spec paths `specs/NNN-*/` linked on the card. Command form (hyphen or dot) is detected from what is installed.
- bmad: list the installed `bmad*` skills/commands; clarify/PRD → architecture → story → dev → code review, using the names present (v6 or v7).
- plain: write a short plan in the scratchpad, build with the code model, one review, ship.

## Versioning

Semver. `plugin.json` version is the single source; CHANGELOG.md (Keep a Changelog) gets an entry per release; git tag `vX.Y.Z` and a GitHub Release with that changelog section. `scripts/release.sh X.Y.Z` bumps plugin.json, checks CHANGELOG has the section, runs `board.py selftest`, commits, tags, pushes, and creates the Release with `gh` (if `gh` is not signed in, it says so and stops after the push).

## Left out of 0.1.0 (my calls)

- The board pane mod (`/kanban-board`, `/kanban-status`): it relies on app-local mod APIs and its own path to board.py; it comes in a later release.
- Plugin `dependencies` on superpowers: frameworks are a per-project choice, so setup installs them; a hard dependency would force superpowers on everyone.
- The original project's own rules (app-store release, device checks, a specific test runner) become config, not code.
