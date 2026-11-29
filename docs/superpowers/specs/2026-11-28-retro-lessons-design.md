# Retro and lessons learned fed back to the agent: design

Card: "Idea: Retro and lessons learned fed back to the agent" (idea 12 in `docs/ideas/2026-11-28-agentic-sdlc-ideas.md`). Release v0.20.0. Every assumption is marked "my call".

## Intent
Each card starts fresh, so the agent repeats the same mistakes. At ship the lead records one retro line and at most two lesson candidates. The user accepts or rejects each candidate; accepted lessons live in a short committed file that every brief includes. The plugin gets better with use, and a bad lesson cannot get in without the user.

## Goals, non-goals, anti-goals
- Goals: a retro line per shipped card, kept in its story; a ranked list of candidates across stories; accept/reject from the terminal and a web Lessons modal; accepted lessons reach every subagent brief and the lead.
- Non-goals: automatic summarising of history, scoring cards, editing CLAUDE.md, fuzzy matching of similar lessons, expiring lessons.
- Anti-goals: the agent never accepts, rejects or edits a lesson (Never rule); no model call inside `board.py`; no new dependency; the lessons file never grows past its cap.

## Constraints
Python stdlib only; git list args; board writes are their own commit like `save_board`; web handlers keep the token, Host check, 409 on a dirty target and `textContent` only; `board.py selftest` is the test runner. Lessons are text from the agent and the user: treated as data in the UI, and as rules only after acceptance.

## Design (per Decisions)
1. **Retro at ship.** `board.py retro <slug> --line "<what went wrong or slowed us>" [--candidate "<lesson>"]...` (0-2 candidates, more is an error) writes `## Retro` into the scratchpad before `## Release`, replacing an older block (like `evidence`). It adds facts from the scratchpad and git, not from the agent's memory: fix waves (Done lines naming a fix), open findings left at ship, Blocked waits (from the card timeline). my call: facts reuse `story_fixed` and `card_timeline`; the builder may drop a fact the code cannot get cheaply. `## Retro` joins `KEEP` (archive) and `STORY_KEYS` (card story, shown in the modal).
2. **Candidates.** Each candidate is a `Lesson candidate: <text>` line inside `## Retro`; text is one line, 10-160 chars after trim, no backticks. Its id is `L` plus the first 6 hex of sha1 of the text lowercased with punctuation removed and whitespace collapsed. my call: exact match after that normalisation counts as "the same lesson"; the lead is told to reuse the wording of an existing candidate or accepted lesson (`board.py lessons` prints them) so counts add up.
3. **`board.py lessons`.** Scans `docs/superpowers/cards/*.md` `## Retro` blocks (archived stories only). Candidates not accepted and not rejected are listed by count descending, then newest card; each shows id, count, text, card slugs. Also prints accepted count `n/30`. `--json` gives the API shape. `lessons accept <id> [--text "<edited>"]` and `lessons reject <id>`; unknown or already-decided id is an error (exit 1, nothing changed).
4. **Accepted file** `.claude/kanban-lessons.md`, committed, in the main checkout. Format:
   ```
   # Kanban lessons
   <!-- Accepted by the user. board.py lessons writes this file; the agent never does. Max 30 lines. -->
   - <text, <=160 chars> [L1a2b3c] (slug-one, slug-two)
   ```
   The cap is 30 lines in total including the two header lines (so 28 lessons; my call). Accept at the cap fails with "lessons file is full (28): remove one by hand, then accept". A lesson accepted twice is a no-op error. The source slugs name the archived stories at `docs/superpowers/cards/<slug>.md`. `--text` replaces the text (same cap) and keeps the id of the candidate.
5. **Rejected record** `.claude/kanban-lessons-rejected.txt`, committed, one line `<id> <text>` per rejected candidate. A rejected id is never listed again. Removing the line by hand brings it back. my call: a separate file so the briefs never carry rejected text.
6. **Commit.** accept/reject writes with a temp file and `os.replace`, then `git commit -- <path>` with message `lessons: accept <id>` / `lessons: reject <id>`; in a rebase or merge, or when the target file differs from HEAD (dirty), it refuses (web: 409) instead of committing others' edits.
7. **API.** `GET /api/lessons` returns `{"accepted":[{"id","text","cards":[slug]}],"candidates":[{"id","text","count","cards":[slug]}],"rejected":N,"used":N,"cap":30}`. `POST /api/lessons` with `{"action":"accept"|"reject","id":"L...","text":"<optional>"}` returns `{"ok":true}`; 400 unknown id / bad text / full; 409 dirty or mid-rebase. Same token and Host rules as `/api/approve`. A POST to the board events path like other web writes so Claude learns of it (builder mirrors `approve`).
8. **Web.** A header button "Lessons" with a count of open candidates (hidden count when 0) opens a `<dialog id="lessons">` built like the card modal (same `dm` classes, close button, focus return). Body: "Candidates" (each: editable one-line text input prefilled, count and card slugs, Accept and Reject buttons) and "Accepted" (read-only list, `n/28`). Empty states: "No candidates yet. They appear when a card ships with a retro." All text via `textContent`; the input value sets via `.value`. After an action the list reloads and a toast confirms.
9. **Briefs.** SKILL.md and the four flow files say: at the start of each step the lead reads `.claude/kanban-lessons.md` if it exists and pastes its lessons into every subagent brief next to the CLAUDE.md rules. Step 8 gains: after `## Release` is filled and before `archive`, run `board.py retro` (the line is a fact, "Nothing slowed us." is allowed); propose 0-2 candidates only from this card's fix waves, blocked waits or surprises.
10. **Never rule.** The agent never writes or edits `.claude/kanban-lessons.md` or `.claude/kanban-lessons-rejected.txt`, and never runs `board.py lessons accept|reject`. my call: the pre-tool hook denies a Bash command that names either file for writing or runs those two subcommands, the same way it treats `board.py approve` today (builder confirms how `approve` is enforced and copies it; if it is only a rule in SKILL.md, do the same and say so).
11. **Seed candidates** (user decides): "Run multi-step ship commands with `set -e`: a failed ff-merge let archive run" and "Never pkill the user's web server". Not accepted by the plugin; offered by the lead as candidates on the next card whose retro fits, or the user adds them from the terminal.

## Left to the builder
Names of helpers; how facts are counted; exact CSS; whether `lessons` without a Retro anywhere prints a one-line help; the hook mechanics in item 10; wording in the flows (keep the added sentence to one line each).

## Risks
A poisoned lesson: only the user accepts, text is capped, and the file is short and visible in git. Candidate noise: max 2 per card. Same lesson phrased differently never merges: accepted cost.
