#!/usr/bin/env python3
"""The Kanban board's state, kept in the main checkout's backlog.md (its `Board:` line is the only switch).

This file is only the entry point: hooks, SKILL.md and release.sh call it as `board.py <command>`. The code lives in the kanban/ package
next to it (base, config, model, scratchpad, moves, lessons, steps, retro, story, hooks, flow, ship, metrics, tokens, cards, web, cli) and the selftest in
tests/. `board.py` with no arguments prints the command list (kanban.base.USAGE).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))

if __name__ == "__main__" and sys.argv[1:] == ["hook"]:  # on every Read and Bash: load only what it needs
    from kanban.hooks import hook_main
    sys.exit(hook_main())

from kanban.base import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    asked, BoardError, card_block, card_slug, COLUMN, common_file, git, git_retry, HEADINGS, INFLIGHT, LEGACY,
    MAX_PARALLEL, OPTIONAL_SECTIONS, project_name, read_text, RELEASE, SKELETON, top_part, USAGE, warn, write_atomic,
    _ARG, _read_json,
)
from kanban.config import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    check_setup, DEFAULTS, DONE_ITEMS, FRAMEWORKS, GATES, gitignore, init, load_config, MARKER, MODELS,
    OLD_MARKER, READY_ITEMS, release_match, RELEASES_URL, semver, set_session_model, TOOLS, update_check, UPDATES,
    uses_board, version, write_config,
)
from kanban.model import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    Board, board_lock, BOARD_LOCK_WAIT, board_locked, Card, card_slugs, LOCK_RANKS, main_checkout, save_board,
    ship_lock, SHIP_LOCK_WAIT, shipping_title, write_shipping, _board_lock_take, _BOARD_LOCKS, _order_check,
)
from kanban.scratchpad import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    gaps, scratchpad_sections, worktree_of, _card_gaps,
)
from kanban.moves import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    COLUMN_ARGS, move, move_inflight, TRANSITIONS, _move_block,
)
from kanban.lessons import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    check_lesson_text, FIX_WAVE, HIDDEN_CATEGORIES, lesson_candidate, lesson_id, LESSON_MAX, LESSON_MIN, lessons_accept,
    LESSONS_CAP, lessons_command, lessons_data, LESSONS_FILE, LESSONS_HEAD, lessons_reject, lessons_write, REJECTED_FILE,
)
from kanban.steps import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    BOARD_ROLE, branch_tip_ok, BRIEF_ROLES, done_message, done_missing, INVOKE, LEAD, NO_SKIP, read_steps, ready_missing,
    red_unresolved, RED_WORDS, ROLE_OF, STAGE_FIRST, step, step_brief, STEP_EXTRAS, STEPS, STEPS_ENFORCED_AFTER,
    steps_expected, steps_framework, steps_gate_message, steps_groups, steps_missing, steps_next, STEPS_NONE,
    steps_reminder, steps_ship_check, steps_size, _BOTH, _checklist, _is_red, _PROJECT, _reminded, _s, _section_add,
    _SMALL, _step_proof, _steps_branch, _steps_card, _steps_label, _steps_lock, _steps_missing_in, _steps_pad,
    _steps_satisfied, _steps_warning,
)
from kanban.retro import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    retro, _retro,
)
from kanban.story import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    CARD_CAP, card_story, card_timeline, changelog_section, flight_columns, followups_of, inside_docs, STORY_KEYS,
)
from kanban.hooks import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    card_identity, CARD_PREFIX, drop_lead, hook, lead_reason, LESSONS_DENY, lessons_guard, read_leads, write_lead,
    _advise, _drop_legacy_if, _lead_dir, _legacy_path, _legacy_slug, _named,
)
from kanban.flow import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    brief, hold_reason, pad_blocked, pane_data, pause, pick, plan_progress, recall, resume, session_title,
    shipped_all, shipped_entries, shipped_versions, status, _pause, _pick, _resume, _stale_pausing,
)
from kanban.ship import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    archive, default_branch, evidence, KEEP, ship, ship_version, shipped_runs, _archive, _evidence, _flight_card,
    _released_version, _ship, _ship_archive, _ship_back, _tail, _ver,
)
from kanban.metrics import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    backlog_events, flow_metrics, LIVE_COLS, METRIC_NAMES, metrics_cache_path, METRICS_COLS, metrics_command,
    metrics_events, METRICS_FEW, metrics_text, _percentile, _span,
)
from kanban.tokens import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    agent_card, last_kanban_session, tokens, transcript_usage,
)
from kanban.cards import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    add_card, add_event, add_start, approval, approve_card, board_cards, DEPENDENCY_FILES, digest, edit_card,
    events_path, find_editable, followup_card, hold_card, listener_alive, LISTENER_FRESH, move_card, notify,
    NOTIFY_CAP, NOTIFY_EVENTS, notify_log, remove_card, remove_card_any, require_clean, unread_events, _approval,
    _bell, _desktop,
)
from kanban.web import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    GRAPH_CSP, graph_page, live_pid, make_server, pid_file, POST_CAP, serve, SETUP_IDLE, STATIC, url_file,
    wait_setup, WEB, web_url,
)
from kanban.cli import (  # noqa: F401  re-exported for the tools and tests that use `board.<name>`
    cleanup, main, run,
)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
