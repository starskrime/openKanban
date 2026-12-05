# Scratchpad: Retro counts Blocked waits by column, not commit subject

## Card line

- **Retro counts Blocked waits by column, not commit subject** (asked 2026-12-05) — user: "go". Size: small. Phase: qa. Branch: fix/retro-counts-blocked-waits-by-column-not-commit-subject. Scratchpad: `docs/superpowers/scratchpads/retro-counts-blocked-waits-by-column-not-commit-subject.md`.
  Prompt: board.py retro (kanban/retro.py:44) counts a Blocked wait for every commit whose subject contains the word blocked, so a card with Blocked in its title (e.g. Scrum loop leftovers, v0.49.0) gets one wait per commit. Count real entries into the Blocked column instead, from the card's column timeline (metrics_events / backlog_events in kanban/metrics.py: a step where Blocked appears in its columns and was not there before). Failing selftest first: a card titled with Blocked that never entered Blocked has 0 waits, and a card that went to Blocked twice has 2. Approved by the user (go) on 2026-12-05.
  Accept: board.py retro counts entries into the Blocked column from the card's column timeline, not commit subjects; a selftest shows a Blocked-titled card that never entered Blocked has 0 waits and one that entered Blocked twice has 2; run-retro and metrics keep reading the same source (no subject match left).

## Card

user (asked 2026-12-05): "go" (to the bug found while shipping v0.49.0: board.py retro counts every commit whose subject contains "blocked" as a Blocked wait). Size: small. Spec: none. Plan: none.

## Prompt

board.py retro (kanban/retro.py:44) counts a Blocked wait for every commit whose subject contains the word blocked, so a card with Blocked in its title (e.g. Scrum loop leftovers, v0.49.0) gets one wait per commit. Count real entries into the Blocked column instead, from the card's column timeline (metrics_events / backlog_events in kanban/metrics.py: a step where Blocked appears in its columns and was not there before). Failing selftest first: a card titled with Blocked that never entered Blocked has 0 waits, and a card that went to Blocked twice has 2. Approved by the user (go) on 2026-12-05.

## Steps

none

## Done

- [ ] build
- [ ] review
- [ ] tests
- [ ] ship

## Decisions

none

## Open findings

none

## Tests

none

## External state

none

## Notes

- kanban/retro.py:44: waits = sum(1 for t in card_timeline(...) if re.search(r'\bblocked\b', t['subject'], re.I)).
- Blocked-move commit subjects vary (e.g. 'backlog.md: <title> blocked — ...', '... moved to Blocked (web)'), so subject matching is fragile; metrics_events (kanban/metrics.py:90) gives {title: [[ts, columns]]}.
- v0.49.0 story count was corrected by hand (4 -> 0).

## Evidence

- Tests: `python3 skills/kanban/board.py selftest git && python3 skills/kanban/board.py selftest scrum` -> board.py: selftest passed (scrum) (on e8e089e)
- Diff: 2 files changed, 23 insertions(+), 1 deletion(-)
- Commits: e8e089e retro: count Blocked waits from column entries, not commit subjects
- Open findings: none
- Note: branch not rebased on main
- [x] board.py retro counts entries into the Blocked column from the card's column timeline, not commit subjects — kanban/retro.py uses metrics_events column steps since the oldest card_timeline commit
- [x] a selftest shows a Blocked-titled card that never entered Blocked has 0 waits and one that entered Blocked twice has 2 — tests/test_git_safety.py Blocked waits check, failed first, passes in selftest git
- [x] run-retro and metrics keep reading the same source (no subject match left) — run.py sums retro Blocked waits lines; metrics uses columns; grep finds no other subject match; this card counts 0 (old code 3)

## Retro

- Slowed us: Nothing slowed us; old code would have counted 3 Blocked waits for this card from its title, new code counts 0.
- Fix waves: 0
- Open findings at ship: none

## Release

Retro's Blocked waits count real entries into the Blocked column, so a card with Blocked in its title no longer gets one wait per commit.
