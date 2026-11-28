# Scratchpad: Agent-driven Jira-style web board: card details, flow, drag and drop

## Card
user: "I don't know you did or no, but also I realized actually in a browser that Kanban board actually not very interactive, you know, and not all information is here. Like I want to see like a Jira board, you know, like I click on it, I want to see what was a prompt inside of, you know, inside of the ticket, and what tasks happened, what AI decision did make, you know, that I can see the flow. And also I want to like a drag and drop between boards, not just a move. And also I want to see like a really inside of this tickets. Like I see, for example, ship it 1 line, but I don't see what was developed, why it's developed, what it fixed, you know. So just imagine this Kanban board actually it's a new way agent driven Jira board, which is user can click, but I don't want it to open multiple sites. Like everything should be like it's one page, and you're clicking on it, it opens like a small window on this in same view, and you're searching, you're clicking, you view, you're doing, you see everything. So what was the prompt, what he built, what's the release, what AI make a decision, what was the steps, why each step did it, you know, reason. So it will be like a nice, you know, that how to say, tool for the people to understand what's happening."
Asked 2026-11-28. Size: project. Spec: none yet. Plan: none yet.

## Prompt
Turn the kanban web board (the page board.py serve shows, building on the UI/UX redesign card already in progress) into an agent-driven Jira-style board that is fully interactive and lives on one page, so people can see what is happening. Clicking a card opens a small panel or modal in the same view, never a new page or site, and shows everything about that card: the prompt, what was built, the tasks or steps with the reason each was done, the AI decisions with their reasons, the release, and what it fixed and why, including for Shipped cards that now show only a one-line entry. Add drag and drop of cards between columns, not just a move control, plus search. Add nothing else. Acceptance: in the browser I can search, click any card, read its full story in the panel without leaving the page, and drag a card to another column.

## Branch
none

## Worktree
none

## Head
none

## Step
3 Size -> 4 Spec and plan

## Done
none

## In flight
none

## Next action
Research agent: map where each card's story lives today (card line, spec, plan, scratchpad, commits, CHANGELOG, Shipped line) and what is lost at ship (scratchpad deleted); write docs/superpowers/specs/2026-11-28-jira-board-research.md

## Decisions
- my call: Size project (new UI, card-details API, keeping card history after ship, drag and drop).
- my call: builds on the v0.3.0 pages (shipped 2026-11-28).
- my call: same conventions as v0.3.0 (stdlib, no build, no external requests, CSP default-src 'self', selftest, CHANGELOG, scripts/release.sh).

## Open findings
none

## Tests
none run yet. Command: python3 skills/kanban/board.py selftest

## External state
v0.3.0 released and pushed (tag v0.3.0). User's web board server runs from installed plugin 0.2.0 (port 50609).

## Notes
- Subagent rules: NEVER pkill/killall; never board.py serve/serve stop from a worktree or the main checkout (board.py resolves a worktree to the main checkout); servers only in throwaway copies with their own git init, killed by pid. No `timeout` binary on this mac.
- Playwright + Chrome works for browser checks (used in v0.3.0).
- Shipped cards today are only a prose clause in ## Shipped; the scratchpad is deleted at ship (git history keeps it); spec and plan stay in docs/superpowers/.

## Ledger
none
