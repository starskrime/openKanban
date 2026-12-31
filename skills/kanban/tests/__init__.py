"""The selftest of board.py, in the order it always ran: `board.py selftest` calls selftest(), `selftest <group>` only the named groups."""

from .test_archive_steps import check_09_board_data_slugs_quote_prompt_ship, check_10_setup, check_11_archive_takes_the_steps_lock_the_h
from .test_board_basics import check_00_setup, check_01_setup, check_02_an_on_disk_phase_edit_pause_now_co
from .test_gates_metrics import check_12_definition_of_ready_gate_before_bu, check_13_card_story_and_archive_regressions
from .test_git_safety import check_14_web_moves_carry_a_whole_card_sub_c, check_15_1_pause_now_with_claude_s_uncommit, check_16_cleanup_branch_a_merged_feature_br, check_17_1_merged_local_branch_worktree_bra
from .test_groups import selftest_groups
from .test_limits import selftest_limit_time_and_faults, selftest_limits, selftest_looks, selftest_reuse, selftest_saving, selftest_taken_out, selftest_third_stop, selftest_ui_minutes, selftest_unnamed_agents
from .test_locks import selftest_board_lock, selftest_lead_agent_calls, selftest_parallel_claims, selftest_parallel_lock_order, selftest_parallel_setting
from .test_moves import selftest_move
from .test_parallel import selftest_parallel_hook, selftest_parallel_pause, selftest_parallel_pick, selftest_parallel_real_state, selftest_parallel_recall, selftest_parallel_run_n, selftest_parallel_ship, selftest_parallel_status, selftest_parallel_web
from .test_paths import selftest_paths
from .test_reads import selftest_reads
from .test_scrum import selftest_scrum
from .test_skillsets import selftest_skillsets
from .test_watch import selftest_agent_hooks, selftest_watch, selftest_watch_stuck
from .test_tokens import selftest_tokens
from .test_web_server import check_03_web_a_real_server_on_an_ephemeral, check_04_setup, check_05_setup, check_06_the_url_file_a_board_server_writes, check_07_setup, check_08_setup


GROUPS = {
    "board": "the board file: init, phases, edits, pause, status",
    "web": "the board web server and its URL file",
    "archive": "board data, slugs, ship, and archive taking the steps lock",
    "gates": "the definition-of-ready gate, card story and archive regressions",
    "git": "web moves, pause-now, cleanup of merged branches and worktrees",
    "locks": "the parallel setting, board lock, lock order, claims and card-lead calls",
    "parallel": "parallel hook, pick, status, web, pause",
    "ship": "board.py ship: retest, versions, release, the Shipped entry and the moved history",
    "moves": "card moves between phases",
    "paths": "where the plugin finds its files and the board",
    "tokens": "token and cost accounting",
    "scrum": "the Goal line, run goal, run review, run retro, SLE and work item age",
    "skillsets": "the skill sets setup switches on and off for one project",
    "watch": "the stuck check: heartbeat, watch verdicts, pane data",
    "limits": "a card agent is not reused, a card stops at its token or time limit, and its UI checks at theirs",
    "reads": "the hook refusing an unranged Read of a large file",
    "groups": "this group dispatch (selftest list, unknown group, one named group)",
}
_SIMPLE = [
    ("locks", [selftest_parallel_setting, selftest_board_lock, selftest_parallel_lock_order, selftest_parallel_claims, selftest_lead_agent_calls]),
    ("parallel", [selftest_parallel_hook, selftest_parallel_recall, selftest_parallel_pick, selftest_parallel_status, selftest_parallel_web,
                  selftest_parallel_real_state, selftest_parallel_pause, selftest_parallel_run_n]),
    ("ship", [selftest_parallel_ship]),
    ("moves", [selftest_move]),
    ("paths", [selftest_paths]),
    ("tokens", [selftest_tokens]),
    ("scrum", [selftest_scrum]),
    ("skillsets", [selftest_skillsets]),
    ("watch", [selftest_watch, selftest_watch_stuck, selftest_agent_hooks]),
    ("limits", [selftest_reuse, selftest_unnamed_agents, selftest_saving, selftest_looks, selftest_third_stop, selftest_taken_out, selftest_ui_minutes, selftest_limits, selftest_limit_time_and_faults]),
    ("reads", [selftest_reads]),
    ("groups", [selftest_groups]),
]


