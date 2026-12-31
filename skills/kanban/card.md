# Working one card (steps 3 to 8)

For the card agent; the Lead reads only § Scratchpad template. `board.py` means `python3 "${CLAUDE_PLUGIN_ROOT}/skills/kanban/board.py"`. Do these steps with `flows/<framework>.md` beside this file (`plain.md` for `none`); a skill or /command named there is a file your brief lists: Read it and follow it. Each step starts with `board.py gate <slug>`; obey it and the hook.

3. **Size**: a Follow-up card first reads its `Follow-up of:` story (it is new work; the Shipped card stays). Write `Size:`, the line `  Accept: <a>; <b>; <c>` (1-3 checkable items), judged against the board's `Goal:` and `Run goal:` lines when present, and `## Plan`; the gate checks Ready.
   - Good, each item is something a person can try: `  Accept: the Export button on /orders downloads a CSV of the rows now shown; an empty table downloads only the header row`
   - Weak, nobody can try it: `  Accept: export works; tests pass`
4. **Spec and plan** (project cards): `board.py approval <slug> spec`.
5. **Isolate**: from up-to-date main, `git worktree add -b <branch> .claude/worktrees/<slug> main` (instead of `main` the branch the card's words tell you to build on, then rebase on main); `board.py move` writes the card's `Branch:` from the scratchpad's `## Branch`.
6. **Build**: as the plan says. Done lines are `- [x] <item> — <commit>` or `- [ ] <item>`; a project card's tasks go in with `board.py task <slug> "<name>"` and are ticked with `board.py task <slug> <n> done <commit>`, which the board counts. `<slug>.json` beside the scratchpad holds phase, tasks and proofs; `board.py` writes it, so leave it alone.
   On a card marked `UI: yes.`, once the first version works, take one picture of its main screen, save it outside the repo, and put `Early picture: <path>` (or `none: <why>`) in the scratchpad's Notes and in your report: the Lead looks at it and may turn the direction once.
7. **Review**: rebase, then `board.py move <slug> review`, which ends the build agent; the Lead has the branch reviewed and runs `board.py reviewed <slug>`. The next card agent fixes the real findings and runs `board.py move <slug> qa`, refused before a review; a red run: `board.py move <slug> doing`. Then QA:
   - `board.py evidence <slug> --tests "<cmd>" --result "<last output line>" --check "<Accept item> :: <proof>"`, one `--check` per Accept item, in its exact words; the proof says what you saw when you used it ("tests pass" is refused). No browser tool for a UI item: when the card has no `UI: yes.`, add it after its `Size:`, commit and reply "Phase done: qa", and the Lead sends an agent with a browser; with it, say so in the proof and name what you checked instead.
8. **Ship**:
   - Approvals: `board.py approval <slug> dependency|migration|ship`.
   - `## Release` in the scratchpad, then `board.py retro <slug> --line "<fact>" [--candidate "<lesson>"]` (0-2 candidates; reuse a `board.py lessons` wording).
   - Commit the scratchpad on main, then `board.py ship <slug>` in its own call. It rebases, retests, merges, versions, runs release.sh (none set up: runs the config tests, tags `v<version>` and pushes main and the tag to origin) and `board.py archive`, writes the card's Shipped entry from `## Release` and pushes the archive commit, and refuses what it must.
   - After `Shipped <slug> as vX.Y.Z` (or `Merged <slug> for vX.Y.Z`, which the Lead releases at the end of the run): check the merge on main and the card's Shipped entry, run `board.py cleanup <branch>` from the main checkout (must print Clean), commit, `board.py notify shipped "<title>" --detail "<version>" --slug <slug>`; with `graphify: true` also `graphify update .`.

Commit the scratchpad on main only after spec and plan, before ship and before any long wait; `board.py move` commits it with the card.

## UI checks
- `limits.ui_minutes` in kanban.json (default 5, `0` is no limit) is for the whole card: looking, filming and measuring, every feature, device and repeat; building the app does not count, so build in a command of its own: one that builds and looks is not counted, only refused once the minutes are used up.
- The hook counts browser tools, opened pictures, screenshot and simulator commands (`simctl io`, `launch`, `openurl`), and code that runs them: a script outside the repo, one the same command has just written, a here-document, `-c` or `-e` text. It cannot see a script in the background or a check inside the project's own scripts or tests: count those yourself. It refuses the next look, so one long script can run over.
- Used up: stop looking and go on. In `board.py evidence` the proof of what you did not see is "Not proven: <what>, the UI minutes were used up", and `## Release` names it too.
- What you saw broken is not "not proven": fix it and show that with a test, or take it out of this card and add it with `board.py add`.

## Save for a pause
When a gate or the hook says the board is paused, or the card is at its limit (then `wip(kanban): limit — <title>`, and reply as the hook says), or the hook says it left flight (then `wip(kanban): taken out — <title>`): put maybe-secret files in `.git/info/exclude` and name them under In flight; commit `wip(kanban): paused — <title>` on the card's branch (no branch yet: commit the draft spec and plan on main); complete and commit the scratchpad; run `board.py verify` until "Nothing would be lost." (a card that left flight: check instead that `git status` is clean in its worktree and for its scratchpad); reply that you paused.

## Blocked
Write "Waits on <who>: <action>." on the card, move it to Blocked and run `board.py notify blocked "<title>" --detail "<what it waits for>" --slug <slug>` (approval gates already notify as `gate`). Examples: a deploy only the user can approve, a credential, a review by someone else.

## Scratchpad template
Make it from this, with a `## Prompt` section after `## Card` when the card has a `Prompt:`. Every heading is filled in; write "none" where there is nothing. Facts come from git and command output, not memory.

A good middle of one, which a fresh agent can go on from without asking:

```
## Step
6 Build, task 2 of 3

## Done
- [x] Task 1 CSV writer — 4f2c1aa
- [ ] Task 2 Export button on /orders
- [ ] Task 3 empty table

## Next action
In web/orders.js, make the button call /orders.csv with the current filter; test_orders.py::test_filter is red until then.

## Decisions
- my call: comma, not semicolon, as separator — why: the user's sample file uses commas
```

The template:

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
<each stopped card agent: its phase, how far it got, the files it had touched; say if the tip is the WIP commit>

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
