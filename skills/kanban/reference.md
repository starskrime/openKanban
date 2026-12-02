# /kanban reference

Read only when a step of SKILL.md points here. `board.py` means `python3 "${CLAUDE_PLUGIN_ROOT}/skills/kanban/board.py"`.

## Route cells
- `setup`: read `${CLAUDE_PLUGIN_ROOT}/skills/kanban/setup.md` and follow it. That file is not templated, so use these resolved values in it: board.py = `python3 "${CLAUDE_PLUGIN_ROOT}/skills/kanban/board.py"`; flows are in `${CLAUDE_PLUGIN_ROOT}/skills/kanban/flows/`. Ask first: "Continue here, or open the setup page in your browser?" It is interactive. Stop when it is done (skip step 0).
- `update`: read `${CLAUDE_PLUGIN_ROOT}/skills/kanban/update.md` and follow it. That file is not templated, so use this resolved value in it: board.py = `python3 "${CLAUDE_PLUGIN_ROOT}/skills/kanban/board.py"`. Stop when done (skip step 0).
- `web`: run `board.py serve` in the background (Bash `run_in_background`), read its first output line (the URL with the token), and tell the user it is open in their browser; it keeps running until `/kanban web stop`. Changes made on the page reach you as "Changed on the web board: ..." in the next prompt or `board.py gate`. Stop (skip step 0).
- `backlog add <task>`: print one line per card: board running: "Added: <title>. The running board will get to it."; board paused or pausing: "Added: <title>. `/kanban resume` to start." Then stop. If this session was already working the board, go back to exactly where it was; the new card waits its turn at the bottom.

## 1. Intake
The user's words are everything after `backlog add`, exactly as typed. Re-read `backlog.md` first, another session may have changed it, then add a card at the bottom of `## Backlog`:

```
- **<short title>** (asked YYYY-MM-DD) — user: "<their words, verbatim>". Size: ?. Phase: intake.
```

Several tasks in one input become several cards, each quoting its own part verbatim (words for all go in each). Commit only that file on main: `git commit -m "backlog.md: card — <title>" -- backlog.md`.

**Prompt optimizer** (only with `prompt_optimizer: true`). After the verbatim card is committed, run the `optimizer` role on each card (subagent described `intake: optimize <title>`, which the hook lets through even when paused; none when the role is `native`, then write it yourself) with the verbatim words, the card's context and the last ~10 `user:` quotes on the board; for an `added follow-up` card (its `Follow-up of:` and `Kind:` fields after `Phase: intake.`) also the shipped story's Card line, Done and Release. Put the result on the card as an indented second line `  Prompt: <one line>` and commit it with the card; the verbatim quote stays the source of truth. Without the optimizer, no `Prompt:` line.

## 2. Pick
`board.py pick` skips cards marked `HOLD: <why>` after `Size:` and cards with `After: <slug>` (or ``After: `<title>` ``) until that card is in `## Shipped`. Outcomes:
- `Doing: ...`, `Ready for review: ...`, `QA: ...` → resume it at its `Phase`, reading its Branch, Spec, Plan and Scratchpad links.
- `Next: ...` → already moved to Doing; start at step 3.
- `Resume: "<title>" (Phase: <phase>)` → an approved or unblocked card: `pick` moved it into Doing, so put it back (Phase `review`: `board.py move <slug> review`; `qa`: `board.py move <slug> qa`) and resume at its Phase; do not size or isolate again; a missing worktree is re-added with `git worktree add <path> <branch>`.
- It refuses (exit 1) → print `board.py status` and stop.

### Card lead
Dispatch one Agent on the `orchestrator` role's model (`board.py config` `models.orchestrator.model`), description `card:<slug>: lead`, with this brief: "You are the card lead for "<title>" (slug `<slug>`, scratchpad `<path>`). Read `${CLAUDE_PLUGIN_ROOT}/skills/kanban/SKILL.md` and work steps 3 to 8 for this card only, from its Phase, as the lead those steps describe: the same gates, roles, scratchpad, checkpoints and the `### Card lead` rules; `board.py` means `python3 "${CLAUDE_PLUGIN_ROOT}/skills/kanban/board.py"`. Every dispatch description of yours starts with `card:<slug>:`. Never run `board.py pick`, never start or touch another card, never ask the user. Stop after ship, after Blocked, or when a gate or hook says the board is paused (save the card per **Pause now** steps 2 to 6 first). Reply in <=10 lines: column and Phase, version if shipped, what it waits on if Blocked, open findings." Then wait for its report; you read nothing else of the card. With N cards in flight, dispatch one card lead per card in one message. A report that says paused: print `board.py status` and stop. A card lead that died without a report: dispatch a fresh one; the scratchpad and Phase carry the card.

