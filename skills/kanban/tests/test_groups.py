"""The group dispatch of `board.py selftest`: list, an unknown group, one named group."""
import subprocess
import sys

from .support import BOARD_PY


def selftest_groups():
    def run(*args):
        p = subprocess.run([sys.executable, BOARD_PY, "selftest"] + list(args), universal_newlines=True,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return p.returncode, p.stdout

    code, out = run("list")
    names = [line.split()[0] for line in out.splitlines()]
    assert code == 0 and "web" in names and "groups" in names and len(out.splitlines()) == len(names), out
    code, out = run("nope")
    assert code == 2 and "unknown group nope" in out and "tokens" in out, (code, out)
    code, out = run("tokens")  # a small group: only it runs, and the output names it
    assert code == 0 and out.strip().endswith("selftest passed (tokens)"), (code, out)