def selftest(names=()):
    """Run the named groups (all when none). An unknown name prints the list and returns 2."""
    if names == ["list"]:
        for k, v in GROUPS.items():
            print("%-9s %s" % (k, v))
        return 0
    bad = [n for n in names if n not in GROUPS]
    if bad:
        print("board.py selftest: unknown group %s; groups:" % " ".join(bad))
        selftest(["list"])
        return 2
    return _run(set(names) or set(GROUPS))


def _run(want):
    import urllib.error
    import urllib.request

    # Setup is shared: check_00 is cheap (helpers, temp root); check_01 only the groups that read its values.
    alpha, denies, do, g, here, read, root, sample, shutil, write = check_00_setup()
    try:
        if want & {"board", "web"}:
            alpha, d, note, path, sample, tool_run, tree = check_01_setup(alpha, denies, do, g, here, read, root, sample, shutil, write)
        if "board" in want:
            check_02_an_on_disk_phase_edit_pause_now_co(do, g, here, note, path, read, root, shutil, tree, write)
        if "web" in want:
            _web(alpha, g, here, read, sample, shutil, tool_run, write)
    finally:
        shutil.rmtree(root)
    if want & {"archive", "gates", "git"}:
        cap, git_repo, pad_names, repos, sections, to_qa = check_09_board_data_slugs_quote_prompt_ship(shutil, write)
        try:
            if "archive" in want:
                d, full, st_pad, st_repo = check_10_setup(cap, git_repo, pad_names, read, repos, sections, to_qa, write)
                d, r = check_11_archive_takes_the_steps_lock_the_h(cap, full, st_pad, st_repo, write)
            if "gates" in want:
                d, r, urllib = check_12_definition_of_ready_gate_before_bu(cap, git_repo, read, write)
        finally:
            for r in repos:
                shutil.rmtree(r)
        if "gates" in want:
            check_13_card_story_and_archive_regressions(cap, read, sample, shutil, write)
        if "git" in want:
            _git(cap, git_repo, here, read, shutil, urllib, write)
    for name, fns in _SIMPLE:
        if name in want:
            for fn in fns:
                fn()
    print("board.py: selftest passed" + ("" if want == set(GROUPS) else " (%s)" % " ".join(sorted(want))))
    return 0


def _web(alpha, g, here, read, sample, shutil, tool_run, write):
    urllib, web = check_03_web_a_real_server_on_an_ephemeral()
    try:
        call, raw, srv, tok = check_04_setup(g, sample, urllib, web, write)
        try:
            r = check_05_setup(alpha, call, g, raw, read, sample, shutil, srv, tok, web, write)
            cr = check_06_the_url_file_a_board_server_writes(call, here, read, shutil, tool_run, web, write)
            try:
                r = check_07_setup(call, cr, read, write)
            finally:
                shutil.rmtree(cr)
        finally:
            srv.shutdown()
            srv.server_close()
        check_08_setup(call, raw, read, shutil, web, write)
    finally:
        shutil.rmtree(web)


def _git(cap, git_repo, here, read, shutil, urllib, write):
    add_draft, draft, head_backlog, mini, repos, run_in, safe_repo = check_14_web_moves_carry_a_whole_card_sub_c(read, shutil, write)
    try:
        repo = check_15_1_pause_now_with_claude_s_uncommit(add_draft, draft, head_backlog, mini, read, run_in, safe_repo, urllib, write)
    finally:
        for repo in repos:
            shutil.rmtree(repo)
    cl_branch, cl_dirs, cl_git, cl_local, cl_merge, cl_repo, cl_run, cl_worktree_count = check_16_cleanup_branch_a_merged_feature_br(here, write)
    try:
        d = check_17_1_merged_local_branch_worktree_bra(cap, cl_branch, cl_git, cl_local, cl_merge, cl_repo, cl_run, cl_worktree_count, git_repo, here, read, shutil, write)
    finally:
        for d in cl_dirs:
            shutil.rmtree(d, ignore_errors=True)
