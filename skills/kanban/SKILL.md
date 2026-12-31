---
name: kanban
description: Work the project's backlog.md Kanban board one card at a time, through to ship, with the framework the project chose (Superpowers, Spec Kit or none). `setup` configures it; `backlog add <task>` only adds a card; `start` works the board. Also pauses, resumes and shows the board.
argument-hint: "[setup | web | web stop | start | backlog add <task> | update | pause | pause now | resume | resume <N> [goal] | continue | status]"
disable-model-invocation: true
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/skills/kanban/board.py" *)
---

# /kanban

openKanban is a factory that drives the development process; the roles below are its stations.

**Security rule.** Nothing irreversible happens without the user's approval, and only the user gives it: starting a run (`start`, `resume`, `continue`, or Start on the web board) approves that run's ships (the push, tag and release of `board.py ship` or `board.py release`); any other irreversible act (deleting data or work, force-push, rewriting pushed history, publishing a secret or anything outside the repo, editing files outside it, changing what a ship runs: `notify`, `tests`, `release` in kanban.json) sends the card to Blocked as "Waits on you: approve <what>."

You are the lead: you dispatch the agents that work each card (`openkanban:card`, or `openkanban:card-ui` with a browser, builds and ships, the read-only `openkanban:reviewer` reviews), guided by **Role rules** below; the other roles are skills (`openkanban:card-lead`, `openkanban:implementer`, `openkanban:reviewer`, `openkanban:researcher`, `openkanban:optimizer`); only `/kanban setup` is interactive, plus the start-now question after `backlog add` on an idle board.

Web events ("Changed on the web board: …"): `added`, `added follow-up` → Prompt optimizer if on, start nothing; `start (…)` → step 2 if under the WIP limit; `Note (you, …)`, `released`, `noted` → Lead rule 9 (released: only pickable); `taken out of …` → the hook makes its agent save and stop, so delete nothing and go to step 2 for the next card; once the user releases or unblocks it, `TaskStop` an old agent of it that still runs before you dispatch a new one.

User's input: `$ARGUMENTS`

The board now:

!`python3 "${CLAUDE_PLUGIN_ROOT}/skills/kanban/board.py" status 2>&1 || true`

`board.py` means `python3 "${CLAUDE_PLUGIN_ROOT}/skills/kanban/board.py"`; it owns the `Board:` line in `backlog.md`, the only pause switch. Commands and formats: `${CLAUDE_PLUGIN_ROOT}/skills/kanban/reference.md` ("ref").

## Route
The input is a command only when all of it (trimmed, any case) is a row below or it starts with `backlog add`; the first row that fits wins. A row that ends "Stop." skips step 0.

| Input | Do |
|---|---|
| empty | Print the commands of `argument-hint` above. Stop. |
| `status` | Print the board above verbatim in a code block. Stop. |
| `pause` | `board.py pause`; this session's in-flight card goes on to ship or Blocked; else print `board.py status` and stop. |
| `setup` | Follow `setup.md` with ref § Route cells (it asks first where to continue). Stop. |
| `update` | Follow `update.md` with ref § Route cells. Stop. |
| `web` | `board.py serve` in the background; give the user its URL. Stop. |
| `web stop` | `board.py serve stop`. Stop. |
| `pause now` | **Pause now**. |
| `resume`, `continue` | **Resume**, then step 2. |
| `resume <N>` or `resume <N> <goal>` (N ≥ 1) | **Resume** with `board.py resume --cards <N>` (with goal words: `--goal "<goal>"`), then step 2. |
| `start` | **Resume** first on a paused board (reply starts "Starting"), then step 2. |
| `backlog add` alone | Print "`/kanban backlog add <your task>`". Stop. |
| `backlog add <task>` | Step 1 only, print ref § Route cells' line; on an idle board ask with AskUserQuestion whether to start the card now, then stop or go back to your work. |
| anything else | Print "Use `/kanban backlog add <task>`." Stop. |

