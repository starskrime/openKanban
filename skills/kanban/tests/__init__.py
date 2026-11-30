"""The selftest of board.py, in the order it always ran: `board.py selftest` calls selftest()."""

from .test_archive_steps import check_09_board_data_slugs_quote_prompt_ship, check_10_setup, check_11_archive_takes_the_steps_lock_the_h
from .test_board_basics import check_00_setup, check_01_setup, check_02_an_on_disk_phase_edit_pause_now_co
from .test_gates_metrics import check_12_definition_of_ready_gate_before_bu, check_13_card_story_and_archive_regressions
from .test_git_safety import check_14_web_moves_carry_a_whole_card_sub_c, check_15_1_pause_now_with_claude_s_uncommit, check_16_cleanup_branch_a_merged_feature_br, check_17_1_merged_local_branch_worktree_bra
from .test_locks import selftest_board_lock, selftest_parallel_claims, selftest_parallel_lock_order, selftest_parallel_setting
from .test_moves import selftest_inflight, selftest_move
from .test_parallel import selftest_parallel_hook, selftest_parallel_pause, selftest_parallel_pick, selftest_parallel_real_state, selftest_parallel_ship, selftest_parallel_status, selftest_parallel_web
from .test_paths import selftest_paths
from .test_tokens import selftest_tokens
from .test_web_server import check_03_web_a_real_server_on_an_ephemeral, check_04_setup, check_05_setup, check_06_the_url_file_a_board_server_writes, check_07_setup, check_08_setup


def selftest():
    alpha, denies, do, g, here, read, root, sample, shutil, write = check_00_setup()
    try:
        alpha, d, note, path, sample, tool_run, tree = check_01_setup(alpha, denies, do, g, here, read, root, sample, shutil, write)
        check_02_an_on_disk_phase_edit_pause_now_co(do, g, here, note, path, read, root, shutil, tree, write)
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
    finally:
        shutil.rmtree(root)
    cap, git_repo, pad_names, repos, sections, to_qa = check_09_board_data_slugs_quote_prompt_ship(shutil, write)
    try:
        d, full, st_pad, st_repo = check_10_setup(cap, git_repo, pad_names, read, repos, sections, to_qa, write)
        d, r = check_11_archive_takes_the_steps_lock_the_h(cap, full, st_pad, st_repo, write)
        d, r, urllib = check_12_definition_of_ready_gate_before_bu(cap, git_repo, read, write)
    finally:
        for r in repos:
            shutil.rmtree(r)
    check_13_card_story_and_archive_regressions(cap, read, sample, shutil, write)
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
    selftest_parallel_setting()
    selftest_board_lock()
    selftest_parallel_lock_order()
    selftest_parallel_claims()
    selftest_parallel_hook()
    selftest_parallel_pick()
    selftest_parallel_status()
    selftest_parallel_web()
    selftest_parallel_ship()
    selftest_parallel_real_state()
    selftest_parallel_pause()
    selftest_inflight()
    selftest_move()
    selftest_paths()
    selftest_tokens()
    print("board.py: selftest passed")
    return 0
