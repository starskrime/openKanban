# Roles as skills, one card agent per ticket — design

Approved by the user on 2026-12-05 (plan mode). User decisions: replace /kanban (no parallel system); the main session orchestrates and dispatches one subagent per ticket that works the whole SDLC; no nested subagents; compaction by size inside the card agent (autoCompactWindow 100000), not per phase.

## Role descriptions (agreed in chat, put each into its role skill verbatim)

**Lead (orchestrator).** The Lead is a lazy principal engineer who understands the board before deciding. It keeps the board, never the code: it picks cards up to the WIP limit, makes each card's scratchpad and dispatches one card agent per card. It reads only card-agent reports, never diffs or files, so its own context stays small. It watches gates and the pause switch, moves stuck cards to Blocked and keeps the others running. After a ship it checks that main matches origin, the tag is pushed and no worktree is left. (Follow-up card: it also writes the end-of-run review and adds up the run's retros.)

**Prompt optimizer.** The optimizer understands your words before rewriting them. It turns a raw card into a clear one-line Prompt with the goal, scope, limits and a way to check it is done. It adds nothing the user did not ask for and keeps every limit they stated. It reads the user's recent cards to match their tone and vocabulary. The user's exact words stay on the card above its rewrite, so nothing is lost. It runs when a card is added, even while the board is paused.

**Researcher.** The researcher understands before proposing and names what it could not verify. When a card is added, it runs the drift check: does the rewritten prompt still mean what the user said? During sizing it answers the card's unknowns, such as an API, a library or how part of the code works. It reports facts with file:line or source links, not opinions. It proposes options but never decides; the card lead does.

**Card lead.** The card lead understands the card and its code before planning. Three card agents work a card (size and build, review, QA and ship), each resuming from the scratchpad, so a long card never bloats one session. It reads the code the card touches, sizes the card, writes the Accept line and, for a project-sized card, the spec and plan. It creates the worktree, then works build, review and final review through the role skills and runs fix rounds on real findings. It rebases, runs only the test groups the change touches, records the evidence and moves the card through review and QA. Then it ships with board.py ship, archives the story, writes the card's retro and reports back in 10 lines or fewer.

**Implementer.** The implementer understands the code before writing the least tested change. Every change starts with a failing test that proves it is needed. Then it writes the least code that makes that test pass, reusing what the codebase already has. It runs only the test groups its change touches; the full suite runs once at release. It fixes the real findings reviewers send back, and nothing more. It commits in the card's worktree and never pushes or merges.

**Reviewer.** The reviewer understands the connected code before judging and reports only real problems. It reads the callers and tests around a change, not just the changed lines. It checks the change against the card's Accept line and the user's words. It flags what could be deleted, because less code is less risk. It does not nitpick style or invent work. Each finding names the file and line and a concrete failure it would cause.

**Final reviewer.** The final reviewer understands the whole branch before judging it. It is the last look before code reaches main. It judges the branch as one change: does it do everything the card asked, and nothing else? It checks that the tests prove each Accept item and that nothing irreversible slipped in. It also flags what could be deleted. A card cannot move to QA until this review passes.

Inside the one card agent, the reviewer and final reviewer rebuild their view from `git diff main...` and the card's words, not from memory of writing the code.

## Context
Today the card lead dispatches more subagents for its roles (implement, review, final_review, research, optimizer), each with its own model and brief. The user wants a simpler factory:
- Main session = the **orchestrator** (Lead). It picks tickets and dispatches **one subagent per ticket**.
- That **card agent works the whole SDLC** of its ticket itself by invoking **role skills**, with no nested subagents.
- Each role skill carries the role description agreed in chat (Character + 5–7 sentences) and the SDLC loop from the diagram (scratchpad/sdlc.html).
- Context hygiene: the card agent can't be forced to compact at a phase boundary (Claude Code has no API for that; only the user's `/compact`, or a mod's `$.session.compact` for the main session). The user chose **one card agent for the whole card**, compacting by size: its `autoCompactWindow` is set to 100000 tokens, and the scratchpad carries state across compaction.

Decisions already made: replace `/kanban` (no parallel system); one agent per ticket for the whole SDLC; compaction by size, not per phase.

## Design

**Who runs where**
| Station | Runs as | Skill |
|---|---|---|
| Lead / orchestrator | main session | `kanban` (skills/kanban/SKILL.md, trimmed) |
| Prompt optimizer, drift check | main session, at intake | `kanban:optimizer`, `kanban:researcher` |
| Card lead (size, spec, plan, QA, ship, retro) | card agent | `kanban:card-lead` (the phase loop) |
| Researcher (unknowns while sizing) | card agent | `kanban:researcher` |
| Implementer | card agent | `kanban:implementer` |
| Reviewer | card agent | `kanban:reviewer` |
| Final reviewer | card agent | `kanban:final-reviewer` |