## Steps 3 to 8, details
3. **Size.** A card with `Follow-up of: \`<story path>\``: read that story first (Decisions, Done, Evidence, Release); the follow-up is new work, never an edit of the Shipped card. `small` (a few files, no new design; skip step 4) or `project`; write `Size:`. Write the indented `  Accept: <a>; <b>; <c>` line (1-3 checkable statements) as "my call", from the prompt's acceptance check when it has one. Then write the scratchpad's `## Plan` and the live `## Done`, each step naming who does it and why: the fewest agents the risk allows. `board.py gate` checks Ready (sized, an Accept line) before build; fix what it names, also for a card sent back to Doing.
4. **Spec and plan** (a large or unclear card only), linked on the card and committed. Gate: `board.py approval <slug> spec`; exit 1: the card is Blocked ("Waits on you: approve spec"), pick the next card; exit 2: fix the cause and rerun.
5. **Isolate.** Branch `feat/<slug>` (`Kind: feature`) or `fix/<slug>` (`Kind: bug`) from the up-to-date main (`git fetch` when a remote exists, fast-forward), then `git worktree add -b <branch> .claude/worktrees/<slug> main`; write `Branch:` on the card.
6. **Build** as the `## Plan` says: a low-risk small card is 1 implementer (TDD) or the lead for a few-line change. A separate review only on a risk trigger; at most one fix round, each fix checked by the lead. Framework skills are a toolbox used where they help. Run only the test groups the change touches (`board.py selftest <group>`; `list` names them).
7. **Review.** Strike the card and `board.py move <slug> review`; a planned review checks the branch against the card's `Accept:` items; otherwise the lead checks the diff against them. Rebase onto main, `board.py move <slug> qa`. The lead runs targeted tests only; the full suite runs once, in scripts/release.sh; evidence before "green". A finding or red run: `board.py move <slug> doing`.
8. **Ship**, when done, never held for a batch. Run `board.py approval <slug> dependency`, `... migration`, `... ship` (same exit codes as step 4; gates are off unless `gates` in kanban.json lists them). Then, on the rebased branch: `board.py evidence <slug> --tests "<cmd>" --result "<last output line>" [--check "<criterion> :: <proof>"]` with one `--check` per `Accept:` item (writes `## Evidence`; counts, does not verify); fill the scratchpad's `## Release` (the CHANGELOG notes); `board.py retro <slug> --line "<what slowed us, a fact; \"Nothing slowed us.\" is allowed>" [--candidate "<lesson>"]` (0-2 candidates, only from this card's fix waves, blocked waits or surprises; reuse the wording of one `board.py lessons` prints); commit the scratchpad on main (`ship` refuses a dirty main); then `board.py ship <slug>` in its own call (it rebases, retests, merges fast-forward, picks the version, writes CHANGELOG, runs release.sh, runs `board.py archive` to `docs/superpowers/cards/<slug>.md`, which needs the card in QA, and prints `Shipped <slug> as vX.Y.Z`); check that line and the merge on main, then push. Take the card out of QA, add `- **<title>** — vX.Y.Z (YYYY-MM-DD): <what the user gets>. Story: \`docs/superpowers/cards/<slug>.md\`.` at the top of `## Shipped`, run `board.py cleanup <branch>` from the main checkout (it must print Clean), commit, then `board.py notify shipped "<title>" --detail "<version>" --slug <slug>`. With `graphify: true`, run `graphify update .` after the merge.

