"""kanban.tokens: part of the split of board.py."""

import glob
import json
import os
import re

from .base import BoardError


def transcript_usage(path):
    """(model, calls, tokens, contexts) of one transcript; a message id counts once, as it is logged per block."""
    seen, calls, tokens, contexts, model, sends = set(), 0, 0, [], "?", 0
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            message = row.get("message")
            if not isinstance(message, dict):
                continue
            for block in message.get("content") or []:
                sends += isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") == "SendMessage"
            if row.get("type") != "assistant" or "usage" not in message or message.get("id") in seen:
                continue
            seen.add(message.get("id"))
            used = message["usage"]
            context = sum(used.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens",
                                                     "cache_read_input_tokens"))
            calls, tokens, model = calls + 1, tokens + context + (used.get("output_tokens") or 0), message.get("model", model)
            contexts.append(context)
    return model, calls, tokens, contexts, sends


def agent_card(description):
    """The card slug in a dispatch description (`Card <slug>: ...` or `card:<slug>: ...`), else "other"."""
    found = re.match(r"\s*card[ :]\s*([\w.-]+)", description or "", re.I)
    if found:
        return found.group(1).rstrip(":")
    return "intake" if re.match(r"\s*intake\b", description or "", re.I) else "other"


def tokens(path, by_card=False):
    """The lead and its agents, per model. Agents live in <session>/subagents/."""
    def m(n):
        return "%.1fM" % (n / 1e6)
    model, calls, total, contexts, sends = transcript_usage(path)
    contexts.sort()
    median = contexts[len(contexts) // 2] if contexts else 0
    agents, cards, mismatched = {}, {}, 0
    for agent in sorted(glob.glob(os.path.join(path[:-len(".jsonl")], "subagents", "*.jsonl"))):
        a_model, _, a_tokens, _, _ = transcript_usage(agent)
        try:
            with open(agent[:-len(".jsonl")] + ".meta.json", encoding="utf-8") as f:
                meta = json.load(f)
        except (OSError, ValueError):
            meta = {}
        meta = meta if isinstance(meta, dict) else {}
        asked = meta.get("model")
        mismatched += bool(asked) and asked != "inherit" and a_model != "?" and str(asked) not in a_model
        slot = cards.setdefault(agent_card(meta.get("description")), [0, {}])
        slot[0] += 1
        per = slot[1]
        per[a_model] = per.get(a_model, 0) + a_tokens
        count, spent = agents.get(a_model, (0, 0))
        agents[a_model] = (count + 1, spent + a_tokens)
    everything = total + sum(t for _, t in agents.values()) or 1
    print("Session %s" % os.path.basename(path))
    print("lead     %-20s %4d calls  %7s  %3d%%  context median %dk, max %dk, %d SendMessage"
          % (model, calls, m(total), 100 * total // everything, median // 1000,
             (contexts[-1] if contexts else 0) // 1000, sends))
    for a_model, (count, spent) in sorted(agents.items(), key=lambda x: -x[1][1]):
        print("agents   %-20s %4d agents %7s  %3d%%" % (a_model, count, m(spent), 100 * spent // everything))
    print("total    %s" % m(everything))
    print("lead average cached context per turn: %dk" % (sum(contexts) // max(len(contexts), 1) // 1000))
    if by_card:
        for slug, (count, per) in sorted(cards.items(), key=lambda x: -sum(x[1][1].values())):
            spent = sum(per.values())
            print("card %-24s %3d agents  %s  %3d%%" % (slug, count, ", ".join(
                "%s %s" % (k, m(v)) for k, v in sorted(per.items(), key=lambda x: -x[1])), 100 * spent // everything))
        if mismatched:
            print("%d dispatch(es) ran on a different model than requested" % mismatched)


def last_kanban_session(root):
    folder = os.path.expanduser("~/.claude/projects/" + re.sub(r"[^A-Za-z0-9]", "-", root))
    files = []
    for path in glob.glob(os.path.join(folder, "*.jsonl")):
        try:
            if os.path.isfile(path):
                files.append((os.path.getmtime(path), path))
        except OSError:
            pass
    for _, path in sorted(files, reverse=True):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                if re.search(r"<command-name>/(?:[\w.-]+:)?kanban</command-name>", f.read()):
                    return path
        except OSError:
            pass
    raise BoardError("no /kanban session in %s" % folder)
