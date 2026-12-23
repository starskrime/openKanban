"""kanban.cli: part of the split of board.py."""

import json
import os
import re
import select
import sys

from .base import BoardError, USAGE, git
from .cards import add_card, approval, approve_card, followup_card, move_card, notify, unread_events
from .config import FRAMEWORKS, TOOLS, UPDATES, claude_md, gitignore, init, load_config, set_session_model, update_check, uses_board, version
from .flow import card_brief, compact_instructions, pane_data, pause, pick, recall, resume, session_title, status
from .hooks import hook, read_leads, write_lead
from .lessons import lessons_command
from .metrics import metrics_command
from .model import Board, card_slugs, main_checkout
from .moves import move
from .watch import agent_start, agent_stop, watch_command
from .retro import retro
from .run import run_retro, run_review
from .scratchpad import gaps, worktree_of
from .review import reviewed
from .ship import archive, default_branch, evidence, release_run, ship
from .state import task
from .steps import ready_missing, step, step_brief, steps_gate_message
from .tokens import last_kanban_session, tokens
from .web import serve, web_url


def cleanup(root, branch, check=False):
    """Remove a merged branch's worktree, local branch and origin branch, then verify nothing is left."""
    if branch.startswith("-") or git(root, "check-ref-format", "--branch", branch).returncode:
        print("ERROR: not a usable branch name: %s" % branch)
        return 1
    ref = "refs/heads/" + branch

    def fail(msg, r=None):
        print("ERROR: " + msg + (": " + r.stderr.strip() if r is not None and r.stderr.strip() else ""))
        return 1

    def remote_sha():
        out = git(root, "ls-remote", "origin", ref).stdout.split()
        return out[0] if out and len(out) > 1 and out[1] == ref else ""

    def leftovers():
        left = []
        if git(root, "rev-parse", "--verify", "-q", ref).returncode == 0:
            left.append("local branch " + branch)
        path = None
        for line in git(root, "worktree", "list", "--porcelain").stdout.splitlines():
            if line.startswith("worktree "):
                path = line[9:]
            elif line == "branch " + ref:
                left.append("worktree " + path)
        if remote_sha():
            left.append("origin branch " + branch)
        return left

    if not check:
        base = default_branch(root)
        if not base:
            return fail("no default branch found (origin/HEAD, main, master); nothing was touched")
        if branch == base:
            return fail("%s is the default branch; nothing was touched" % branch)
        if git(root, "symbolic-ref", "-q", "HEAD").stdout.strip() == ref:
            return fail("%s is checked out in the main checkout; nothing was touched" % branch)
        sha = git(root, "rev-parse", "--verify", "-q", ref).stdout.strip()
        if not sha:
            return fail("no local branch %s; nothing was touched" % branch)
        if git(root, "merge-base", "--is-ancestor", ref, "refs/heads/" + base).returncode:
            return fail("%s is not merged into %s; nothing was touched" % (branch, base))
        git(root, "worktree", "prune")
        wts = [l[9:] for l in leftovers() if l.startswith("worktree ")]
        for wt in wts:
            if git(wt, "status", "--porcelain").stdout.strip():
                return fail("%s has uncommitted changes; nothing was removed" % wt)
        rsha = remote_sha()
        if rsha:
            r = git(root, "fetch", "origin", base)
            if r.returncode:
                return fail("git fetch origin %s failed" % base, r)
            # in base itself, or only as rebased copies (git cherry: every remote-only commit has a "-" twin in base)
            up = "refs/remotes/origin/" + base
            if git(root, "merge-base", "--is-ancestor", rsha, up).returncode and \
                    git(root, "merge-base", "--is-ancestor", rsha, "refs/heads/" + base).returncode and \
                    any(l.startswith("+") for l in git(root, "cherry", up, rsha).stdout.splitlines()):
                print("ERROR: origin/%s has commits not in %s; nothing was touched" % (branch, base))
                return 1
        for wt in wts:
            r = git(root, "worktree", "remove", wt)
            if r.returncode:
                return fail("git worktree remove failed", r)
        r = git(root, "update-ref", "-d", ref, sha)
        if r.returncode:
            return fail("could not delete local branch", r)
        if rsha:
            r = git(root, "push", "origin", "--force-with-lease=%s:%s" % (ref, rsha), ":" + ref)
            if r.returncode:
                return fail("could not delete origin branch", r)
        git(root, "worktree", "prune")
    left = leftovers()
    if left:
        print("Left behind: " + "; ".join(left))
        return 1
    print("Clean: no worktree or branch left for %s." % branch)
    return 0