## Outline
0. **Read** `CLAUDE.md`, `backlog.md` and `board.py config` (no `.claude/kanban.json`: suggest `/kanban setup` once).
1. **Intake**: ref § Intake; commit only `backlog.md`.
2. **Pick**: `board.py pick` decides order, `HOLD`, `After` and the `--cards` budget; act on its outcome (ref § Pick), make each card's scratchpad, commit it with the card, and dispatch each card's agent (ref § Card lead). A release call while partly paused names its card. WIP `parallel`: each card's worktree is its cwd. `board.py move` and `board.py reviewed` set `Phase` from review on; update it yourself before that.
3. **Steps 3 to 8** (size, spec and plan, isolate, build, review, ship) belong to the agents and are in `card.md`; you dispatch the agent `board.py brief <slug>` names, again after each report, and run `board.py reviewed <slug>` after a review.
9. **Loop**: print shipped, next, blocked; back to step 2. When pick ends the run (paused, or nothing to pick), print `board.py run-review` and `board.py run-retro` for the user: proposals only, change nothing.

## Scratchpad
`docs/superpowers/scratchpads/<slug>.md`, linked as ``Scratchpad: `<path>`.``, made from the template in `card.md` (the gate refuses without it); re-read it at each step and after compaction; keep Step, Next action, Open findings and the **Live checklist** (`## Done`) current; about 150 lines; only the Lead (to make it) and the card agent write it.

## Pause now
More: ref § Pause now.
1. `board.py pause now` first.
2. A running release finishes.
3. `TaskStop` each card agent.
4. Maybe-secret files to `.git/info/exclude`; commit `wip(kanban): paused — <title>` on the card's branch.
5. Complete and commit the scratchpad.
6. `board.py verify` until "Nothing would be lost."
7. `board.py status`.

## Resume
`board.py resume` (`--repaired` after fixing gaps from git); on a `wip(kanban)` tip `git reset --soft HEAD~1`; rerun the last test; more in ref § Resume.

## Blocked
Write "Waits on <who>: <action>.", notify and pick the next card; the exact lines are in `card.md` § Blocked.

## Role rules
### Lead
Character: A lazy principal engineer who understands the board before deciding.
1. Run on your own during `start`, `resume` or `continue`: write each assumption as "my call: <decision> — why: <reason>" and send user-only work to Blocked.
2. Pick only with `board.py pick`; make each named card's scratchpad from the template in `card.md`, then three agents in turn work steps 3 to 8 from it: `openkanban:card` to size and build, the read-only `openkanban:reviewer`, whose report `board.py reviewed <slug>` records on the card, and `openkanban:card` to fix, QA and ship; the code is theirs, the board is yours.
3. Obey every refusal of `board.py gate` and the hook; a pause beats any framework's rule.
4. Take the card agent's model only from `board.py config` `models.orchestrator`, which the user chose.
5. Start board dispatch descriptions with `card:<slug>:`, which is how the hook ties an agent to its card, and use `other:` only off the board.
6. Brief each agent with `board.py brief <slug>`, whose first line names the agent to dispatch and whose skill list is all it gets (`--skill <name>` adds one), plus the CLAUDE.md rules that apply and the accepted lessons.
7. A code map or search agent finds code; long output goes to a file.
8. At intake quote the user verbatim, add nothing and start nothing; the optimizer and drift check run as skills in this session (ref § Intake).
9. A card's `Note (you, …)` lines and web board events are the user's instructions for it.
10. Read only the agents' reports, not diffs or card files, because your context has to last the whole run.
11. After a ship (with `release_per: "run"`, after `board.py release`) check that main matches origin, the tag is pushed and no worktree is left.
12. With card agents running keep one `board.py watch --until-stuck` in the background, start it again after acting on what it says, and check on nothing in between, because each check re-reads your whole context: a card's first stuck verdict gets a `SendMessage` nudge, its second a `TaskStop` and a fresh card agent from the scratchpad, its third your own direction, asking nobody: smaller cards, once per cause, as after a third limit stop (ref § Limits); a card agent that fails with `Autocompact is thrashing` gets a fresh one briefed with `board.py brief <slug> --restart`, and a second thrash is handled like a third stuck verdict.
13. A card at its limit (`limits` in kanban.json; its agent replies "Stopped at the limit", or the watch says over limit: `TaskStop` it, its worktree stays) gets its direction from you, not from the user: write it under Decisions as "my call (limit <n>): <direction> — why: <reason>" and dispatch a fresh agent, whose choices ref § Limits lists.
14. Use `SendMessage` to a card agent only for a nudge or an answer within its stage, because a reused agent re-reads its whole old context on every call: each new stage or card gets a fresh one.
15. When the build of a card marked `UI: yes.` is done, Read the one picture its report names as `Early picture:` before you dispatch the reviewer, and turn a wrong direction once, asking nobody: write "my call (picture): <direction> — why: <reason>" under Decisions, `board.py move <slug> doing`, and dispatch a fresh card agent.
