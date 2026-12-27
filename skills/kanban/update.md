# /kanban update

Updates the plugin, then this project's framework and tools. Run from the project's main checkout. `board.py` below is the command given in reference.md § Route cells. Show old -> new versions. If a command fails or the `claude` CLI is missing, give the user the exact command instead.

1. **Plugin.** Note the installed version and scope: `claude plugin list --json` (the entry `openkanban@openkanban`: `version`, `scope`). If it lists `kanban@kanban-plugins` (the name before v0.50.0), do not update it: print these commands for the user to run in a terminal (add `-s <its scope>` to the uninstall when its scope is not `user`), then `/reload-plugins`, and skip the rest of this step:
   ```
   claude plugin uninstall kanban@kanban-plugins
   claude plugin marketplace remove kanban-plugins
   claude plugin marketplace add starskrime/openKanban
   claude plugin install openkanban@openkanban
   ```
   Otherwise run `claude plugin marketplace update openkanban` and `claude plugin update openkanban@openkanban -s <scope> -y`; read the version again and print `old -> new` (or "already latest"). No `claude` CLI: tell the user to run `/plugin`, open Marketplaces, update `openkanban`, then update the `openkanban` plugin.

2. **Framework and tools.** `board.py config` gives the project's `framework` and `graphify`; `claude plugin list --json` shows whether ponytail is installed here. `board.py updates` is the table of commands (JSON: `run`, `ask`, `after`, `note`). For each of these that applies (the framework, graphify if true, ponytail if installed), run its `run` commands in order and show the version. Superpowers and ponytail are installed at project scope by setup, so their commands carry `-s project`; if `claude plugin list --json` shows another scope for one, use that scope instead. For an `ask` command (Spec Kit's `specify init`): warn it may rewrite files at Spec Kit's managed paths, run `git status --porcelain` first, and run it only if the user says yes. BMAD has no fixed command: use its `note` for the version the project has, and run it only after asking.

3. **Automatic updates, offered once.** If `board.py config` has no `auto_update_offered: true`, explain: third-party marketplaces do not auto-update by default; the user can turn it on in `/plugin` > Marketplaces > `openkanban` > enable auto-update, or set `"autoUpdate": true` on `openkanban` in `extraKnownMarketplaces` in their settings. Ask whether they want it on (do not edit their settings yourself; give the steps). Either way set `"auto_update_offered": true` in `.claude/kanban.json` (keep other keys) so it is not asked again.

4. **Gitignore.** Run `board.py gitignore <framework> [--graphify]` (values from `board.py config`; it is idempotent) so an older project gets the newer lines; if `.gitignore` changed, commit it alone. If `CLAUDE.md` holds `<!-- openKanban -->`, run `board.py claude-md` too (it updates an older rule in place) and commit a change alone.

5. **End.** Tell the user to run `/reload-plugins` (or start a new session): the running session does not see updated plugins until then.