def run(args, root):
    command = args[0] if args else "status"
    if args == ["init"]:
        return init(root)
    if args[:1] == ["serve"]:
        return serve(root, args[1:])
    if args in (["web-url"], ["web-url", "--open"]):
        return web_url(root, bool(args[1:]))
    if command == "cleanup" and len(args) in (2, 3) and args[2:] in ([], ["--check"]):
        return cleanup(root, args[1], check=bool(args[2:]))
    if command == "archive" and len(args) in (2, 4) and args[2:3] in ([], ["--from"]):
        try:
            archive(root, args[1], args[3] if len(args) == 4 else None)
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "ship" and len(args) in (2, 4, 6) and all(a in ("--tests", "--release") for a in args[2::2]) and len(set(args[2::2])) == len(args[2::2]):
        opts = dict(zip(args[2::2], args[3::2]))
        try:
            ship(root, args[1], opts.get("--tests"), opts.get("--release"))
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "release" and len(args) in (1, 3, 5) and all(a in ("--tests", "--release") for a in args[1::2]) and len(set(args[1::2])) == len(args[1::2]):
        opts = dict(zip(args[1::2], args[2::2]))
        try:
            release_run(root, opts.get("--release"), opts.get("--tests"))
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "move" and len(args) == 3:
        try:
            if args[2] == "top":
                move_card(root, args[1], "backlog-top")
                print("Moved %s to the top of Backlog." % args[1])
                return 0
            move(root, args[1], args[2])
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "task" and len(args) >= 2:
        try:
            task(root, args[1], args[2:])
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "evidence" and len(args) >= 2:
        opts, i = {"--tests": [], "--result": [], "--check": []}, 2
        while i + 1 < len(args) and args[i] in opts:
            opts[args[i]].append(args[i + 1])
            i += 2
        if i != len(args) or len(opts["--tests"]) != 1 or len(opts["--result"]) != 1:
            print('ERROR: usage: board.py evidence <slug> --tests "<cmd>" --result "<line>" [--check "<criterion> :: <proof>"]...')
            return 1
        try:
            evidence(root, args[1], opts["--tests"][0], opts["--result"][0], opts["--check"])
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "step" and len(args) >= 2:
        opts, i, name = {"--note": "", "--skip": "", "--adopt": "", "--skip-planning": ""}, 2, ""
        if i < len(args) and not args[i].startswith("--"):
            name, i = args[i], i + 1
        red = False
        while i < len(args) and (args[i] == "--red" or (args[i] in opts and i + 1 < len(args))):
            if args[i] == "--red":
                red, i = True, i + 1
            else:
                opts[args[i]], i = args[i + 1], i + 2
        if i != len(args) or not (name or opts["--skip-planning"]):
            print('ERROR: usage: board.py step <slug> <name> [--note T] [--skip WHY] [--red] [--adopt a,b] [--skip-planning WHY]')
            return 1
        try:
            print(step(root, args[1], name, opts["--note"], opts["--skip"], opts["--adopt"], opts["--skip-planning"], red))
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "brief" and (len(args) == 2 or args[2:] == ["--restart"]):
        try:
            print(card_brief(Board(root), args[1], len(args) == 3))
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "reviewed" and len(args) == 2:
        try:
            reviewed(root, args[1])
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "brief" and len(args) in (3, 5) and args[3:4] in ([], ["--role"]):
        try:
            print(step_brief(root, args[1], args[2], args[4] if len(args) == 5 else None))
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "retro" and len(args) >= 2:
        opts, i = {"--line": [], "--candidate": []}, 2
        while i + 1 < len(args) and args[i] in opts:
            opts[args[i]].append(args[i + 1])
            i += 2
        if i != len(args) or len(opts["--line"]) != 1:
            print('ERROR: usage: board.py retro <slug> --line "<what slowed us>" [--candidate "<lesson>"]...')
            return 1
        try:
            retro(root, args[1], opts["--line"][0], opts["--candidate"])
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "lessons":
        return lessons_command(root, args[1:])
    if command == "notify" and len(args) >= 3 and len(args) % 2 == 1 and all(a in ("--detail", "--slug") for a in args[3::2]) \
            and len(set(args[3::2])) == len(args[3::2]):
        opts = dict(zip(args[3::2], args[4::2]))
        try:
            notify(root, args[1], args[2], opts.get("--detail", ""), slug=opts.get("--slug", ""))
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "approval" and len(args) in (3, 5) and args[3:4] in ([], ["--why"]):
        try:
            code, said = approval(root, args[1], args[2], args[4] if len(args) == 5 else "")
        except BoardError as e:
            print("ERROR: %s" % e)
            return 2
        if said:
            print(said)
        return code
    if command == "add" and len(args) >= 2:
        rest, opts = args[1:], {}
        for flag in ("--title", "--follow-up", "--kind", "--after"):
            if flag in rest[:-1]:
                i = rest.index(flag)
                opts[flag], rest = rest[i + 1], rest[:i] + rest[i + 2:]
        try:
            if "--after" in opts and "--follow-up" in opts:
                raise BoardError("--after goes without --follow-up.")
            if "--follow-up" in opts and "--title" in opts:
                raise BoardError("--title does not go with --follow-up: the follow-up sets the title.")
            if "--follow-up" in opts:
                print("Added: %s." % followup_card(root, opts["--follow-up"], opts.get("--kind"), " ".join(rest)))
            elif "--kind" in opts:
                raise BoardError("--kind goes with --follow-up.")
            else:
                print("Added: %s." % add_card(root, opts.get("--title", ""), " ".join(rest), after=opts.get("--after", "")))
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        return 0
    if command == "metrics":
        return metrics_command(root, args[1:])
    if command == "watch":
        return watch_command(root, args[1:])
    if args == ["run-review"]:
        return run_review(root)
    if args == ["run-retro"]:
        return run_retro(root)
    if command == "approve" and len(args) == 3:
        try:
            approve_card(root, args[1], args[2], via="terminal")
        except BoardError as e:
            print("ERROR: %s" % e)
            return 1
        print("Approved %s on %s: top of Backlog." % (args[2], args[1]))
        return 0
    if command in ("config", "gitignore", "claude-md", "tools", "updates", "set-model"):
        board = None
    else:
        board = Board(root)
    if command == "status" and len(args) < 2:
        status(board)
    elif command == "pause" and args[1:] in ([], ["now"]):
        pause(board, now=args[1:] == ["now"])
    elif command == "resume" and args[1:] in ([], ["--repaired"]):
        return resume(board, repaired=bool(args[1:]))
    elif command == "resume" and len(args) in (3, 5) and args[1] == "--cards" and args[2].isdecimal() and int(args[2]) >= 1 \
            and args[3:4] in ([], ["--goal"]) and (len(args) == 3 or " ".join(args[4].split())):
        return resume(board, repaired=False, cards=int(args[2]), goal=" ".join(args[4].split()) if len(args) == 5 else "")
    elif command == "resume" and len(args) in (2, 3) and not args[1].startswith("-") and args[2:] in ([], ["--repaired"]):
        return resume(board, repaired=bool(args[2:]), slug=args[1])
    elif args == ["pick"]:
        return pick(board)
    elif command == "gate" and len(args) <= 2:
        flight = card_slugs(board)
        if len(args) == 2:
            flight = [f for f in flight if f[2] == args[1]]
            if not flight:
                print("no card in flight with the slug %s (in flight: %s)" % (args[1], ", ".join(sl for _, _, sl in card_slugs(board)) or "none"))
                return 1
        changed = unread_events(root)
        if len(board.inflight_all()) > board.limit:
            print("WARNING: more than one card in flight")
        results = []
        for card, column, slug in flight or [(None, "", None)]:
            reason = board.stop_reason(slug) or board.pad_reason(slug)
            extra = ""
            if not reason and card:
                extra = steps_gate_message(root, slug, board)
                if extra.startswith("Missing step"):
                    reason, extra = extra, ""
            if not reason and card and card.field("Phase").startswith("build"):
                unmet = ready_missing(board, card)
                if unmet:
                    reason = "Not ready: " + "; ".join(r for _, r in unmet)
            tag = "%s: " % slug if len(flight) > 1 else ""
            results.append((reason, "".join(tag + l + "\n" for l in extra.split("\n") if l) if extra else "",
                            tag + (reason or "Go on." + (" The card is in %s." % column if card else "")
                                  + (" The board is pausing: finish this card." if card and board.state == "pausing" else ""))))
        print((changed + "\n" if changed else "") + "".join(e for _, e, _ in results) + "\n".join(m for _, _, m in results))
        return 1 if any(r for r, _, _ in results) else 0
    elif command == "tokens" and len(args) <= 3 and "--card" in args[1:2] + args[2:3]:
        rest = [a for a in args[1:] if a != "--card"]
        tokens(rest[0] if rest else last_kanban_session(root), by_card=True)
    elif command == "tokens" and len(args) <= 2:
        tokens(args[1] if len(args) == 2 else last_kanban_session(root))
    elif args == ["config"]:
        print(json.dumps(load_config(root), indent=2))
    elif args == ["tools"]:
        print(json.dumps(TOOLS, indent=2))
    elif args == ["updates"]:
        print(json.dumps(UPDATES, indent=2))
    elif command == "set-model" and len(args) == 2:
        if args[1] == "inherit":
            print("Nothing to set: inherit means the session keeps its own model.")
            return 0
        if not re.fullmatch(r"(opus|sonnet|haiku|default|opusplan|claude-[a-z0-9-]+)(\[1m\])?", args[1]):
            print("Not a model: %s. Use opus, sonnet, haiku, default, opusplan or a full claude-* id (optionally with [1m])." % args[1])
            return 1
        set_session_model(root, args[1])
    elif command == "gitignore" and len(args) in (2, 3) and args[1] in FRAMEWORKS and args[2:] in ([], ["--graphify"]):
        gitignore(root, args[1], len(args) == 3)
    elif args == ["claude-md"]:
        claude_md(root)
    elif args == ["recall"]:
        recall(board)
    elif args == ["json"]:
        print(json.dumps(pane_data(board)))
    elif args == ["verify"]:
        found = gaps(board)
        flight = card_slugs(board)
        if flight and (board.limit > 1 or len(flight) > 1):
            leads = read_leads(root)
            for card, _, sl in flight:
                branch = card.field("Branch")
                tree = worktree_of(root, branch) if branch else ""
                mine = [g.split(": ", 1)[1] if g.startswith(sl + ": ") else g for g in gaps(board, sl)]
                print("%s: claim %s, worktree %s, branch %s, scratchpad %s%s" % (
                    sl, "yes" if sl in leads else "no",
                    (tree if tree and os.path.isdir(tree) else "missing") if branch else "none",
                    branch or "none",
                    (card.scratchpad if os.path.isfile(os.path.join(root, card.scratchpad)) else card.scratchpad + " missing") if card.scratchpad else "none",
                    "; " + "; ".join(mine) if mine else ""))
        else:
            print("\n".join("- " + g for g in found) or "Nothing would be lost.")
        return 1 if found else 0
    else:
        print(USAGE)
        return 64
    return 0


