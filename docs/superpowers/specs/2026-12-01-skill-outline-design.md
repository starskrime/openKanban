# Cut SKILL.md to a short outline around the role rules

Card: `skill-outline`. Follow-up of `docs/superpowers/cards/simplify-agents.md` (v0.41.0); delta on `docs/superpowers/specs/2026-12-01-simplify-agents-design.md`. User: "Go" (approving: make the role rules the main guidance, cut the step prose to a short outline of about 1,500-2,000 words, rules board.py or the hook enforce become one-line pointers). Earlier: "Todays model powerfull they do not need more than 20 sentence guidance"; "It is plugin level".

## Goal
`skills/kanban/SKILL.md` goes from 4,925 to 1,500-2,000 words (`wc -w`, front matter included). `## Role rules` stays as it is and becomes most of the file. Everything a lead must type exactly moves to a new `skills/kanban/reference.md` that the lead reads only when a step needs it. No safety rule is lost (map below).

## Design (all "my call")
1. SKILL.md keeps, in order: front matter (unchanged), a short intro (lead, autonomy, `board.py` meaning, the `Board:` line, web events in 3 lines, the `$ARGUMENTS` and live `board.py status` lines), `## Route` (a compact table: every row of today's table, one short cell each, exact command words kept), `## Outline` (steps 0 to 9 as numbered one- or two-line items, with the step numbers 0, 1, 2, 3, 4, 5, 6, 7, 8, 9 kept because the flows say "SKILL.md step N"), `## Scratchpad` (5 one-line rules), `## Pause now`, `## Resume`, `## Blocked` (each a few one-line steps naming the commands), then `## Role rules` last (count and numbering unchanged, wording tightened; see 5).
2. Rules board.py or the hook enforce become pointers in this form: "`board.py <cmd>` refuses/decides …; do what it says". That covers: gate refusals (no scratchpad, paused, not in flight, other owner), Ready and Done checks, pick order/HOLD/After/`--cards` budget, the ship chain (rebase, retest, merge, version, CHANGELOG, release.sh, archive, ship lock, dirty main), evidence counting, the lessons guard, the `Board:` line.
3. `skills/kanban/reference.md` (new; not counted in the range) holds the data a lead types: the intake card format and commit command, the Prompt optimizer brief, the pick outcomes, the card-lead brief verbatim, the step 3 to 8 command lines (Size/Accept line format, approval, isolate, move, evidence, retro, ship, Shipped line, cleanup, notify, graphify update), the Pause now / Resume steps in full, and the scratchpad template with every heading. Each section of SKILL.md that needs one says "see reference.md § <name>".
4. Headings code and hooks name stay in SKILL.md: `Pause now` (flow.py, hooks.py messages), `Scratchpad` (model.py message), `Resume`, `Blocked`, `Role rules`, **Live checklist** (bold in Scratchpad). The words `board.py move`, `board.py retro`, `board.py archive` stay in SKILL.md (docs check).
5. Role rules keep their count and numbering (Lead 15, Card lead 18, implement 11, review 8, final_review 9, research 7, optimizer 7), so the map below stays valid; my call (at build): their wording and Character lines are tightened, no rule dropped — why: Role rules alone were 1,366 words, and the rest (route table, outline, Pause now) could not fit in the remaining ~630; with it SKILL.md is 1,994 words. Lead 12 now also names the skill `board.py brief` gives.
6. New selftest assertion (group `git`, next to the role-rules check): `1500 <= len(SKILL.md.split()) <= 2000`, and reference.md exists and contains the 14 scratchpad template headings (`base.HEADINGS`) and `card:<slug>: lead`.
7. The four flows still say "SKILL.md step N"; the outline keeps those numbers, so the flows need no change.
8. The installed card-lead brief (in today's lead copies) says "Read SKILL.md and work steps 3 to 8 … the same gates, roles, scratchpad, checkpoints and the `### Card lead` rules": still true; the outline names reference.md for the exact commands.

## Rule inventory (simplify-agents rows 1-38, now)
Role rules are unchanged, so every row whose "After" is a role rule keeps it. Only rows that also pointed to SKILL prose change.

| # | Rule | Place after this card |
|---|---|---|
| 1 | Autonomous; "my call"; user-only work to Blocked | Lead 1, Card lead 1, implement 7, review 7, final_review 8, research 6, optimizer 6; SKILL intro line |
| 2 | Never edit `Board:` line | Lead 4; SKILL intro pointer (board.py owns it) |
| 3 | gate each step; obey refusals; pause wins | Lead 3, Card lead 3; SKILL Outline step 2 pointer (code: gate, hook) |
| 4 | Pause now procedure | SKILL `## Pause now` (one-line steps) + reference.md § Pause now (full); Card lead 3 |
| 5 | Never push/merge `wip(kanban)` | Lead 5; SKILL Pause now step 4; reference.md |
| 6 | No secrets in scratchpad; maybe-secret files to `.git/info/exclude` | SKILL Scratchpad + Pause now step 4 |
| 7 | Never delete user data; never drop work for a resume gap | Lead 6; SKILL Resume step 1 |
| 8 | Approval gates; exit 1 Blocked, exit 2 fix | Card lead 8; SKILL Outline 4 and 8 (code: `board.py approval`); reference.md commands |
| 9 | Never write `Approved (you, …)` / `board.py approve` | Lead 7 |
| 10 | Lessons only by the user | Lead 8 (code: hook denies) |
| 11 | Never edit `notify`, `tests`, `release` | Lead 9 |
| 12 | Models from config; native vs subagent | Lead 10 |
| 13 | Ship one at a time; dirty main; archive in QA | SKILL Outline 8 pointer (code: ship lock, ship, archive); Card lead 16 |
| 14 | Full suite only at release | Card lead 13, implement 4, review 6, final_review 7 |
| 15 | Scratchpad rules | Card lead 4, 5; SKILL `## Scratchpad` (re-read each step and after compaction, keep current, Live checklist, no secrets, only the lead writes) + reference.md template (code: gate/hook refuse without it) |
| 16 | Card lead limits; `card:<slug>:`; stop after ship/Blocked/pause | Card lead 1, 3; reference.md § Card-lead brief verbatim |
| 17 | `other:` / `intake:`; release call names its card when partly paused | Lead 11; SKILL Outline step 2 sentence kept |
| 18 | CLAUDE.md rules + lessons in every brief | Lead 12 |
| 19 | Briefs end "Reply in <=10 lines…" | each subagent role's last rule |
| 20 | Re-run `board.py config` each step | Card lead 3 |
| 21 | Ready before build; Done at ship | Card lead 6, 15 (code: gate, ship, approval ship) |
| 22 | Drift check; verbatim wins | Card lead 7, research 3, final_review 3 |
| 23 | Fewest agents; review on risk triggers; one fix round | Card lead 10, 11 |
| 24 | TDD; root cause | implement 3, 5 |
| 25 | Move only with `board.py move` | Card lead 12; SKILL Outline 7 |
| 26 | Evidence before green | Card lead 14 |
| 27 | Blocked: "Waits on <who>: <action>." + notify | Card lead 18; SKILL `## Blocked` pointer + reference.md § Blocked |
| 28 | Framework questions as "my call"; Spec Kit off main checkout | Lead 1; speckit.md step 5; Card lead 9 |
| 29 | Setup safety | setup.md (unchanged) |
| 30 | Update safety | update.md (unchanged) |
| 31 | Optimizer limits | optimizer 1, 2, 4, 5; reference.md § Intake |
| 32 | Lead reads little | Lead 13 |
| 33 | Follow-up card: read the story, never edit the Shipped card | SKILL Outline step 3 |
| 34 | Never hold a card for a batch | Card lead 17 |
| 35 | Parallel: no fixed ports; worktree is cwd | implement 9; SKILL Outline step 2 WIP line (code: `board.py brief`) |
| 36 | Note lines and web events are instructions | Lead 15; SKILL intro web-event lines |
| 37 | Intake starts nothing, verbatim | Lead 14; SKILL Route `backlog add` row + reference.md § Intake |
| 38 | Implementers never touch board/scratchpad | implement 8 |

## Out of scope
board.py behaviour, the flows, setup.md, update.md, the role rule texts (apart from a pointer if needed).
