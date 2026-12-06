# Scratchpad: Parallel ship on an unclean main, and pausing read as paused

## Card line

- **Parallel ship on an unclean main, and pausing read as paused** (asked 2026-12-06) — user: "yes add both (ship refuses on a main left unclean by another card's scratchpad or a web Configuration save; card agents read Board: pausing as paused)". Size: small. Branch: `fix/parallel-ship-on-an-unclean-main-and-pausing-read-as-paused`. Phase: intake. Scratchpad: `docs/superpowers/scratchpads/parallel-ship-on-an-unclean-main-and-pausing-read-as-paused.md`.
  Accept: a test ship with another card's dirty scratchpad and a dirty .claude/kanban.json succeeds and keeps both changes; ship still refuses any other uncommitted change and leaves it untouched; card-lead rules say Board: pausing means finish this card
  Prompt: Fix two problems seen on 2026-12-05 and 06: (1) board.py ship refuses with main must be checked out and clean when the only uncommitted changes on main are another in-flight card's scratchpad (written on disk between checkpoints) or the user's web Configuration save to .claude/kanban.json; ship should commit or set aside just those known paths safely, never touching any other uncommitted change, so a parallel ship goes through; (2) a card agent read Board: pausing as paused and stopped mid-build; make pausing unambiguous (one line in skills/card-lead/SKILL.md and, if the gate or hook text misleads, in that text) so a card in flight finishes on a pausing board and only paused or a gate refusal stops it; done when a test ship with another card's dirty scratchpad and a dirty kanban.json succeeds without losing either change, and the card-lead rules say pausing means finish this card.

## Card

user: "yes add both (ship refuses on a main left unclean by another card's scratchpad or a web Configuration save; card agents read Board: pausing as paused)" Asked 2026-12-05. Size: small. Spec and plan: none (small).

## Prompt

Fix two problems seen on 2026-12-05 and 06: (1) board.py ship refuses with main must be checked out and clean when the only uncommitted changes on main are another in-flight card's scratchpad (written on disk between checkpoints) or the user's web Configuration save to .claude/kanban.json; ship should commit or set aside just those known paths safely, never touching any other uncommitted change, so a parallel ship goes through; (2) a card agent read Board: pausing as paused and stopped mid-build; make pausing unambiguous (one line in skills/card-lead/SKILL.md and, if the gate or hook text misleads, in that text) so a card in flight finishes on a pausing board and only paused or a gate refusal stops it; done when a test ship with another card's dirty scratchpad and a dirty kanban.json succeeds without losing either change, and the card-lead rules say pausing means finish this card.

## Steps

none

## Done

- [x] size
- [x] build
- [x] review
- [x] tests
- [ ] ship

## Decisions

- Accept (my call): a test ship with another card's dirty scratchpad and a dirty .claude/kanban.json succeeds and keeps both changes; ship still refuses any other uncommitted change and leaves it untouched; card-lead rules say Board: pausing means finish this card.
- Unclean main: ship commits only the known paths (.claude/kanban.json and other in-flight cards' scratchpads) with a pathspec commit before the rebase. Safe because: committing keeps every byte in git (no stash/pop window where a concurrent write could be lost); any other dirty path, or a delete/rename/conflict status, keeps the old refusal and touches nothing; the pathspec commit cannot pick up other staged changes; it matches the Lead's manual fix 53ecd68.
- Pausing: gate says it in its Go on line; card-lead rule 3 says pausing means finish this card.

## Open findings

- Review (diff main...b58615d): approve, no findings. Checked: only plain adds/edits of known paths are committed (quoted, D/R/C/U refused); pathspec commit takes nothing else staged; own scratchpad is not known so stays a refusal; gate note only shows with no refusal; refusal text substring kept for other tests.
- Final review: pass, no findings. Both asks done, nothing extra; test proves each Accept item; no guard removed (clean-main refusal kept for any other path); other pausing texts (kanban SKILL.md, reference, hooks) do not say stop.

## Tests

- b58615d: `board.py selftest parallel` -> selftest passed (parallel); `selftest gates` -> passed.
- Files: skills/kanban/kanban/ship.py (_commit_known_dirt), cli.py (gate Go on line on pausing), skills/card-lead/SKILL.md rule 3, tests/test_parallel.py.

## External state

none

## Notes

- Seen 2026-12-05: ship of Web board: a card in Doing refused (main must be checked out and clean) with .claude/kanban.json (user's web Configuration save) and the Detect stuck card agents scratchpad uncommitted on main; the Lead committed both by hand (53ecd68).
- Seen 2026-12-05: the Detect stuck card agents card agent read Board: pausing (after in-flight cards, incl. itself) as paused, saved a wip commit and stopped mid-build although board.py gate said Go on; its retro logged it as a lesson candidate. Find what text misled it (card-lead SKILL.md, the hook or gate text, ref § Pause now).
- Ship code: skills/kanban/kanban/ship.py (_ship clean-main check); v0.53.0 added _shipped_entry and pushing main.
- The user started this card from the CLI ask on 2026-12-06.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest parallel` -> board.py: selftest passed (parallel) (on 09071ee)
- Diff: 4 files changed, 45 insertions(+), 4 deletions(-)
- Commits: 09071ee fix: ship commits known dirt on main; pausing means finish this card
- Open findings: - Review (diff main...b58615d): approve, no findings. Checked: only plain adds/edits of known paths are committed (quoted, D/R/C/U refused); pathspec commit takes nothing else staged; own scratchpad is not known so stays a refusal; gate note only shows with no refusal; refusal text substring kept for other tests. - Final review: pass, no findings. Both asks done, nothing extra; test proves each Accept item; no guard removed (clean-main refusal kept for any other path); other pausing texts (kanban SKILL.md, reference, hooks) do not say stop.
- Note: branch not rebased on main
- [x] a ship with another card's dirty scratchpad and a dirty .claude/kanban.json succeeds and keeps both changes — test_parallel ship case: v0.29.0 shipped, main holds both changes, status clean
- [x] ship still refuses any other uncommitted change and leaves it untouched — test_parallel: with base.txt dirty ship refuses naming base.txt and commits nothing
- [x] card-lead rules say Board: pausing means finish this card — skills/card-lead/SKILL.md rule 3; gate Go on line says 'The board is pausing: finish this card.' (test_parallel)

## Retro

- Slowed us: Pausing vs paused was misread because rule 3 said 'on a pause stop'; one explicit sentence in the rule and the gate line fixed it.
- Fix waves: 0
- Open findings at ship: - Review (diff main...b58615d): approve, no findings. Checked: only plain adds/edits of known paths are committed (quoted, D/R/C/U refused); pathspec commit takes nothing else staged; own scratchpad is not known so stays a refusal; gate note only shows with no refusal; refusal text substring kept for other tests. - Final review: pass, no findings. Both asks done, nothing extra; test proves each Accept item; no guard removed (clean-main refusal kept for any other path); other pausing texts (kanban SKILL.md, reference, hooks) do not say stop.

## Release

Ship commits another in-flight card's scratchpad and the web Configuration save when they are main's only uncommitted changes, so parallel ships go through; any other change still stops ship untouched. Card agents now finish their card on a pausing board.
