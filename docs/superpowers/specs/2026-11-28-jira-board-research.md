# Jira-style web board: research (2026-11-28)

Card: "Agent-driven Jira-style web board: card details, flow, drag and drop". Research role; no code changed. Line numbers are from `main` at b2205da.

## 1. Where a card's story lives today

| Piece | Where | Notes |
|---|---|---|
| User's words | the card line in `backlog.md` (`- **Title** (asked DATE) — user: "…".`) | `Card.fields` (`skills/kanban/board.py:130`) deliberately starts parsing after the closing quote, so the quote may contain "Branch:" or "HOLD". The web API never sends the quote today. |
| Optimized prompt | the indented `  Prompt: …` line under the card | Also copied into the scratchpad's `## Prompt` (SKILL.md:73). Not parsed by `Board` at all. |
| Fields | after the quote: `Size:`, `Phase:`, `Branch:`, `Spec:`, `Plan:`, `Scratchpad:`, `HOLD:`, `Waits on user:` | `Card.field` (board.py:135), `hold` (:140), `scratchpad` (:144), `hold_reason` (:433), `brief` (:438) exposes only title, asked, phase, size, hold. |
| Doing card sections | scratchpad `docs/superpowers/scratchpads/<slug>.md` (template at SKILL.md:127-171) | Sections: Card, Prompt, Branch, Worktree, Head, Step, Done (tasks + commit shas), In flight, Next action, Decisions ("my call: … and why"), Open findings (file:line), Tests, External state, Notes, Ledger. Parsed by `scratchpad_sections` (board.py:236); `pane_data` (:448) reads only Step and Next action. |
| Spec / plan | `docs/superpowers/specs/DATE-<slug>-design.md`, `plans/DATE-<slug>.md` | Linked from the card (`Spec:`, `Plan:`), committed by step 4 (SKILL.md:103; flows/superpowers.md). Plan progress comes from `plan_progress` (board.py:411, counts `### Task` headings). These stay in the repo after ship. |
| Commits | git log: `v0.3.0: <what>` (17 of them), `<Title>: plan`, `scratchpad: …` (16), `backlog.md: <Title> — task N` (card Phase updates) | The scratchpad's Done lists short shas (all five I sampled still exist as commits). Commit messages carry the release but not the card title. |
| Release notes | `CHANGELOG.md` `## [0.3.0] - 2026-11-28` (Added / Changed / Fixed) | Per release, not per card; no card names. |
| Shipped | one prose paragraph under `## Shipped` (backlog.md:39 today) | `vX.Y.Z (date): clause. …` Only `shipped_versions` (board.py:442) reads it; it keeps `"0.3.0 (label)"`, max 8, and the web page shows them as a `<details>` list. |
| Board history | git log of `backlog.md`: `backlog.md: card — <title>`, `… — doing, size project`, `… — task N`, `… shipped (vX)` | The whole card line, as it was at each phase, is recoverable with `git show <sha>:backlog.md`. |

The card line is deleted from Doing at ship too (the struck-through `~~` card in Doing is removed in d3f47f1), so after ship only a one-clause summary is on the board.

## 2. What is lost at ship, and what git still has

SKILL.md:107 step 8 (and flows/plain.md:21, flows/superpowers.md:41): take the card out of Doing, delete the scratchpad, add one clause to Shipped, remove the worktree, commit.

Worked example: "Browser pages UI/UX review and redesign", slug `browser-pages-ux`. Ship commit `d3f47f1` removed 81 lines (9.7 KB) of scratchpad and the card's two lines from `backlog.md`.

Recoverable from git (all commands were run on this repo; each answers in well under 0.1 s, 67 commits, .git 2.7 MB):

```
# 1 the scratchpad's last version (Decisions, Done with shas, findings, tests, notes)
git log --all --diff-filter=D --format=%h -- docs/superpowers/scratchpads/browser-pages-ux.md   # d3f47f1, the delete
git show d3f47f1^:docs/superpowers/scratchpads/browser-pages-ux.md                              # 81 lines, 0.01 s

# 2 the card line, user quote and Prompt line, as last on the board
git log --all --oneline -S"Browser pages UI/UX review and redesign" -- backlog.md               # 7275ca2 (created), d3f47f1 (shipped)
git show d3f47f1^:backlog.md | grep -A1 "Browser pages UI/UX"

# 3 every step it passed through, and every task commit
git log --all --format='%h %s' --grep='Browser pages UI/UX'                                      # 15 backlog/plan/design commits
git log --all --oneline --grep='^v0.3.0:'                                                        # the 17 release commits
git show f961290 --stat                                                                          # a Done entry by sha

# 4 spec and plan: nothing to recover, they are still in the tree
docs/superpowers/specs/2026-11-28-browser-pages-ux-design.md, ...-review.md, plans/2026-11-28-browser-pages-ux.md
```

