"""Selftest: the skill sets a project loads, in a throwaway Claude config folder and project."""

import contextlib
import io
import json
import os
import shutil
import tempfile
import threading
import urllib.error
import urllib.request

from kanban.base import BoardError, git
from kanban.cli import run
from kanban.skillsets import planned, save_skill_sets, skill_sets, starting_context
from kanban.web import make_server

FAKE = """#!/bin/sh
echo "$PWD|$*|$KANBAN_COUNTING$KANBAN_NO_UPDATE_CHECK" >> "$FAKE_LOG"
case "$*" in *--settings*) n=21.7k;; *) n=32.2k;; esac
printf '{"result": "## Context Usage\\\\n**Tokens:** %s / 400k (8%%)"}' "$n"
"""


def _write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(data if isinstance(data, str) else json.dumps(data))


def _refused(fn, word):
    try:
        fn()
    except BoardError as e:
        assert word in str(e), str(e)
        return
    raise AssertionError("not refused: " + word)


@contextlib.contextmanager
def _machine():
    """(project, its settings.local.json, config folder): user plugins alpha, superpowers, ponytail, openkanban on; dull off; other is another project's."""
    top = os.path.realpath(tempfile.mkdtemp())
    root, home, saved = os.path.join(top, "proj"), os.path.join(top, "conf"), dict(os.environ)
    try:
        os.makedirs(root)
        git(root, "init", "-q", "-b", "main")
        entries = {}
        for name in ("alpha@m", "superpowers@m", "ponytail@m", "openkanban@openkanban", "dull@m"):
            folder = os.path.join(top, "cache", name)
            _write(os.path.join(folder, ".claude-plugin", "plugin.json"), {"name": name, "description": "About " + name})
            for skill in ("one", "two", "three", "four"):
                _write(os.path.join(folder, "skills", skill, "SKILL.md"), "x")
            entries[name] = [{"scope": "user", "installPath": folder}]
        entries["other@m"] = [{"scope": "project", "projectPath": "/elsewhere", "installPath": "/none"}]
        _write(os.path.join(home, "plugins", "installed_plugins.json"), {"plugins": entries})
        _write(os.path.join(home, "settings.json"), {"enabledPlugins": {n: n != "dull@m" for n in entries}})
        _write(os.path.join(home, "skills", "synced", "acct", "pdf", "SKILL.md"), "x")
        _write(os.path.join(home, ".claude.json"), {"claudeAiMcpEverConnected": ["claude.ai Gmail"]})
        _write(os.path.join(top, "bin", "claude"), FAKE)
        os.chmod(os.path.join(top, "bin", "claude"), 0o755)
        os.environ.update(CLAUDE_CONFIG_DIR=home, HOME=top, FAKE_LOG=os.path.join(top, "log"), PATH=os.path.join(top, "bin") + os.pathsep + os.environ["PATH"])
        yield root, os.path.join(root, ".claude", "settings.local.json"), home
    finally:
        os.environ.clear()
        os.environ.update(saved)
        shutil.rmtree(top)


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _on(root):
    return {s["id"]: s["on"] for s in skill_sets(root)}


