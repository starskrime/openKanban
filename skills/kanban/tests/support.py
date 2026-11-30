"""Selftest support: where the plugin's files are, and the one place that rebinds a name for a test."""
import os
import sys
import time

KANBAN_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # skills/kanban
BOARD_PY = os.path.join(KANBAN_DIR, "board.py")


def patch(name, value):
    """Rebind `name` in every kanban and tests module that holds it. The selftest was one module, so patching a global
    reached every caller; the code now imports names into many modules, and this reaches them all."""
    for mname, mod in list(sys.modules.items()):
        if mod is not None and mname.split(".")[0] in ("kanban", "tests") and name in vars(mod):
            setattr(mod, name, value)


def wait_until(cond, deadline, step=0.02):
    """Selftest helper: poll cond every step seconds; AssertionError('timed out') after deadline seconds."""
    end = time.monotonic() + deadline
    while not cond():
        assert time.monotonic() < end, "timed out"
        time.sleep(step)
