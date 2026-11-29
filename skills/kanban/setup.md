# /kanban setup

Interactive, per project, safe to run again. Ask with AskUserQuestion; each question has the recommended answer first. Say what you are doing before each install and show the version it got. Run from the project's main checkout. `board.py` below is the board.py path given in SKILL.md's `setup` row (already resolved there, as `python3 "<path>/board.py"`); use that exact command.

0. **Where.** Ask first: "Continue here, or open the setup page in your browser?" Here: follow the steps below. Browser: run `board.py init` (step 1), then `board.py serve --setup` in the background and wait for it to exit (it prints the URL for the user; exit 3 means cancelled: stop; closing the page also ends setup after about 5 minutes, exit 3). Read its last output line, one JSON line with the chosen config (`.claude/kanban.json` is already written, plus `"tools": [...]`). Then do steps 3, 4 and 6 (set-model, gitignore) and 7 in the terminal exactly as written, from those answers, without asking again; the page never runs installers.

1. **Board.** Run `board.py init`. It creates `backlog.md` (`Board: RUNNING`, the four columns) only if missing. If it exits 1, the project already has a `backlog.md` without a `Board:` line: that is not a board, and init changed nothing. Show the user its message (move or rename the file, or add the skeleton by hand) and **stop setup here**. Read `board.py config` to see what is set already; offer those answers as the defaults below.

2. **Framework.** Ask: Superpowers (recommended: the board follows its steps with the board's own limits), GitHub Spec Kit, BMAD Method, or None.

3. **Install the latest of the chosen one.** If it is already installed, update it instead.
   - Superpowers: `claude plugin install superpowers@claude-plugins-official --scope project`. If the `claude` CLI is missing or it fails, tell the user to run `/plugin install superpowers@claude-plugins-official` and then `/reload-plugins`.
   - After any CLI plugin install (even a successful one), tell the user to run `/reload-plugins` (or start a new session) before using it: the running session does not see it until then.
   - Spec Kit (needs `uv`; if absent, tell the user to install it from https://docs.astral.sh/uv/ and stop this step): `uv tool install --force specify-cli`, then `specify version`. Before `specify init`, run `git status --porcelain`: on a dirty tree ask whether to commit first, because `--force` may replace files at its managed paths (it never touches app code). Then `specify init --here --force --non-interactive --integration claude`.
   - BMAD (needs Node 20+): check the latest version with `npm view bmad-method version`. v6: run `npx -y bmad-method@latest install --help`, then install non-interactively with the flags it lists, for this directory and Claude Code. v7 (skills-based): `npx skills add bmad-code-org/BMAD-METHOD/skills/core-tools --skill '*'` and `npx skills add bmad-code-org/BMAD-METHOD/skills/method --skill '*'` (it may ask for the coding tool: Claude Code), then ask the `bmad` skill for "bmad setup" after `/reload-plugins`. If it can only run interactively, give the user the exact command to run with the `!` prefix in this session and wait for them to say it is done.
   - None: nothing to install.
   Afterwards list what the install added (`git status --short`) so the user sees it.

4. **Tools.** Run `board.py tools` (JSON: label, install commands, optional after-step) and ask which to install for this project (multi-select; graphify and ponytail). Graphify defaults to yes (code-only) when `graphify`, `uv` or `pipx` is on PATH. For each chosen tool say what you run, run its `install` commands in order, and show the version. If the CLI is missing or a command fails, give the user the exact command. Tell the user to run `/reload-plugins` after a plugin install (ponytail).
   - graphify also: add to `CLAUDE.md` (create it if missing) a short section: "Find code with `graphify explain \"<Symbol>\"` or `graphify query \"<question>\"`, then read the lines it names; the source is the truth; refresh with `graphify update .`." Run `graphify update .` after each merge to main (the flows' Ship step does it); `graphify hook install` can do it on commits instead (then delete the `.gitattributes` line it adds). Never run `graphify claude install` or `graphify install --project`: they write into the project. Set `"graphify": true` below.

5. **Tests and ship steps.** Ask for the test command and the ship steps, offering what you detect (`package.json` scripts, `Makefile`, `pyproject.toml`, `Cargo.toml`, release scripts). Empty tests means "ask CLAUDE.md"; empty ship steps means merge fast-forward to main and push. Ship steps are words, e.g. `["git push", "npm publish"]`. If a ship step runs a command that must wait while the board is paused, add its regex to `release_commands`.

5b. **Models and optimizer.** Defaults are in `board.py config` `models` (the project's current values when set). Ask one question per role (orchestrator, implement, tests, review, final_review, research, optimizer): model opus / sonnet / haiku / inherit with the default first, and for every role but the orchestrator, mode subagent (default) or native. Offer "Use the defaults" first and skip the per-role questions if chosen. Warn that a native `final_review` is less independent. Then ask whether to turn the prompt optimizer on (default off).

5c. **Approval gates.** Ask which gates make a card stop and wait for the user's Approve on the board (multi-select, default none): `spec` (before the build), `ship` (before merge and release), `dependency` (manifest or lockfile changes), `migration` (migrations or .sql files). Write the chosen ones as `gates`.

5d. **Notifications.** Optional, default all off: terminal bell, desktop message, and a command. Ask which to turn on (multi-select, default none) and write them as `notify`: `{"bell": false, "desktop": false, "command": ""}`. If the user wants a command, take their exact words as `command` and tell them it runs as a shell command on their machine, like the release commands; card text reaches it only as KANBAN_EVENT, KANBAN_TITLE and KANBAN_DETAIL. Never invent a command yourself.

6. **Write `.claude/kanban.json`** (keep other keys if the file exists; `graphify` is true when the user took the graphify default):
```json
{ "version": 1, "framework": "superpowers|speckit|bmad|none", "graphify": false, "prompt_optimizer": false,
  "models": { "orchestrator": { "model": "opus" }, "implement": { "model": "sonnet", "mode": "subagent" },
              "tests": { "model": "haiku", "mode": "subagent" }, "review": { "model": "sonnet", "mode": "subagent" },
              "final_review": { "model": "opus", "mode": "subagent" }, "research": { "model": "sonnet", "mode": "subagent" },
              "optimizer": { "model": "sonnet", "mode": "subagent" } },
  "tests": "", "release": [], "release_commands": [], "gates": [], "notify": { "desktop": false, "bell": false, "command": "" } }
```
   Write the chosen answers (an old string-form file is rewritten in the new form). Then run `board.py set-model <orchestrator model>` (writes `"model"` into `.claude/settings.json`, other keys kept; skip for `inherit`) and tell the user it applies from the next session, or `/model <model>` now. Then `board.py gitignore <framework> [--graphify]` (pass `--graphify` only when graphify was installed). It adds `.claude/worktrees/`, plus `.superpowers/` for Superpowers and `graphify-out/` for graphify, under a `# openKanban` marker. Spec Kit's `.specify/` and `specs/` and BMAD's `_bmad*` are committed, not ignored.

7. **Commit** `.claude/kanban.json`, `.claude/settings.json` (if changed), `.gitignore`, `backlog.md` and the framework's files in one commit "kanban: setup (<framework>)" (only those paths). Print a short summary (framework and version, graphify yes/no, tests, ship steps), that the new board starts RUNNING and `/kanban pause` (or `pause now`) is the switch that blocks subagents and pushes until `/kanban resume`, that `/reload-plugins` is needed if a plugin was installed, and: "`/kanban backlog add <task>`, then `/kanban start`."
