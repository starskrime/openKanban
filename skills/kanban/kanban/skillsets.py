"""kanban.skillsets: which skill sets this project loads. It reads what is installed and writes only the project's .claude/settings.local.json."""

import copy
import glob
import json
import os
import re
import shutil
import subprocess
import tempfile

from .base import BoardError, _read_json, git, write_atomic
from .config import ignore, load_config, read_settings
from .skills import claude_home, installed_plugins

LOCAL = ".claude/settings.local.json"


def _value(settings, path):
    for key in path:
        settings = settings.get(key) if isinstance(settings, dict) else None
    return settings


def _some(names):
    return ", ".join(names[:3]) + (" and %d more" % (len(names) - 3) if len(names) > 3 else "")


def _plugin_removes(folder, manifest):
    """In words, what leaves the context with this plugin."""
    names = [os.path.basename(os.path.dirname(p)) for p in sorted(glob.glob(os.path.join(glob.escape(folder), "skills", "*", "SKILL.md")))]
    parts = ["%d skill%s (%s)" % (len(names), "" if len(names) == 1 else "s", _some(names))] if names else []
    for kind, word in (("commands", "command"), ("agents", "agent")):
        n = len(glob.glob(os.path.join(glob.escape(folder), kind, "*.md")))
        parts += ["%d %s%s" % (n, word, "" if n == 1 else "s")] if n else []
    if "hooks" in manifest or os.path.isfile(os.path.join(folder, "hooks", "hooks.json")):
        parts.append("what it does by itself in a session (hooks)")
    if "mcpServers" in manifest or os.path.isfile(os.path.join(folder, ".mcp.json")):
        parts.append("its connections to other tools (MCP)")
    return ", ".join(parts) or "everything this plugin adds"


def _sets(root):
    """(the local settings, the lower settings files, the sets). Listed: a set that is on here, or that the local file switched off."""
    path = os.path.join(root, LOCAL)
    if not os.path.realpath(path).startswith(os.path.realpath(root) + os.sep):
        raise BoardError(LOCAL + " links to a file outside this project; left unchanged")
    if git(root, "ls-files", "--error-unmatch", "--", LOCAL).returncode == 0:
        raise BoardError("%s is committed to git, so a change would reach everyone in the project; left unchanged. Take it out with `git rm --cached %s`, then run setup again" % (LOCAL, LOCAL))
    local = read_settings(root, "settings.local.json")
    if not isinstance(local.get("enabledPlugins", {}), dict):
        raise BoardError(LOCAL + " has an enabledPlugins that is not an object; left unchanged")
    home = claude_home()
    lower = [_read_json(os.path.join(root, ".claude", "settings.json")) or {}, _read_json(os.path.join(home, "settings.json")) or {}]
    plugins = {name: paths[0] for name, paths in installed_plugins(root).items() if paths}
    sets = []

    def add(ident, name, about, removes, *writes):
        """writes: (path in the settings, value that switches the set off); the first one says whether it is on."""
        where, off = writes[0]
        found = [v for v in (_value(s, where) for s in [local] + lower) if v is not None]
        on = bool(found and found[0]) if where[0] == "enabledPlugins" else not found or found[0] is not off
        if on or _value(local, where) is off:
            sets.append({"id": ident, "name": name, "about": about, "removes": removes, "on": on,
                         "plugin": ident.split("@")[0] if "@" in ident else "", "writes": writes})

    for ident, folder in sorted(plugins.items()):
        manifest = _read_json(os.path.join(folder, ".claude-plugin", "plugin.json")) or {}
        add(ident, ident.split("@")[0], str(manifest.get("description") or ""), _plugin_removes(folder, manifest), (("enabledPlugins", ident), False))
    names = [s["name"] for s in sets]
    for s in sets:  # the same plugin from two marketplaces
        s["name"] = s["id"] if names.count(s["name"]) > 1 else s["name"]
    # Without its workflow-authoring skill the Workflow tool loads 6.6k more tokens of instructions than the skills save, so they go together (measured with 2.1.358).
    add("claude-builtin", "Claude's built-in skills", "Come with Claude Code: code review, charts, settings help and more.",
        "all of them, and the Workflow tool (many agents run from one script), which would otherwise load more text than the skills save",
        (("disableBundledSkills",), True), (("disableWorkflows",), True), (("enabledPlugins", "cc-plugin-plugin-authoring@builtin"), False))
    synced = sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(glob.escape(home), "skills", "synced", "*", "*", "SKILL.md")))
    if synced or local.get("syncClaudeAiSkills") is False:
        add("claude-ai-skills", "Skills from your claude.ai account", "Anthropic's skills, such as Word, Excel and PDF files, and your own from claude.ai.",
            "%d skills (%s)" % (len(synced), _some(synced)) if synced else "all of them", (("syncClaudeAiSkills",), False))
    account = os.path.join(os.environ["CLAUDE_CONFIG_DIR"] if os.environ.get("CLAUDE_CONFIG_DIR") else os.path.expanduser("~"), ".claude.json")
    apps = (_read_json(account) or {}).get("claudeAiMcpEverConnected")
    apps = [re.sub(r"^claude\.ai ", "", a) for a in apps if isinstance(a, str)] if isinstance(apps, list) else []
    if apps or local.get("disableClaudeAiConnectors") is True:
        add("claude-ai-connectors", "Apps connected on claude.ai", "The connectors you added to your claude.ai account.",
            "every connector (%s)" % _some(apps) if apps else "every connector", (("disableClaudeAiConnectors",), True))
    return local, lower, sets


