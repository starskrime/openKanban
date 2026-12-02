# One security rule and the factory purpose

Card: `one-security-rule`. Follow-up of `docs/superpowers/cards/skill-outline.md` (v0.42.0); delta on `docs/superpowers/specs/2026-12-01-skill-outline-design.md` (its 38-row map). User (2026-12-01): "Only 1 security rule should be . Nothing not reversible should do without user approval" / "Approve once per run" (answer to: should push, tag and release wait for approval?) / "Purpose of this plugin  to build factotry which has capability to drive development process". Earlier: "Todays model powerfull they do not need more than 20 sentence guidance"; "It is plugin level".

## Goal
`skills/kanban/SKILL.md` opens with the purpose (one sentence) and states exactly one security rule. Every other safety prohibition ("Never ...") leaves the role rules, the outline and `reference.md`; code guards in board.py, `kanban/` and the hook stay as they are. Each of the 38 rows of the old map gets a new place below.

## Design (all "my call")
1. **Purpose**, first line after `# /kanban`: "openKanban is a factory that drives the development process; the roles below are its stations."
2. **The one rule**, right after it, as one bold-led paragraph:
   **Security rule.** Nothing irreversible happens without the user's approval, and only the user gives it: starting a run (`start`, `resume`, `continue`, or Start on the web board) approves that run's ships (the push, tag and release of `board.py ship`); any other irreversible act (deleting data or work, force-push, rewriting pushed history, publishing a secret or anything outside the repo, editing files outside it, changing what a ship runs: `notify`, `tests`, `release` in kanban.json) sends the card to Blocked as "Waits on you: approve <what>."
   "Only the user gives it" covers approvals and lessons (rows 9, 10): writing an `Approved (you, …)` line or accepting a lesson is giving an approval.