def selftest_skillsets():
    everything = {"alpha@m": True, "superpowers@m": True, "ponytail@m": True, "openkanban@openkanban": True,
                  "claude-builtin": True, "claude-ai-skills": True, "claude-ai-connectors": True}
    with _machine() as (root, local, home):
        user_before = {f: open(os.path.join(home, f)).read() for f in ("settings.json", ".claude.json")}
        assert _on(root) == everything, _on(root)  # all ticked; what is off everywhere or another project's is not listed
        rows = {s["id"]: s for s in skill_sets(root)}
        assert "4 skills" in rows["alpha@m"]["removes"] and "Workflow" in rows["claude-builtin"]["removes"] and "Gmail" in rows["claude-ai-connectors"]["removes"], rows
        assert save_skill_sets(root, [], []) is False and not os.path.exists(local), "all ticked writes nothing"

        _write(local, {"permissions": {"allow": ["Bash(ls)"]}, "enabledPlugins": {"mine@x": True}})
        off = ["alpha@m", "claude-builtin", "claude-ai-skills", "claude-ai-connectors"]
        assert save_skill_sets(root, off, ["superpowers", "ponytail"]) is True
        got = _load(local)
        assert got["permissions"] == {"allow": ["Bash(ls)"]} and got["enabledPlugins"]["mine@x"] is True and got["enabledPlugins"]["alpha@m"] is False, got
        assert got["disableBundledSkills"] is True and got["disableWorkflows"] is True and got["syncClaudeAiSkills"] is False and got["disableClaudeAiConnectors"] is True, got
        assert git(root, "check-ignore", "-q", ".claude/settings.local.json").returncode == 0, "kept out of git"
        assert _on(root) == dict(everything, **{o: False for o in off}), "a later run shows the choice"
        assert save_skill_sets(root, off, []) is False, "the same choice again changes nothing"
        assert save_skill_sets(root, ["claude-builtin"], []) is True and _on(root) == dict(everything, **{"claude-builtin": False})
        save_skill_sets(root, [], [])
        assert _load(local) == {"permissions": {"allow": ["Bash(ls)"]}, "enabledPlugins": {"mine@x": True}}, "all back on: only setup's keys are gone"

        for name in ("superpowers@m", "ponytail@m", "openkanban@openkanban"):  # never off
            _refused(lambda: save_skill_sets(root, [name], ["superpowers", "ponytail"]), "stays on")
        _refused(lambda: save_skill_sets(root, ["nope@m"], []), "nope@m")
        _refused(lambda: save_skill_sets(root, "alpha@m", []), "list")
        # a framework picked after it was switched off comes back; a plugin that only the local file turned on gets true again
        save_skill_sets(root, ["superpowers@m"], ["none"])
        assert save_skill_sets(root, [], ["superpowers"]) and _on(root)["superpowers@m"] is True
        user = json.loads(user_before["settings.json"])
        del user["enabledPlugins"]["alpha@m"]
        _write(os.path.join(home, "settings.json"), user)
        _write(local, {"enabledPlugins": {"alpha@m": False}})
        save_skill_sets(root, [], [])
        assert _load(local)["enabledPlugins"] == {"alpha@m": True}
        _write(os.path.join(home, "settings.json"), user_before["settings.json"])

        for bad in ("{not json", "[]", '{"enabledPlugins": []}'):
            _write(local, bad)
            _refused(lambda: skill_sets(root), "left unchanged")
            _refused(lambda: save_skill_sets(root, ["alpha@m"], []), "left unchanged")
            assert open(local).read() == bad
        os.remove(local)
        os.symlink(os.path.join(home, "settings.json"), local)
        _refused(lambda: save_skill_sets(root, ["alpha@m"], []), "outside")
        os.remove(local)
        _write(local, {})
        git(root, "add", "-f", ".claude/settings.local.json")
        _refused(lambda: save_skill_sets(root, ["alpha@m"], []), "git rm --cached")
        git(root, "rm", "-q", "--cached", ".claude/settings.local.json")
        assert {f: open(os.path.join(home, f)).read() for f in user_before} == user_before, "the user's own files are never written"

        # the starting context: now, and previewed without writing
        assert starting_context(root) == "32.2k"
        assert starting_context(root, planned(root, ["alpha@m"], [])[1]) == "21.7k" and _load(local) == {}
        calls = open(os.environ["FAKE_LOG"]).read().splitlines()
        assert calls[0].startswith(root + "|") and "/context" in calls[0] and "--setting-sources user,project" in calls[1], calls
        assert calls[0].endswith("|11"), "the count takes no web Start and no update notice"

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert run(["skill-sets"], root) == 0
        assert [s["id"] for s in json.loads(out.getvalue())] == list(rows), out.getvalue()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            assert run(["skill-sets", "set", "alpha@m", "--keep", "ponytail"], root) == 0
        assert "alpha" in out.getvalue() and "32.2k" in out.getvalue() and "estimate" in out.getvalue(), out.getvalue()
        _refused(lambda: run(["skill-sets", "set", "ponytail@m", "--keep", "ponytail"], root), "stays on")
        _write(os.path.join(os.environ["HOME"], "bin", "claude"), "#!/bin/sh\necho no\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            run(["skill-sets", "set"], root)
        assert "could not be measured" in out.getvalue() and _on(root) == everything, out.getvalue()
        _page(root, local)


def _page(root, local):
    def call(path, body=None):
        req = urllib.request.Request("http://127.0.0.1:%d%s" % (srv.server_address[1], path), headers={"X-Token": tok},
                                     data=None if body is None else json.dumps(body).encode())
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    good = {"framework": "superpowers", "tools": ["ponytail"], "models": {"orchestrator": {"model": "opus"}}}
    config = os.path.join(root, ".claude", "kanban.json")
    srv, tok = make_server(root, True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        got = call("/api/setup")[1]
        assert [s["on"] for s in got["skill_sets"]] == [True] * 7 and got["skill_error"] == "", got
        assert call("/api/context", {}) == (200, {"tokens": ""}), "no number: the page says so"
        for off, word in ((["ponytail@m"], "stays on"), (["superpowers@m"], "stays on"), (["nope"], "nope")):
            code, said = call("/api/save", dict(good, skills_off=off))
            assert code == 400 and word in said["error"] and not os.path.exists(config), (code, said)
        before = open(local).read()
        _write(local, "{broken")
        got = call("/api/setup")[1]
        assert got["skill_sets"] == [] and "left unchanged" in got["skill_error"], got
        assert call("/api/save", dict(good, skills_off=["alpha@m"]))[0] == 400 and not os.path.exists(config) and open(local).read() == "{broken"
        _write(local, before)
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            assert call("/api/save", dict(good, skills_off=["alpha@m"]))[0] == 200
        assert json.loads(said.getvalue().splitlines()[-1])["skills_off"] == ["alpha@m"] and "skills_off" not in _load(config), said.getvalue()
        assert _on(root)["alpha@m"] is False
    finally:
        srv.shutdown()
        srv.server_close()
    srv, tok = make_server(root, False)  # the board's Configuration page leaves the choice alone
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        assert "skill_sets" not in call("/api/config")[1] and call("/api/context", {})[0] == 404
    finally:
        srv.shutdown()
        srv.server_close()
