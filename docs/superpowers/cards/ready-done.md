# Scratchpad: Idea: Definition of Ready and Definition of Done checklists

## Card line

- **Idea: Definition of Ready and Definition of Done checklists** (asked 2026-11-28) — user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution.". Size: small. Phase: build. Branch: `feat/ready-done`. Scratchpad: `docs/superpowers/scratchpads/ready-done.md`. Idea 11 in `docs/ideas/2026-11-28-agentic-sdlc-ideas.md`.
  Accept: a card that is not sized or has no Accept line is refused by the gate before build, naming what is missing; ship refuses until tests, one evidence check per Accept item and release notes are there; both checklists can be trimmed on the Configuration page
  Note (you, 2026-11-29): go

## Card

user: "Also, I want you to think about like a best practices of agentic development in Kanban board, and what user may want and what agent may want, or maybe what we may need actually to have correct SDLC lifecycle, you know. So bring that ideas to dashboard so we can add it to this solution." (asked 2026-11-28). Idea 11 in docs/ideas/2026-11-28-agentic-sdlc-ideas.md. Note (you, 2026-11-29): go. Size: small.

## Steps

none

## Done

- [x] Config `ready` and `done` lists, on the setup and Configuration pages — 9d7435f
- [x] gate refuses build until ready; ship and approval ship refuse until done — 9d7435f
- [x] SKILL.md + flows — 9d7435f
- [x] One review (sonnet): Must — ship checked Done on the branch's scratchpad, not main's, so a correct card could be refused; fix round running
- [ ] Lead runs the tests, ship

## Decisions

- my call: built-in checks only, no free-form items — ready: `size` (Size is small or project), `accept` (an Accept line with 1-3 valid items); done: `tests` (evidence has a Tests passed line), `checks` (one evidence --check per Accept item), `release` (scratchpad Release filled). Defaults: all on.
- my call: `board.py gate` checks ready when the card is at the build step (Phase build) and refuses with the missing items; `ship` and `approval <slug> ship` check done. Autonomous: the lead fixes what it can itself (sizes, writes Accept); only a user-only gap goes to Blocked.
- my call: kanban.json `ready: [...]` and `done: [...]`, empty list = off; shown as checkboxes on the setup/Configuration page.
- Accept line written by the lead at sizing (v0.32.0 rule).

## Open findings

- Red run on 1fe95df: selftest `the real backlog has a Doing section to fill` (board.py:8443). Root cause: the regex `(## Doing\n\n).*?(\n## Ready for review)` needs text between the headings; with the card in QA the Doing section is empty, so nothing matches. Test-only fix.

## Tests

none

## External state

none

## Notes

- Idea 11 overlaps ideas 1 (Accept, v0.32.0) and 2 (evidence, v0.15.0); reuse both.

## Evidence

- Tests: `selftest; node --check; plugin validate; plugin test` -> selftest passed; node --check clean; validation passed; 36 tests 0 fail on 02aaa47 (on 9d7435f)
- Diff: 8 files changed, 205 insertions(+), 28 deletions(-)
- Commits: 9d7435f feat: Definition of Ready and Done
- Open findings: - Red run on 1fe95df: selftest `the real backlog has a Doing section to fill` (board.py:8443). Root cause: the regex `(## Doing\n\n).*?(\n## Ready for review)` needs text between the headings; with the card in QA the Doing section is empty, so nothing matches. Test-only fix.
- Note: branch not rebased on main
- [x] gate refuses an unsized card or one with no Accept line before build, naming what is missing — ready_missing + gate Not ready message; selftest ready refused/passing
- [x] ship refuses until tests, one evidence check per Accept item and release notes — done_missing on main's scratchpad in ship and approval ship; real-ship selftest on the default done list
- [x] both checklists can be trimmed on the Configuration page — ready/done checkboxes on setup and Configuration pages; a save without the keys keeps them

## Retro

- Slowed us: One red run at QA: the new real-state test assumed the live board had a card in Doing; fixed by making it build its own in-flight columns.
- Fix waves: 1
- Open findings at ship: - Red run on 1fe95df: selftest `the real backlog has a Doing section to fill` (board.py:8443). Root cause: the regex `(## Doing\n\n).*?(\n## Ready for review)` needs text between the headings; with the card in QA the Doing section is empty, so nothing matches. Test-only fix.
Lesson candidate: A test that reads the live board must rebuild every column it depends on, never assume what the board holds.

## Release

none
