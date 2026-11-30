# Slowness and token root causes (measured 2026-11-29)

Source: this project's session transcripts (lead + 401 subagents, 13 cards). Scripts: docs/ideas/usage.py, roles.py, opus.py, time.py, time2.py.

| # | Root cause | Number |
|---|---|---|
| 1 | One long-lived lead session on opus re-reads its whole context every turn | lead 1.07 B tokens (71%), avg ~455k cached tokens per turn, 2,345 turns |
| 2 | Full selftest is one ~2 min block, run inside the TDD loop | 1,053 runs in subagents, 8.7 h (avg 30 s/call) |
| 3 | Model mapping not enforced (relies on the lead) | 400/401 agents on their configured model; 1 review ran on opus |
| 4 | `board.py tokens` broken | prints "no /kanban session" for this session |
| 6 | board.py is one 9,440-line file | ~2,000 sed/grep navigation calls; 18 M sonnet cache-write tokens |
| 7 | Strict serial pipeline per card | 401 agents mostly one after another |
| 8 | A hung selftest run is not noticed: one agent waited 24.5 h on it (the only gap over 10 min in 401 agents) | explains the 22 "missing" hours; without it, subagent time is ~16 h = ~8 h model + ~10 h tools (mostly selftest) |
