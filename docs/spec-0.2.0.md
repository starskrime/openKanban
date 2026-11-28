# claude-kanban v0.2.0: spec

The four Backlog cards of 2026-11-28, shipped together as v0.2.0. Every choice not in the cards is marked "my call".

## 1. Models per role, native or subagent

`.claude/kanban.json` `models` changes from role → model name to role → `{ "model", "mode" }`:

```json
"models": {
  "orchestrator":  { "model": "opus" },
  "implement":     { "model": "sonnet", "mode": "subagent" },
  "tests":         { "model": "haiku",  "mode": "subagent" },
  "review":        { "model": "sonnet", "mode": "subagent" },
  "final_review":  { "model": "opus",   "mode": "subagent" },
  "research":      { "model": "sonnet", "mode": "subagent" },
  "optimizer":     { "model": "sonnet", "mode": "subagent" }
}
```

- These are the defaults (my call: today's proven split). `model` is `opus`, `sonnet`, `haiku` or `inherit`.
- `mode: native` means the lead does that role itself in its own context; `subagent` means a fresh Agent with that `model`. A native final review is allowed but setup warns it is less independent.
- `orchestrator` is the session model. The skill cannot switch it mid-session. Setup writes it as `"model"` in the project's `.claude/settings.json` (merged, never overwriting other keys) and says it takes effect in the next session (or `/model` now).
- The old string form (`"code": "sonnet"`) still loads: board.py maps `code` → `implement` with `mode: subagent` (backwards compatible).
- SKILL.md and every flow read roles from `board.py config`, never hard-coded names.
- Setup asks the question per role with the default preselected, plus a one-click "use the defaults".

## 2. Setup page in the browser

- `/kanban setup` asks first: "Continue here, or open the setup page in your browser?"
- Browser: `board.py serve --setup` (Python stdlib `http.server`, no dependencies, bound to 127.0.0.1 on a free port, random token in the URL, my call) prints the URL, opens it with `webbrowser`, and blocks.
- The page (one self-contained HTML file, `skills/kanban/web/setup.html`, no CDN) has: framework (Superpowers recommended / Spec Kit / BMAD / None), the role table from §1, tools to install (graphify, ponytail; list kept in a `TOOLS` table in board.py so more can be added), prompt optimizer on/off, test command, ship steps. It is prefilled from the current config.
- Submit POSTs JSON; the server validates it, writes `.claude/kanban.json`, prints the chosen config as one JSON line and exits 0. Cancel exits 3.
- The skill runs the serve command in the background and waits for it; then it does the installs (same as the terminal path) and the gitignore step. Installing stays in the terminal, where the user sees every command (my call: a web page never runs installers).
- Ponytail install: `claude plugin marketplace add DietrichGebert/ponytail` then `claude plugin install ponytail@ponytail --scope project`, then `/reload-plugins`.

## 3. Live board in the browser

- `/kanban web` (new route row) runs `board.py serve` in the background and opens the page; it keeps running until the user stops it (`/kanban web stop` kills it via a pid file in `.claude/`).
- `skills/kanban/web/board.html`: the four columns, each card's title, phase, size, asked date, and its scratchpad step for Doing. It polls `GET /api/board` (board.py's existing JSON) every 2 s (my call: polling, not websockets; nothing to install).
- Each card in Backlog and Blocked has a column drop-down (Backlog, Blocked, plus "top of Backlog"). `POST /api/move` asks board.py to move the card in `backlog.md` and commit `backlog.md: <title> moved to <column> (web)`.
- Rules (my call): the Doing card and Shipped are read-only on the page; a card only enters Doing through `/kanban start` (WIP 1). The page also has Pause / Pause now / Resume buttons that call the same functions as `board.py pause|resume`.
- Claude learns of changes two ways: backlog.md is re-read at every pick and gate anyway; and each web change is appended to `.claude/kanban-events.jsonl`, which the UserPromptSubmit hook (and `board.py gate`) prints as "Changed on the web board: …" once, then marks read.
- Security (my call): 127.0.0.1 only, the token is required on every request, POST bodies are size-capped, card titles are HTML-escaped.

## 4. Prompt optimizer

- `prompt_optimizer: false` by default in config; setup and the setup page can turn it on.
- When on, intake (`backlog add`) still writes the user's words verbatim, then dispatches the `optimizer` role (default Sonnet subagent) to rewrite them as a clear task prompt: goal, scope, constraints, acceptance check. It follows prompting best practices and the user's own style (it reads the last ~10 verbatim quotes on the board for tone and vocabulary). It adds nothing the user did not ask for and keeps every constraint.
- The card keeps both: the verbatim quote stays as the source of truth; the optimized prompt goes into the card's scratchpad under a new `## Prompt` heading when the card is picked, and on the card as `Prompt: <one line>`, with no double quotes (board.py's card parser must keep working; selftest covers it).
- Every later step (sizing, spec, briefs) works from the optimized prompt and checks it against the verbatim words (drift check).

## Release

v0.2.0: CHANGELOG `[0.2.0]` section, `scripts/release.sh 0.2.0`. The four cards move to Shipped in this repo's backlog.md.
