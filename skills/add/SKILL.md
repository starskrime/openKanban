---
name: add
description: Adds a development task to this project's openKanban board (backlog.md) as a card and starts nothing. Use it when the user asks in chat for a code change, a fix or a feature and the project's CLAUDE.md sends such tasks to the board, or when they ask to put something on the board.
argument-hint: "<task>"
allowed-tools: Bash(python3 "${CLAUDE_PLUGIN_ROOT}/skills/kanban/board.py" add *)
---

# Add a card

1. For each separate task run, from the project's main checkout, `python3 "${CLAUDE_PLUGIN_ROOT}/skills/kanban/board.py" add --title '<short title>' '<the user's words>'`. The words are the user's own message, copied exactly, typos included: not your summary of it, and not the arguments you gave this skill. Use single quotes, because the shell would run a backtick or `$(...)` inside double quotes; write a `'` in the words as `'\''`.
2. If `board.py config` says `prompt_optimizer: true`, run the `openkanban:optimizer` skill on each card, add its line under the card as `  Prompt: <one line>`, and commit only `backlog.md`.
3. Tell the user which cards were added and that `/kanban start` works them. Starting is the user's call, because a start approves that run's releases.
