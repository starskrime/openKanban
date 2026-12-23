"""Selftest: board.py tokens."""

import json
import os
import re
import sys
import tempfile

from kanban.tokens import agent_card, card_tokens, last_kanban_session, tokens


def selftest_tokens():
    """A /kanban:kanban session with two cards' agents and one mismatched model; the real transcripts, if any."""
    import shutil, io
    d = os.path.realpath(tempfile.mkdtemp())

    def write(path, rows):
        with open(path, "w", encoding="utf-8") as f:
            f.write(json.dumps(rows) if isinstance(rows, dict) else "".join(json.dumps(r) + "\n" for r in rows))

    def turn(i, model, ctx, out):
        return {"type": "assistant", "message": {"id": "m%d" % i, "model": model, "content": [],
                "usage": {"input_tokens": ctx, "output_tokens": out}}}

    def capture(*a, **k):
        old, sys.stdout = sys.stdout, io.StringIO()
        try:
            tokens(*a, **k)
            return sys.stdout.getvalue()
        finally:
            sys.stdout = old

    try:
        session = os.path.join(d, "s.jsonl")
        write(session, [{"type": "user", "message": {"content": "<command-name>/kanban:kanban</command-name>"}},
                        turn(1, "claude-opus-5-5", 100000, 1000), turn(2, "claude-opus-5-5", 200000, 1000)])
        sub = os.path.join(d, "s", "subagents")
        os.makedirs(sub)
        for name, desc, ask, model, ctx in (("a1", "Card alpha: build", "sonnet", "claude-sonnet-5-5", 400000),
                                            ("a2", "card:beta: review", "opus", "claude-opus-5-5", 200000),
                                            ("a3", "Card alpha: fix", "sonnet", "claude-opus-5-5", 100000)):
            write(os.path.join(sub, name + ".jsonl"), [turn(1, model, ctx, 0)])
            write(os.path.join(sub, name + ".meta.json"), {"description": desc, "model": ask})
        out = capture(session, by_card=True)
        for want in ("average cached context per turn: 150k", "1 dispatch(es) ran on a different model"):
            assert want in out, "tokens --card missing %r in:\n%s" % (want, out)
        assert re.search(r"card alpha\s+2 agents  claude-sonnet-5-5 0.4M, claude-opus-5-5 0.1M\s+49%", out), out
        assert re.search(r"card beta\s+1 agents  claude-opus-5-5 0.2M\s+19%", out), out
        assert "total    1.0M" in out, out
        assert "card " not in capture(session)
        for text, slug in (("Card S fix wave: implement", "S"), ("Card J T3: x", "J"), ("card:slug: x", "slug"),
                           ("intake: size it", "intake"), ("misc", "other")):
            assert agent_card(text) == slug, (text, agent_card(text))
        # last_kanban_session reads the plugin form
        home = os.environ.get("HOME")
        os.environ["HOME"] = d
        try:
            root = os.path.join(d, "repo")
            folder = os.path.join(d, ".claude", "projects", re.sub(r"[^A-Za-z0-9]", "-", root))
            os.makedirs(folder)
            shutil.copytree(os.path.join(d, "s"), os.path.join(folder, "s"))
            assert card_tokens(root, ["alpha", "gamma"], 0) == {"alpha": 500000} and card_tokens(root, []) == {}
            live = os.path.join(folder, "s", "subagents", "a1.jsonl")
            with open(live, "a", encoding="utf-8") as f:
                f.write(json.dumps(turn(2, "claude-sonnet-5-5", 7, 3)) + "\n")
            assert card_tokens(root, ["alpha", "gamma"], 60) == {"alpha": 500000}, "asked again at once: not read again"
            assert card_tokens(root, ["alpha", "gamma"], 0) == {"alpha": 500010}, "a growing transcript is counted again"
            shutil.copy(session, os.path.join(folder, "s.jsonl"))
            assert last_kanban_session(root) == os.path.join(folder, "s.jsonl")
        finally:
            os.environ["HOME"] = home
    finally:
        shutil.rmtree(d, ignore_errors=True)