## Live checklist
`## Done` is a checklist, `- [x] <item> — <commit>` or `- [ ] <item>`; the board reads it from disk. A project card's checklist is the plan's tasks, written at sizing, each as `- [ ] Task <n> <name>` (the board counts only these lines for the task total and `task k of N`); a small card lists build, review, tests and ship. Commit the card and scratchpad on main only at checkpoints: intake, pick, spec+plan (project), build done (before `move review`), review done (before `move qa`) and ship; and before any long wait. The `move` and `approval` commits stay.

## Pause now
Order matters: the switch first, so nothing new starts while you save.

1. `board.py pause now` (it acts on all cards in flight; do steps 2 to 6 for each).
2. A release command already running finishes; a half-done upload can't be resumed. Start no next one.
3. `TaskStop` every subagent of this card. Note each one's task and how far it got. It will not come back: its transcript is not something resume may rely on.
4. Work in the worktree that isn't committed: read `git status`, put any file that may hold a secret in `.git/info/exclude` (name it under In flight), then `git add -A` and commit `wip(kanban): paused — <title>` on the card's branch. Never push or merge that commit. A card with no branch commits its draft spec or plan on main.
5. Complete the card's scratchpad for a reader who has seen nothing of this session, with the ledger copied in. Commit it and the card.
6. `board.py verify`. Fix each gap it names and run it again until it says "Nothing would be lost."
7. Print `board.py status`. Stop.

With nothing in flight, only steps 1 and 7 apply. If this session wasn't working the card, another one may be: when `find <worktree> -mmin -10 -type f` lists files, do only steps 1 and 7; that session saves its own work when the gate or the hook stops it.

Every heading is filled in; write "none" where there is nothing. Facts come from git and command output, not memory.

## Resume
1. `board.py resume`. If it names gaps, find out from git what is true, correct the scratchpad, commit, then `board.py resume --repaired`. Never drop commits or uncommitted work to make a gap go away.
2. Read the card, the scratchpad, and `git log` and `git status` on the branch. Where they disagree, git is right.
3. Worktree gone → make it again from the branch. Ledger gone → restore it from the scratchpad.
4. The tip is the `wip(kanban)` commit → `git reset --soft HEAD~1` in the worktree. The unfinished work is back as it was.
5. Run the scratchpad's last test command again: its result may be stale.
6. Send each in-flight task to a fresh subagent, with that part of the scratchpad in its brief. Then take the next action. The scratchpad stays until the card ships.

## Blocked
A card that waits on the user or on a third party moves to `## Blocked` with what it waits for and the exact action that unblocks it ("Waits on <who>: <action>."). Examples: a deploy only the user can approve, a credential, a review by someone else. Then run `board.py notify blocked "<title>" --detail "<what it waits for>" --slug <slug>` (the approval gates already notify as `gate`), and pick the next card.

## Scratchpad template
Make it from this, with a `## Prompt` section after `## Card` when the card has a `Prompt:`.

```
# Scratchpad: <title>

## Card
<the user's words, verbatim; asked date, Size, spec and plan paths>

## Branch
<branch, or none>

## Worktree
<path, or none>

## Head
<full sha of the branch tip, the WIP commit included, or none>

## Step
<step number and name above; the plan task, e.g. "6 Build, task 3 of 5" (the board rewrites k of N from the ticked `Task <n>` lines in Done)>

## Steps
<only with `steps: true`: framework steps logged by `board.py step`; else none>

## Done
<live checklist: `- [x] <item> — <commit>` finished, `- [ ] <item>` pending>

## In flight
<each stopped subagent: its task, its model, how far it got, the files it had touched; say if the tip is the WIP commit>

## Next action
<exactly one line: the first thing to do on resume>

## Decisions
<each `my call: <decision> — why: <reason>`, and what was tried and dropped>

## Open findings
<review findings not handled yet, with file:line>

## Tests
<last command run, its result, and the commit it ran on>

## External state
<pushed? released? version or tag; anything else outside the repo>

## Notes
<facts found, with file:line; exact values; limits the user set>

## Release
<version, date, commit range `<first>..<last>`; filled at ship, else "none">

## Ledger
<verbatim copy of .superpowers/sdd/<plan>/progress.md: it is git-ignored (superpowers only; else "none"); last heading, always>
```
