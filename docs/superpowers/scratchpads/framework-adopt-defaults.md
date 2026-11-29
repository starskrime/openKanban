# Scratchpad: we need to make sure if user select

## Card
user: "we need to make sure if user select other framework like speckit or bmad the board will adopt to that steps. also we need to make graphify by default and superpowers by default" (asked 2026-11-28). Size: small. No spec or plan (small).

## Prompt
With speckit or bmad selected, make the board follow that framework's own steps (Phase values on cards, the web board's step names, the card details modal, gate and flow checks), and make superpowers and graphify the defaults in setup.md, the setup page and the board.py DEFAULTS. Leave a saved project choice alone. Turn graphify on by default only where it is installed or installable, code-only. Done when a speckit card and a bmad card show their own steps on the web board, and a fresh setup shows both defaults.

## Steps

- 1 using-git-worktrees — 2026-11-29T09:42:02 — worktree .claude/worktrees/framework-adopt-defaults on feat/framework-adopt-defaults from main 301f85d
- 2 test-driven-development — 2026-11-29T09:45:39 — b004cee: red (pane dict had no next_step) -> green selftest passed (implementer report)
- 3 tests — 2026-11-29T09:46:57 — selftest; node --check; plugin validate; plugin test -> selftest passed, node --check ok, validate passed, plugin test 22 pass 0 fail on b004cee

## Branch
feat/framework-adopt-defaults

## Worktree
.claude/worktrees/framework-adopt-defaults

## Head
none

## Step
7 Review

## Done
- speckit/bmad step proof selftests, Doing chip next_step (pane_data + board.js), /api/setup graphify_available + setup.js fresh default, setup.md graphify default — b004cee — why: card

## In flight
final review (opus) of main..b004cee

## Next action
On the final review: log requesting-code-review, receiving-code-review fix wave.

## Decisions
- my call: Size small — research found v0.23.0 already adapts steps per framework (board.py:1201-1229 STEPS, gate :1358, ship :1388, brief :1395, /api/card :1996, modal board.js:1020-1054); left: proof for speckit/bmad, graphify default, DEFAULTS.
- my call (drift, verbatim wins): drop the prompt's "handle a framework switch on a card already in progress" — the user did not ask for it. Drop "Phase values per framework" as new design; Phase stays free text.
- my call: "board will adopt to that steps" = prove it: selftest that a speckit card and a bmad card get their own steps_expected from /api/card, gate names their own next step, and the modal lists them (board.js stepsBlock).
- my call: Doing chip on the web board shows the card's next expected step name (framework's own word) next to Phase, so the board itself (not only the modal) shows the framework's steps.
- my call: superpowers default is already in setup.js:78 and setup.md:9; keep DEFAULTS framework "none" for projects with no kanban.json (leave a saved/legacy choice alone) but make a fresh setup preselect superpowers (already) and graphify.
- my call: graphify default on in a fresh setup when graphify is on PATH, or uv or pipx is (installable); /api/setup gains graphify_available; setup.md template and step 4 say graphify is on by default (code-only). A saved config is never changed.

## Open findings
none

## Tests
selftest; node --check; plugin validate; plugin test -> green, 22/0 on b004cee (tests role)

## External state
none

## Notes
- Defaults: board.py:79 DEFAULTS; setup.md:9 (superpowers recommended), :19-20 graphify ask, :32 template graphify false; setup.js:78 fresh selects superpowers, :94 graphify checked only if c.graphify; /api/setup board.py:3222-3226; which('graphify') as at :3154; TOOLS graphify :93-96.
- board.py:79 DEFAULTS framework "none", graphify False. v0.23.0 added per-framework step tables, board.py brief/step, flows/*.md.

## Release
none

## Ledger
none
