# Agentic SDLC ideas for the kanban board (2026-11-28)

Summary: the board already covers intake, size, spec/plan, isolate, build with one review per task, final review, ship, pause/resume and an archive. The gaps are the proof that work is done (acceptance checks), control over cost and risk (budgets, gates, security), and learning across cards (metrics, retros).
Most ideas are small: a new card field or a line in the flow files and `board.py`, plus a field in the web details panel. Nothing here is built; the user picks.
Already planned on the board (not repeated): board pane beside chat + compact status; Graphify button on the web board; feature branch + worktree per card with cleanup; Start button on the web board; edit and remove cards on the web board.

Sources (directional; several are practitioner posts or preprints): [DORA 2025 AI report](https://dora.dev/dora-report-2025/) (AI amplifies existing practice; throughput up, stability a concern); [Agentic SDLC handbook, governance](https://danielmeppiel.github.io/agentic-sdlc-handbook/handbook/ch05-governance-for-ai-assisted-delivery.html); [Telerik, governance beyond approval gates](https://www.telerik.com/blogs/why-coding-agent-governance-needs-more-than-approval-gates); [arXiv 2611.05094, gated spec-driven audit trail](https://arxiv.org/pdf/2611.05094); [arXiv 2610.40071, agentic process evidence](https://arxiv.org/pdf/2610.40071).

## 1. Acceptance criteria on every card (testable "done") — small
- Adds: an `Accept:` line (1-3 checkable statements) on the card, written at sizing, copied into the scratchpad. The user can edit it on the web board.
- Who: both. The user states "done" once; the agent gets a target, and the final review and `tests` role check against it, not against its own plan.
- Fits: step 3 (Size) in each `flows/*.md`, step 7 (final review brief), the drift check; card format in SKILL.md; details panel.
- Risks: vague criteria give false green; the autonomous run may invent them, so mark them "my call" and let the user override. The prompt optimizer already writes an "acceptance check", so reuse it.

## 2. Evidence report at ship (proof, not claims) — small
- Adds: `## Release` gains an Evidence block: test command, result and commit, acceptance criteria each ticked with the check that proved it, diff stat, open findings left. Shown on the shipped card.
- Who: user (trust without re-reading the diff; DORA notes ~30% of users still distrust AI code); agent (forces "evidence before green").
- Fits: step 7/8, scratchpad `## Tests`, `board.py archive`, details panel.
- Risks: must come from command output, not memory; keep to ~10 lines.

## 3. Per-card token and cost budget with a circuit breaker — small/project
- Adds: optional `Budget:` per card (or a default in `kanban.json`), actual spend shown per card and role, and a stop to Blocked ("over budget, waiting for you") when exceeded.
- Who: user (no runaway bill, predictable cost); agent (a clear limit to plan against).
- Fits: `board.py tokens` (exists, per session) extended per card; the gate refuses at the limit; config schema; web header.
- Risks: transcript token counts are approximate and not live; start with a warning at 80% and a hard stop only on gate. Sources say enforce budgets in the orchestrator, not by hope.

## 4. Approval gates by risk, not for everything — small
- Adds: `gates` in `kanban.json` (e.g. `spec`, `ship`, `migration`, `dependency`): a card that reaches a listed gate goes to Blocked with "Waits on you: approve X", and the user approves from the web board.
- Who: user (a human at the few high-impact decisions, default stays fully autonomous); agent (clear stop points instead of guessing).
- Fits: step 4 end, step 8 start; Blocked rules; web "Needs you" list and an Approve button.
- Risks: approval fatigue if too many gates; keep the default empty. Approval must change what the gate allows, not just log assent.

## 5. Security checks in review and ship (secrets, dependencies, SAST) — project
- Adds: a `security` list in config (tool commands such as secret scan, dependency audit, SAST); run by the `tests` role at step 7; findings of high severity block ship; a card touching auth, deps or CI is flagged for a security-focused final review.
- Who: both. User gets a safety net against agent-added vulnerable packages or leaked keys; the agent gets objective checks.
- Fits: step 7 in every flow, `release` steps, config and setup page (tools list).
- Risks: tools differ per stack (detect, never assume); false positives need a documented waiver on the card.

## 6. Flow metrics: DORA-style board stats — small
- Adds: `board.py metrics` and a web strip: cycle time (Doing to Shipped), cards shipped per week, fix-round rate, blocked time, rollback count, reopened cards. Data comes from dates and card stories already kept.
- Who: user (see whether the agent flow helps; DORA says AI amplifies existing weaknesses, so measure stability too); agent (feedback for sizing).
- Fits: `board.py` reading backlog.md and `docs/superpowers/cards/`; needs Doing-start and ship timestamps added to the card.
- Risks: small sample sizes; do not turn it into a score the agent games.

## 7. CI integration and flaky-test handling — project
- Adds: after push, step 8 waits for the project's CI (`gh run watch`), reads failures, and sends them to the `tests` role; a retry-then-quarantine rule for flaky tests (a flake is logged on the card, never silently re-run until green).
- Who: both: the user gets a merge that is green on a neutral machine; the agent gets the real failure log.
- Fits: step 8 (Ship) in each flow; `release` config; `release_commands` pause gate.
- Risks: needs `gh` and a CI config; ship must not block forever (timeout then Blocked); rerun policy must be explicit to avoid hiding real bugs.

## 8. Release notes, version bump and rollback plan — small
- Adds: ship writes the CHANGELOG entry and a `Rollback:` line (revert commit or tag to return to) on the shipped card, from the card's Evidence. Optional post-release smoke check command.
- Who: user (what changed, how to undo); agent (a repeatable release).
- Fits: step 8 `## Release`, `release` config, archive story; today the user-facing sentence is already written, this extends it.
- Risks: versioning policy differs per project; keep it a config step, not a default.

## 9. Requirement traceability: words to criteria to commits to tests — small
- Adds: each plan task and commit cites the card slug and the criterion it serves; the archived story lists user's words -> criteria -> commits -> test names; the drift check uses it to find unrequested work and unmet asks.
- Who: both: the user can audit "did you build what I said"; the agent has less scope creep.
- Fits: step 4 plan template, step 6 brief ("cite criterion #"), drift check, `board.py archive`.
- Risks: noise on small cards (apply to project size only); commit trailers must survive squash.

## 10. Provenance and an audit trail per card — small
- Adds: the story records which role and model did each step, the session, commit shas, and who approved gates; optional `Agent:` trailer on commits.
- Who: user (compliance, debugging "why did it do that"); agent (a resumable record beyond the scratchpad).
- Fits: scratchpad ledger and `archive` output; roles table; hooks that already see subagent calls.
- Risks: no standard exists yet for agent provenance (preprints propose signed attestations); start as plain text, never record secrets.

## 11. Definition of Ready and Definition of Done checklists — small
- Adds: `ready` (has acceptance, size, no unresolved questions) and `done` (tests, evidence, docs, cleanup) checklists in config, applied by `board.py gate`. Cards that are not ready go to Blocked instead of starting half-formed.
- Who: both: fewer wasted runs for the user; the agent knows when it may stop.
- Fits: step 2 (Pick) and step 7 end; `board.py pick`/`gate`; setup page.
- Risks: overlaps ideas 1 and 2; ship them together and keep lists short.

## 12. Retro and lessons learned fed back to the agent — project
- Adds: at ship, one "what went wrong or slowed us" line (fix rounds, blocked reasons, surprises); a periodic `board.py lessons` summary; accepted lessons are appended to CLAUDE.md or a project rules file the briefs already include.
- Who: agent (does not repeat mistakes across cards, since each card starts fresh); user (the plugin gets better with use).
- Fits: step 8 and scratchpad `## Release`; briefs in the flow files; a web "Lessons" tab.
- Risks: bad lessons poison all later cards, so the user approves each; keep the file short.

## 13. Dependency and cross-card ordering (blocked-by, conflicts) — small
- Adds: `After: <card>` on a card and a warning when two Backlog cards touch the same files; `board.py pick` skips cards whose predecessor is not shipped.
- Who: both: the user orders work logically; the agent avoids merge conflicts and rework.
- Fits: step 2 (Pick), sizing (files touched), web drag-and-drop ordering.
- Risks: WIP limit is 1 so conflicts are rarer than in parallel setups; may be low value until parallel cards exist.

## 14. Idle-time and interrupt policy: notify on Blocked and ship — small
- Adds: an optional notification (terminal bell, webhook or desktop message) when a card ships, is Blocked or hits a gate or budget stop; the web board shows a "since you last looked" digest.
- Who: user: autonomy only pays if you know when you are needed; agent: shorter waits on blocked cards.
- Fits: step 9 (Loop) and Blocked rules; a `notify` command in `kanban.json`; web "Needs you".
- Risks: notification commands run shell, so treat them like `release_commands` (user-set only).