Gone for good: nothing the scratchpad held at its last commit, because it was committed at every step (29 commits touch scratchpad files, e.g. `fea2d28 scratchpad: final fixes done`), so even the intermediate states are in git. What is not in any file at all:
- The `## Ledger` was "none" here (a git-ignored `.superpowers/sdd/<plan>/progress.md`; copied into the scratchpad only on Pause now, so a normal ship loses it).
- Subagent transcripts and review texts, unless the scratchpad summarised them (it does: Done and Open findings keep the findings and fixes).
- Only the card's last Doing state is retrievable by name; the link between card and release is by convention only (the Shipped clause says the version; the commits say `v0.3.0:`; nothing says which commits belong to which card except shas in the scratchpad Done).
- Cards from 0.1.0 and 0.2.0 never had scratchpads (only `browser-pages-ux` was ever added or deleted under `docs/superpowers/scratchpads`): for those only the card line history, CHANGELOG and commit messages exist. Not recoverable: decisions and why per task.
- Weaknesses of recovery by git: a history rewrite or squash merge (the flows say fast-forward only) loses it; a shallow clone loses it; the slug of a deleted scratchpad is only knowable from the old card line (`Scratchpad:` field) or `--diff-filter=D`.

## 3. Options to keep a card's story, smallest first

A. Archive instead of delete (recommended). At ship: `git mv docs/superpowers/scratchpads/<slug>.md docs/superpowers/cards/<slug>.md`, trimmed to the sections a reader wants (Card, Prompt, Decisions, Done, Open findings, Tests, Notes; drop Worktree, Head, In flight, Next action, Step, Ledger). Shipped clause gets a link: `vX.Y.Z (date): clause. Story: docs/superpowers/cards/<slug>.md`. Cost: about 10 KB per card in the tree, no git growth beyond that; the page reads a plain file (same code as `scratchpad_sections`). Changes: step 8 in SKILL.md:107, flows/superpowers.md:41, flows/plain.md:21, the scratchpad template (a `Release:` line), `gaps()` (board.py:256, must not ask for an archived scratchpad of a shipped card), and `board.py selftest`. Does not help old cards.

B. A structured Shipped entry, on top of A (small). Keep the shipped card as a short block under `## Shipped` instead of dropping its line: title, version, one-line "what it fixed and why", links to Spec, Plan, story file, and the first and last `v0.3.0:` commit. The user's quote and Prompt stay in the archive, so the Shipped section stays small. Needed so the web board can list cards at all (today `shipped_versions` only finds versions, not titles). Changes the format of the `## Shipped` paragraph (board.py:442 must accept both, as old lines have no titles).

C. Read from git at request time. No change to the shipping flow, no repo growth, and works for the one old card that has a scratchpad; the page would run the commands in section 2. Costs: the server must find the deleted slug (needs the card line from history, `git log -S`), runs git per click (about 30 ms here, more on big repos), breaks on rewritten or shallow history, and cannot cover the 0.1/0.2 cards. Good only as a backfill for cards shipped before A exists: a one-off script `board.py archive-old` that writes `cards/<slug>.md` from `git show <del>^:path`.

D. One file per card with everything (card line, scratchpad, spec/plan links, commit range) generated by `board.py ship <slug>`. Cleaner for the web board and removes agent discretion at step 8, but is a new command and a larger SKILL.md change; an option for later once A is in use.