def main(args):
    if args[:1] == ["selftest"]:
        from tests import selftest  # only this command needs the tests/ package
        return selftest(args[1:])
    if args == ["version"]:
        print(version())
        return 0
    if args == ["hook"]:
        # Any failure to find a board means no board: allow. Only a real board (backlog.md with a Board: line)
        # that cannot be read fails closed (exit 2 blocks the call).
        try:
            root = main_checkout()
            if not uses_board(root):
                return 0  # a plugin hook fires in every project: only boards are gated
        except Exception:
            return 0  # no git, not a repo, no backlog.md, unreadable file: no board here
        try:
            denied = hook(root, json.load(sys.stdin))
        except Exception as e:
            print("kanban board unreadable, so this is blocked: %s" % e, file=sys.stderr)
            return 2
        if denied:
            print(json.dumps(denied))
        return 0
    if args in (["agent-start"], ["agent-stop"]):
        # Fails open: a lost hand-over is never worth holding an agent.
        try:
            root = main_checkout()
            call = json.load(sys.stdin)
            said = (agent_start(root) if args == ["agent-start"] else agent_stop(root, call)) if uses_board(root) else None
            if said:
                print(json.dumps(said))
        except Exception:
            pass
        return 0
    if args == ["update-check"]:
        msg = update_check()
        if msg:
            print(json.dumps({"systemMessage": msg, "hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": msg}}))
        return 0
    if args == ["title"]:
        # Fails open: a title is never worth blocking a prompt.
        try:
            root = main_checkout()
            if not uses_board(root):
                return 0
            try:
                d = json.loads(sys.stdin.read() or "{}") if select.select([sys.stdin], [], [], 2)[0] else {}
                board = Board(root)
                if (isinstance(d, dict) and d.get("session_id") and board.doing and re.match(
                        r"/(?:[\w.-]+:)?kanban\s+(resume|start|continue)\b", str(d.get("prompt") or "").strip(), re.I)):
                    write_lead(root, board.doing.title, d["session_id"])
            except Exception:
                pass
            out = {"hookEventName": "UserPromptSubmit", "sessionTitle": session_title(Board(root))}
            changed = unread_events(root)
            if changed:
                out["additionalContext"] = changed
            print(json.dumps({"hookSpecificOutput": out}))
        except Exception:
            pass
        return 0
    if args == ["recall", "--compact-instructions"]:
        # PreCompact: plain stdout becomes the compaction instructions; fails open and silent like recall.
        try:
            root = main_checkout()
            if uses_board(root):
                compact_instructions(Board(root))
        except Exception:
            pass
        return 0
    if args == ["recall"]:
        # Fails open and silent, like title: no board here, nothing to recall.
        try:
            root = main_checkout()
            if uses_board(root):
                recall(Board(root))
        except Exception:
            pass
        return 0
    try:
        return run(args, main_checkout())
    except BoardError as e:
        print("board.py: %s" % e)
        return 2
