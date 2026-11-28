# Scratchpad: Audit small items

## Card line

- ~~**Audit small items**~~ (asked 2026-11-28) — user: "yes, add audit findings as backlog cards". Size: small. Phase: review. Branch: fix/audit-small-items. Scratchpad: `docs/superpowers/scratchpads/audit-small-items.md`. Audit: `docs/audits/2026-11-28-repo-audit.md`, the 5 smaller ones under Left out. Also: a no-op web move (top card to top) answers "nothing to commit"; return before writing when the text is unchanged (board.py ~1252).
  Prompt: Fix the five small audit items listed under Left out: non-atomic writes of .claude/kanban.json and .claude/settings.json, set-model accepting any model name, a card renamed while the board is pausing leaving it stuck in pausing, move_card answering a vague 400 on a heading with a trailing space, and the docstring missing the json command. Smallest fix each, stdlib only, board.py selftest case for each behavior change that fails if it breaks.

## Card

user: "yes, add audit findings as backlog cards" (asked 2026-11-28). Audit: docs/audits/2026-11-28-repo-audit.md, the 5 smaller ones under Left out; plus the no-op web move (top card to top answers 'nothing to commit', board.py ~1252). Size: small. Spec/plan: none (small).

## Prompt

Fix the five small audit items listed under Left out: non-atomic writes of .claude/kanban.json and .claude/settings.json, set-model accepting any model name, a card renamed while the board is pausing leaving it stuck in pausing, move_card answering a vague 400 on a heading with a trailing space, and the docstring missing the json command. Smallest fix each, stdlib only, board.py selftest case for each behavior change that fails if it breaks.

## Done

- fix wave c7ae33b — why: final review found write_atomic replaced a symlinked settings.json and changed its mode, and set-model rejected real model names (opus[1m], default, opusplan); inherit is a no-op (my call).
- tests + six fixes 6f514e5 — why: all six still reproduced; write_atomic for kanban.json/settings.json, set-model check, pick resolves pausing for a renamed card, heading trailing spaces, docstring json, no-op move answers 'Already there.' without a commit. Implementer added cleanup to two tests (accepted, tests role checks). selftest passed.

## Decisions

- my call: Size small (six independent one-liners). Release v0.4.7.
- my call: the six items: (1) atomic writes of .claude/kanban.json and .claude/settings.json (tmp + os.replace); (2) set-model accepts only opus|sonnet|haiku|inherit or a full claude-* model id, else exit 1 with a message; (3) a card renamed while the board is pausing does not leave it stuck in pausing (find how pausing resolves to paused — re-verify the case first); (4) move_card: a section heading with a trailing space is found (no vague 400); (5) module docstring lists the `json` command (and archive, if missing); (6) a no-op web move (text unchanged) returns 200 without writing or committing.
- re-verify each item still exists on current main before fixing (several areas changed in v0.4.x).

## Open findings

none

## Tests

command: python3 skills/kanban/board.py selftest

## External state

v0.4.6 released.

## Notes

- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from the worktree or main checkout. No `timeout` binary.

## Release

v0.4.7 (2026-11-28). Commits: fix: audit small items…, fix: atomic writes keep symlinks and mode… (rebased from fix/audit-small-items). Released with scripts/release.sh 0.4.7.