def skill_sets(root):
    """The sets for setup to show, or BoardError when the project's settings.local.json cannot be used."""
    return [{k: v for k, v in s.items() if k != "writes"} for s in _sets(root)[2]]


def planned(root, off, keep):
    """(the local settings now, as they would be with the sets in off switched off and all others on). keep: plugin names that stay on."""
    local, lower, sets = _sets(root)
    if not isinstance(off, list) or not all(isinstance(o, str) for o in off):
        raise BoardError("skills_off must be a list of text")
    unknown = [o for o in off if o not in [s["id"] for s in sets]]
    if unknown:
        raise BoardError("skills: not a set this project loads: " + ", ".join(unknown))
    new = copy.deepcopy(local)
    for s in sets:
        if s["id"] in off:
            if s["plugin"] in ["openkanban"] + keep or ("bmad" in keep and s["plugin"].startswith("bmad")):
                raise BoardError("skills: %s stays on: it is openKanban, the chosen framework or a chosen tool" % s["name"])
            for path, value in s["writes"]:
                (new.setdefault(path[0], {}) if path[1:] else new)[path[-1]] = value
        elif not s["on"]:
            # shortcut: a disableWorkflows the user set before switching the built-in set off goes too; note who wrote it if someone needs both.
            for path, value in s["writes"]:
                if _value(new, path) is value:
                    del (new[path[0]] if path[1:] else new)[path[-1]]
            where, value = s["writes"][0]
            below = next((v for v in (_value(l, where) for l in lower) if v is not None), None)
            if below is value or (below is None and s["plugin"]):  # still off without the local key
                (new.setdefault(where[0], {}) if where[1:] else new)[where[-1]] = not value
            if new.get("enabledPlugins") == {}:
                del new["enabledPlugins"]
    return local, new


def save_skill_sets(root, off, keep):
    """Switch exactly the sets in off off, for this project and this user; True when the file changed."""
    local, new = planned(root, off, keep)
    if new == local:
        return False
    if git(root, "check-ignore", "-q", "--", LOCAL).returncode:
        ignore(root, [LOCAL])
    write_atomic(os.path.join(root, LOCAL), json.dumps(new, indent=2) + "\n")
    return True


def starting_context(root, settings=None):
    """Claude Code's own count of a new session's tokens here, such as "32.2k" ("" when it gives none). It calls no model.
    With settings: the count as if they were the project's settings.local.json."""
    claude = shutil.which("claude")
    if not claude:
        return ""
    with tempfile.TemporaryDirectory() as folder:  # a file, not an argument: settings can hold secrets
        extra = []
        if settings is not None:
            write_atomic(os.path.join(folder, "settings.json"), json.dumps(settings))
            extra = ["--setting-sources", "user,project", "--settings", os.path.join(folder, "settings.json")]
        try:
            out = subprocess.run([claude, "-p", "/context", "--output-format", "json", "--no-session-persistence"] + extra, cwd=root, timeout=60,
                                 # NONBLOCKING: else 1 count in 4 came before every connector had answered. KANBAN_*: this session must not take a web Start or the daily update notice.
                                 env=dict(os.environ, MCP_CONNECTION_NONBLOCKING="0", KANBAN_COUNTING="1", KANBAN_NO_UPDATE_CHECK="1"),
                                 stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True).stdout
            return re.search(r"\*\*Tokens:\*\* ([\d.]+[km]?) /", json.loads(out)["result"]).group(1)
        except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError, AttributeError):
            return ""


def skill_sets_command(root, args):
    """`skill-sets` prints the sets as JSON; `skill-sets set [<id>...] [--keep <tool>]...` switches those off and every other one on."""
    if not args:
        print(json.dumps(skill_sets(root), indent=2))
        return 0
    off, keep, rest = [], [load_config(root)["framework"]], args[1:]
    while rest:
        word = rest.pop(0)
        if word == "--keep" and rest:
            keep.append(rest.pop(0))
        else:
            off.append(word)
    planned(root, off, keep)  # refuse before the slow count
    before = starting_context(root)
    changed = save_skill_sets(root, off, keep)
    after = starting_context(root) if changed else before
    names = [s["name"] for s in skill_sets(root) if not s["on"]]
    print("Switched off for this project: %s.%s" % (", ".join(names) or "nothing", " Applies from the next session." if changed else " Nothing changed."))
    print("Starting context: about %s tokens before, about %s after (Claude Code's own estimate)." % (before, after) if before and after
          else "The starting context could not be measured; type /context in a new session to see it.")
    return 0