Recommendation: A + B, with C as a backfill for `browser-pages-ux` only. Everything stays plain files in the repo (stdlib, no network, which is this plugin's rule).

## 4. Fit with the current web board

Current page: `skills/kanban/web/board.html` (44 lines) is a vertical list, not columns: Now (Doing), Needs you (Blocked), Backlog, a Releases `<details>`. `board.js` (341 lines) polls `/api/board` every 2 s (`schedule`, board.js:59), compares a JSON string and re-draws (`draw`) with focus kept (`focusout` handler :138); toasts and a confirm box exist (`#toast`, `#confirm`). `app.css` (229 lines) has tokens, `.btn`, `.chip`, `.badge`, `.card`, `.panel`, `.toast`, `.sr-only`, light/dark, mobile at 599 px. Server: `make_server` (board.py:895), `route` (:949): `GET /api/board` (pane_data), `POST /api/move`, `/api/pause`, `/api/resume`; static allow-list `STATIC` (:736); CSP `default-src 'self'` (:913), token in `X-Token`, Host check (:923), one global lock.

Details panel. Add `GET /api/card?title=<exact title>` (token, read-only). For a Doing/Backlog/Blocked card it returns: user quote, Prompt, fields (size, phase, branch, spec, plan, hold, waits), plan tasks (headings from the plan file), and for Doing the scratchpad sections Done and Decisions. For Shipped: the archive file (option A) or, for old cards, the card line only. Cap sizes (POST_CAP exists for bodies; add a response cap, say 64 KB) and allow only paths under `docs/superpowers/` that come from the card's own fields, never a client-supplied path (path traversal). The panel is a right-hand `<aside>` in the same page (no new page: the user said so), opens on click or Enter on a card title, Esc closes, and returns focus to the card; markdown rendering in plain JS without innerHTML (use `textContent` per block; CSP forbids inline script, and card text is user and agent content, so it must be escaped). Do not put the panel's data in `/api/board`: it is polled every 2 s and `brief` stays small. Keep the open card's data fetched on open and on a `phase` change.

Search: client-side over the data already loaded (title, phase, size) plus quote and Prompt once those are in the list payload (a `q` string per card, about 1 KB each; 20 cards is fine). A `<input type="search">` with a label, filtering the list, `/` to focus; no server route needed. Searching the shipped story files needs `GET /api/search?q=` that greps `docs/superpowers/cards`; do it only if the story archive is big.

Layout. Jira means columns. The page today is one list. Columns (Backlog | Doing | Blocked | Shipped) on wide screens, stacked sections on mobile, is the change that makes DnD meaningful. The 2 s redraw must pause while a drag is active and while the panel is open with a form.

Drag and drop and the move API. `move_card` (board.py:777) only allows `to` in `backlog`, `backlog-top`, `blocked`, and the source only Backlog or Blocked; anything else raises "only a card in Backlog or Blocked can move (Doing and Shipped are read-only)". It commits `backlog.md` alone with message `backlog.md: <title> moved to <where> (web)` and refuses with 409 when `backlog.md` has uncommitted changes, which is a normal state while Claude works. So safe human targets are:
- Backlog to Blocked (asks for a reason, same form as Block…), Blocked to Backlog (Unblock, goes to the bottom), within Backlog to the top (To top). All exist.
- Reordering inside Backlog to an arbitrary slot: not supported by the API (only top or bottom); either add `before: <title>` to `/api/move` (small change in the same function, selftest needed) or leave it out.
- Dropping onto Doing: no. Doing is a WIP-1 slot the agent fills with `board.py pick`; a human drop would bypass the gate, the scratchpad, and the `Next:` rule. Offer instead "Do next" (the `Next:` marker the pick command reads) if wanted: out of scope for the first cut.
- Dropping onto Shipped: no, never.
Reject non-allowed targets visually (no drop cursor, `aria-disabled`) and with a toast naming the rule. DnD must also handle the 409 (revert the card to its old column, show the message).

Accessibility. Pointer DnD is not enough; the keyboard route already exists and must stay the primary path: buttons To top, Block…, Unblock on each card, a toast live region and a focus-keeping redraw (board.js:138, 166, 328-335). For DnD add: a drag handle with `aria-label="Move <title>"`; no use of `aria-grabbed` (deprecated); an `aria-live` announcement on drop ("Moved X to Blocked, waiting for: …"); touch support (HTML5 DnD does not work on touch; use pointer events); respect `prefers-reduced-motion` (app.css:200); the columns as labelled regions or lists; the details panel as `role="dialog"` on narrow screens with a focus trap and as a non-modal complementary region on wide ones. WCAG 2.2 "dragging movements" (2.5.7) needs a single-pointer alternative: the existing buttons satisfy it.

## 5. Open questions for the designer, with recommended answers

1. Is the page columns or a list? Recommend four columns (Backlog, Doing, Blocked, Shipped) on wide screens, stack on narrow; keep the Now panel's status sentence and the pause actions above.
2. What does a Shipped card show if it has no archive (0.1.0 and 0.2.0)? Recommend the clause, the version, the CHANGELOG section for that version, and the line "no per-card story before 0.3.0". Do not backfill from git for those: there is nothing to recover.
3. Where does the Shipped list get its cards, titles included? Recommend option B: each shipped card keeps a block with title and links; the old paragraph stays as the fallback for old versions.
4. Which DnD moves exist in the first cut? Recommend: Backlog to Blocked (with the reason form), Blocked to Backlog, Backlog to top. Nothing to or from Doing or Shipped. Reordering inside a column: later.
5. Panel: side drawer, modal or inline expansion? Recommend a right-side panel on wide screens (board stays visible, the user said "small window in the same view"), full-screen dialog on mobile; URL hash `#card=<slug>` so reload keeps it and no new site opens.
6. Who writes the story, and how much? Recommend the scratchpad stays the only place the agent writes (SKILL.md "Only you write it"), with two small additions: each `my call` gets a `why:` and each Done task a `why:`; the archive step trims it. Do not add a second writer.
7. How do the panel and 2 s polling coexist? Recommend polling `/api/board` unchanged and fetching `/api/card` on open and when `phase` or `Done` count changes; no editing in the panel (read-only first cut).
8. Search scope? Recommend titles, quote and Prompt of cards on the board, client-side, plus archive titles; full-text over the archive only if asked.
9. Trust and size of rendered markdown? Recommend a tiny renderer (headings, lists, code, links only to repo paths) built with `textContent`; no HTML pass-through; show file paths as text, not as links to the file system.
10. Release? Recommend a minor bump (v0.4.0), CHANGELOG entry, selftest cases for `/api/card` (path limits, size cap, missing scratchpad, shipped card with and without archive), and keep the CSP unchanged.
