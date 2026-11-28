# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-11-28

### Added
- The `/kanban` skill: works a project's `backlog.md` board one card at a time (WIP 1) through size, spec, isolate, build, review and ship; pause, pause now, resume, status.
- `/kanban setup`: per-project, interactive choice and install of the latest Superpowers, GitHub Spec Kit or BMAD Method (or none); optional graphify; test command and ship steps.
- Framework flows for Superpowers, Spec Kit, BMAD and no framework, with the board's review limits and model table.
- `.claude/kanban.json` per-project config; `board.py config`, `init`, `gitignore` and `version` commands.
- Pause gate hooks (`PreToolUse`, `UserPromptSubmit`, `SessionStart` after compaction).
- `scripts/release.sh` for versioned releases.
