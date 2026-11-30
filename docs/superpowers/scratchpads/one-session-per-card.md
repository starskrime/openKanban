# Scratchpad: One session per card

## Card
user (asked 2026-11-29): "lets impl 1,3,5 and i am till not thinking this only issues on slownes of development". Size: small. Research: docs/research/2026-11-29-slowness-root-causes.md (item 1: lead 1.07 B tokens = 71%, ~455k cached tokens per turn, 2,345 turns).

## Prompt
One session per card. The scratchpad already carries everything, so a fresh session per card cuts the lead's 455k-token turns to a small fraction

## Branch
feat/one-session-per-card

## Worktree
.claude/worktrees/one-session-per-card

## Head
none

## Step
8 Ship

## Steps
none

## Plan
1. Lead (native, my call: it is prompt text the lead knows best, ~20 lines): SKILL.md step 2/9 + a 'Card lead' section: after pick, dispatch one Agent on models.orchestrator.model, description `card:<slug>: lead`, brief = SKILL.md path + slug + scratchpad path + 'steps 3-8 for this card only; never pick; stop after ship or Blocked or a pause; reply <=10 lines'. Lead then loops on the report.
2. 1 implementer (sonnet, TDD): hook check — PreToolUse payload with the owner's session_id and an agent_id passes lead_reason; another session_id is refused. Group: locks.
3. Lead QA: `board.py selftest locks groups`; ship (release.sh runs the full suite).

## Done
- [x] Research (claude-code-guide)
- [x] Size small + Accept + plan
- [x] SKILL.md card-lead dispatch (lead): step 2 'Card lead' paragraph + step 9 — 74bbce0
- [x] Hook check for card-lead calls: selftest_lead_agent_calls (locks), hooks.py unchanged — b77e51f; lead checked diff
- [x] QA: selftest locks groups — 5ea5d9d
- [ ] Ship

## In flight
none

## Next action
QA selftest locks groups on rebased tip; ship.

## Decisions
- my call: fresh context per card = a card-lead subagent (nested Agent calls are allowed up to 3 levels: code.claude.com/docs/en/sub-agents.md) — why: no new process, no permission change, stays in the user's session and its hooks. Dropped: `claude -p` loop per card (headless -p starts in Manual permission mode and would need --permission-mode/allowedTools changes the user did not ask for; plugin slash commands in -p unverified); self-/clear or /compact (no documented way for a session to trigger either).
- my call: card lead uses the orchestrator model — why: it does the orchestrator's job for one card.
- my call: no separate review — why: SKILL.md text + one test; the lead checks the diff.

## Open findings
- note (pre-existing, not changed): at WIP 1 Bash calls are not claim-checked (hooks.py:182); the check covers the 2-card case

## Tests
selftest locks groups on 5ea5d9d: board.py: selftest passed (groups locks), 8 s

## External state
none

## Notes
- Ownership: kanban/hooks.py:45 lead_reason keys on call['session_id']; subagent calls share the parent session id.
- Research facts: Stop hook block keeps context; PreCompact can only block; -p fresh session each run.
- Existing: a hook puts the scratchpad back after compaction; `/kanban resume` resumes from the scratchpad.

## Evidence

- Tests: `python3 skills/kanban/board.py selftest locks groups` -> board.py: selftest passed (groups locks) (on 5ea5d9d)
- Diff: 3 files changed, 34 insertions(+), 5 deletions(-)
- Commits: 5ea5d9d selftest: card-lead agent_id calls follow the owner rule; fe1cb98 docs(skill): the lead runs each card in a fresh card-lead subagent
- Open findings: - note (pre-existing, not changed): at WIP 1 Bash calls are not claim-checked (hooks.py:182); the check covers the 2-card case
- Note: branch not rebased on main
- [x] SKILL.md runs each picked card in a fresh card-lead subagent on the orchestrator model — SKILL.md step 2 'Card lead' paragraph (dispatch on models.orchestrator.model, description card:<slug>: lead, steps 3-8 for one card, <=10-line reply) and step 9 — 74bbce0
- [x] the hook lets a card lead's calls through and still refuses another session, with a selftest check — selftest_lead_agent_calls in the locks group: owner session + agent_id Agent and Bash calls pass, another session is denied 'Another session owns' — b77e51f; passed on 5ea5d9d
- [x] pause and resume work as before — hooks.py and board.py unchanged (diff main..5ea5d9d touches only SKILL.md and tests); the card lead brief tells it to stop and save per Pause now on a paused gate; resume still reads the scratchpad

## Retro

- Slowed us: Nothing slowed us; the design hinged on one fact (nested subagents are allowed), found by one docs lookup.
- Fix waves: 0
- Open findings at ship: - note (pre-existing, not changed): at WIP 1 Bash calls are not claim-checked (hooks.py:182); the check covers the 2-card case

## Release
- The lead now runs each card in a fresh card-lead subagent on the orchestrator model; the card lead works steps 3 to 8 for that card and replies in a few lines, so the lead's own context stays small across a long run.
- A selftest check (locks group) pins that the hook lets a card lead's own calls through and still refuses another session.

## Ledger
none