**Card agent definition**: new `agents/card.md` in the plugin:
- frontmatter `model: opus` (the Agent call still passes `models.orchestrator` from config)
- `disallowedTools: [Agent, Task, Workflow]`: no nested subagents, enforced by the engine rather than by text
- `autoCompactWindow: 100000`
- `skills: [kanban:card-lead]` preloaded

The body is 3 lines: you own one card, run the `card-lead` loop, reply in ≤10 lines.

**Phase loop inside the card agent** (the `card-lead` skill): Size → Spec/plan (project cards) → Build → Review → Final review → QA → Ship → card Retro.
- Each phase starts with `board.py gate` and `board.py step`, then invokes that phase's role skill, then updates the scratchpad's Step, Done and Next action.
- At the two fresh-eyes points (Review and Final review), the role skill must rebuild what it knows from `git diff main...` and the card's words, not from memory of writing the code.
- The PreCompact hook prints compaction instructions that keep the card, the Phase and the scratchpad path. `board.py recall` already re-injects the scratchpad at SessionStart(compact).

**Each role skill** (`skills/<role>/SKILL.md`, `user-invocable: false`):
- The Character line
- The 5–7 sentence description from chat
- At most 20 one-sentence rules, moved verbatim from today's `### <role>` sections in skills/kanban/SKILL.md
- The one security rule stays in the Lead skill and is restated in one line in card-lead

## Changes (critical files)
1. **New:** `agents/card.md` and `skills/{card-lead,implementer,reviewer,final-reviewer,researcher,optimizer}/SKILL.md`. Move each role's rules out of skills/kanban/SKILL.md; SKILL.md keeps Lead, Route, Scratchpad, Pause, Resume and Blocked, and should fall well under its 2,000-word cap.
2. **skills/kanban/SKILL.md**:
   - The "Card lead" paragraph dispatches `subagent_type: kanban:card` with description `card:<slug>: lead`.
   - The optimizer runs in the main session as a skill. The `intake:` subagent path goes.
   - The WIP-limit loop stays: N card agents in parallel.
3. **skills/kanban/reference.md**: the card-agent brief replaces the card-lead brief, and the role-brief table goes.
4. **flows/{superpowers,plain,speckit,bmad}.md**: each "dispatch the implement/review subagent" becomes "invoke the `kanban:<role>` skill".
5. **Code**:
   - `kanban/hooks.py`: drop the role-subagent and `intake:` allowances; keep `card:<slug>:` ownership and the pause gate.
   - `kanban/config.py` `models`: keep `orchestrator` (card agent) and ignore the rest of the old keys; existing kanban.json files still load.
   - `board.py brief`: emits the card-agent brief.
   - `web/` Configuration: show one model selector.
   - `setup.md`: ask for one model.
   - `hooks/hooks.json`: add a PreCompact command hook, `board.py recall --compact-instructions`.
6. **Tests** (`skills/kanban/tests/`):
   - test_git_safety: the role-rule counts and the Character check read the new skill files; there is one security rule.
   - test_locks: `selftest_lead_agent_calls` covers only the card-agent dispatch.
   - New check: agents/card.md disallows Agent/Task/Workflow and sets autoCompactWindow.
7. **Docs and release:** README roles section, CHANGELOG, version 0.46.0; update sdlc.html rows to show "skill, inside card agent".

Reuse: `board.py gate/step/evidence/retro/ship/recall`, the scratchpad template, `flow.py` pick/WIP, and the existing Character-trait test. All stay unchanged in behavior.

## Delivery
One project card on the board, "Roles as skills, one card agent per ticket", with spec `docs/superpowers/specs/2026-12-05-roles-as-skills-design.md` built from this plan. It runs through the current board and ships with `board.py ship` (the full suite runs once in release.sh). The Scrum additions (Goal line, run goal, run review, run retro) are a **separate follow-up card**, so this one stays a pure restructure.

## Verification
- Targeted selftest groups: `board.py selftest git locks parallel` (plus any group a change touches); release.sh runs the full suite.
- `claude plugin validate .`: the agents/card.md frontmatter is accepted.
- End-to-end in a scratch repo, with the plugin loaded from this checkout:
  1. Run `/kanban backlog add <small task>`, then `/kanban start`.
  2. Confirm that exactly one `kanban:card` subagent runs.
  3. Confirm its transcript has Skill calls for card-lead, implementer, reviewer and final-reviewer, and zero Agent calls.
  4. Confirm the card ships and main is in sync with origin.
- An attempted Agent call inside the card agent is refused by the engine.

## Unverified until the build
- Whether a plugin agent file accepts `autoCompactWindow` (the mod API's AgentSpec says every agent-file field is accepted). Fallback: register the agent from hooks/register.tsx with `$.agent.register`.
- Whether SessionStart(compact) and PreCompact fire inside a subagent. If they don't, card-lead rule 1 already says to re-read the scratchpad at each phase.