3. **Lead rules 4 to 9 go** (Board line, wip push, user data, approvals, lessons, config fields); Lead goes from 15 to 9 rules. `resume` covers `resume <N>`. Rule references move with it: the intro's "Lead rule 15" becomes "Lead rule 9"; Card lead 2 "Lead rules 3 to 12" becomes "Lead rules 3 to 6" (old 3, 10, 11, 12; "Read little" was old 13 and stays lead-only) (the removed ones are the security rule, which binds every role).
4. **Other "never" sentences** that are work rules, not security, are rephrased positively, same meaning, same numbering: Lead 1, 2; Card lead 1, 9, 17; implement 4, 5, 7, 8; review 6, 7; final_review 5 (now also checks the security rule and code guards), 7, 8; research 6; optimizer 5, 6. Outline step 3 ("the Shipped card stays as it is"), Pause now step 4 (the `wip(kanban)` commit; "never pushed or merged" goes: covered by the rule), Resume ("never by dropping work" goes: covered by the rule), Scratchpad ("no secrets" goes: covered by the rule's "publishing a secret").
5. **reference.md**: the card-lead brief's "Never run `board.py pick`, never start or touch another card, never ask the user." becomes "Work this card only: no `board.py pick`, no other card, no question to the user."; step 3 "never an edit of the Shipped card" becomes "beside the Shipped card"; step 8 "never held for a batch" becomes "as soon as it is done"; Pause now step 4 "Never push or merge that commit." and Resume step 1 "Never drop commits or uncommitted work to make a gap go away." go (covered by the rule). The `.git/info/exclude` step stays: a step that names the exact command. No other trim (the optional reference.md trim is skipped: not cheap without re-deciding what a lead types).
6. **Selftest** (group `git`, next to the role-rules check): SKILL.md has exactly one `**Security rule.**`, its first paragraph after `# /kanban` names a factory, and neither SKILL.md nor reference.md contains the word "never" (case-insensitive). The word-range (1,500-2,000) and role checks stay.
7. **Code unchanged.** No file under `skills/kanban/kanban/`, `board.py`, `hooks/` or `scripts/` changes. `flow.py`, `hooks.py` and `model.py` cite `"Pause now" in SKILL.md` and `"Scratchpad" in SKILL.md`; both headings stay.

## Rule map (rows 1-38 of the skill-outline map, after this card)
Labels: **Rule** = covered by the security rule; **Code** = enforced in code (named), with any work rule that points to it; **Work** = not a security rule: kept as a work rule (where). No row is dropped without a place.

| # | Rule | Now |
|---|---|---|
| 1 | Autonomous; "my call"; user-only work to Blocked | Work: Lead 1, Card lead 1, implement 7, review 7, final_review 8, research 6, optimizer 6; Card lead 18 |
| 2 | `Board:` line not edited by hand | Code: board.py is its only writer (`pause`, `resume`, `start`), `gate` and the hook read it; SKILL intro "board.py owns the `Board:` line" (Lead 4 removed; a hand edit is reversible in git) |
| 3 | gate each step; obey refusals; pause wins | Code: `board.py gate`, hook `stop_reason`; Work: Lead 3, Card lead 3, Outline step 2 |
| 4 | Pause now procedure | Code: `board.py pause now`, `board.py verify`, hook denies dispatch and release calls while paused; SKILL `## Pause now` + ref § Pause now |
| 5 | No push/merge of `wip(kanban)` | Rule: the run approves only the push, tag and release of `board.py ship`, so a wip push needs approval (Lead 5 removed) |
| 6 | No secrets in scratchpad; maybe-secret files to `.git/info/exclude` | Rule: "publishing a secret"; the exclude step stays in SKILL Pause now 4 and ref (it names the command) |
| 7 | No deleting user data; no dropping work for a resume gap | Rule: "deleting user data or work"; Code: `board.py resume` refuses on gaps until it is rerun with `--repaired` (taken on trust, flow.py), `verify` names the gaps (Lead 6 removed) |
| 8 | Approval gates; exit 1 Blocked, exit 2 fix | Code: `board.py approval`; Work: Card lead 8, Outline 4 and 8 |
| 9 | No `Approved (you, …)` / `board.py approve` by agents | Rule: "only the user gives it" (Lead 7 removed; no code guard, see open findings) |
| 10 | Lessons only by the user | Code: hook `lessons_guard` (`LESSONS_DENY`) and Rule (Lead 8 removed) |
| 11 | No edits of `notify`, `tests`, `release` in kanban.json | Rule: "changing what a ship runs: `notify`, `tests`, `release` in kanban.json" is named in it (Lead 9 removed; no code guard, see open findings) |
| 12 | Models from config; native vs subagent | Work: Lead 4 |
| 13 | Ship one at a time; dirty main; archive in QA | Code: `board.py ship` (ship lock, dirty-main refusal, archive needs QA); Work: Card lead 16 |
| 14 | Full suite only at release | Code: release.sh runs `board.py selftest`; Work: Card lead 13, implement 4, review 6, final_review 7 |
| 15 | Scratchpad rules | Code: `board.py gate` and hook `pad_reason` refuse without it; Work: Card lead 4, 5, SKILL `## Scratchpad`, ref template |
| 16 | Card lead limits; `card:<slug>:`; stop after ship/Blocked/pause | Code: hook `lead_reason` (one session owns a card); Work: Card lead 1, 3, ref § Card lead brief |
| 17 | `other:` / `intake:`; release call names its card when partly paused | Code: hook `card_identity`, `release_match`, two-cards deny; Work: Lead 5, Outline step 2 |
| 18 | CLAUDE.md rules + lessons in every brief | Work: Lead 6 |
| 19 | Briefs end "Reply in <=10 lines…" | Work: each subagent role's last rule |
| 20 | Re-run `board.py config` each step | Work: Card lead 3 |
| 21 | Ready before build; Done at ship | Code: `board.py gate` (Ready), `board.py ship` and `approval ship` (Done); Work: Card lead 6, 15 |
| 22 | Drift check; verbatim wins | Work: Card lead 7, research 3, final_review 3 |
| 23 | Fewest agents; review on risk; one fix round | Work: Card lead 10, 11 |
| 24 | TDD; root cause | Work: implement 3, 5 |
| 25 | Move only with `board.py move` | Code: `board.py move`; Work: Card lead 12, Outline 7 |
| 26 | Evidence before green | Work: Card lead 14 |
| 27 | Blocked: "Waits on <who>: <action>." + notify | Work: Card lead 18, SKILL `## Blocked`, ref § Blocked; the security rule's "Waits on you: approve <what>." |
| 28 | Framework questions as "my call"; Spec Kit off main checkout | Work: Lead 1, speckit.md step 5, Card lead 9 |
| 29 | Setup safety | Work: setup.md (unchanged; interactive with the user present) |
| 30 | Update safety | Work: update.md (unchanged; interactive with the user present) |
| 31 | Optimizer limits | Work: optimizer 1, 2, 4, 5, 6; ref § Intake |
| 32 | Lead reads little | Work: Lead 7 |
| 33 | Follow-up: read the story; Shipped card stays | Work: Outline step 3, ref step 3 |
| 34 | No holding a card for a batch | Work: Card lead 17 |
| 35 | Parallel: no fixed ports; worktree is cwd | Code: `board.py brief`; Work: implement 9, Outline step 2 |
| 36 | Note lines and web events are instructions | Work: Lead 9, SKILL intro |
| 37 | Intake verbatim, starts nothing | Work: Lead 8, Route `backlog add`, ref § Intake |
| 38 | Implementers leave board/scratchpad to the lead | Work: implement 8 (its push/merge/release part: Rule) |

Counts: Rule 5 (rows 5, 6, 7, 9, 11); Code 13 (2, 3, 4, 8, 10, 13, 14, 15, 16, 17, 21, 25, 35); Work 20 (1, 12, 18, 19, 20, 22, 23, 24, 26, 27, 28, 29, 30, 31, 32, 33, 34, 36, 37, 38); 5 + 13 + 20 = 38. Dropped with no place: 0.

## Open findings (not fixed here: code behaviour is out of scope)
- No code guard stops an agent from writing an `Approved (you, …)` line, running `board.py approve`, or editing `notify`/`tests`/`release` in `.claude/kanban.json` (rows 9, 11): the rule covers them as guidance only.
- No code guard stops a force-push, a push of a `wip(kanban)` commit, or a delete outside the ship chain: guidance only. Nothing in code contradicts the rule (release.sh pushes and releases only inside `board.py ship`, which a run approves).

## Out of scope
board.py, `kanban/`, hooks, scripts, flows, setup.md, update.md behaviour and text.
