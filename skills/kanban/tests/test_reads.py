"""Selftest: the PreToolUse hook refuses an unranged Read of a large text file."""

import os
import shutil
import tempfile

from kanban.hooks import hook


def selftest_reads():
    d = os.path.realpath(tempfile.mkdtemp())
    try:
        def read(path, **kw):
            return hook(d, {"tool_name": "Read", "tool_input": dict(file_path=path, **kw)})

        big = os.path.join(d, "big.txt")
        with open(big, "w") as f:
            f.write("x\n" * 2500)
        wide = os.path.join(d, "wide.txt")
        with open(wide, "w") as f:
            f.write("y" * 210 * 1024)
        r = read(big)
        assert r and r["hookSpecificOutput"]["permissionDecision"] == "deny", r
        why = r["hookSpecificOutput"]["permissionDecisionReason"]
        assert "graphify" in why and "offset" in why and "tail" in why, why
        assert read(wide), "over 200 KB in one line is refused too"
        assert read(big, offset=1, limit=100) is None and read(big, limit=50) is None, "a ranged Read passes"
        small = os.path.join(d, "small.txt")
        with open(small, "w") as f:
            f.write("x\n" * 10)
        assert read(small) is None, "a small file passes"
        png = os.path.join(d, "shot.png")
        with open(png, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n\x00" + b"\x01" * 300 * 1024)
        assert read(png) is None, "a binary passes"
        nb = os.path.join(d, "big.ipynb")
        shutil.copy(big, nb)
        assert read(nb) is None, "a notebook passes: Read renders it by cell, offset/limit do not apply"
        assert read(os.path.join(d, "missing.txt")) is None, "a missing file is the Read tool's own error"
    finally:
        shutil.rmtree(d)
