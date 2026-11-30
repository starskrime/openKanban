"""kanban.config: part of the split of board.py."""

import json
import os
import re
import time
import urllib.error
import urllib.request

from .base import BoardError, MAX_PARALLEL, RELEASE, SKELETON, top_part, write_atomic


FRAMEWORKS = ("superpowers", "speckit", "bmad", "none")
DEFAULTS = {"version": 1, "framework": "none", "steps": False, "graphify": False, "prompt_optimizer": False, "parallel": 1,
            "models": {"orchestrator": {"model": "opus"},
                       "implement": {"model": "sonnet", "mode": "subagent"},
                       "tests": {"model": "haiku", "mode": "subagent"},
                       "review": {"model": "sonnet", "mode": "subagent"},
                       "final_review": {"model": "opus", "mode": "subagent"},
                       "research": {"model": "sonnet", "mode": "subagent"},
                       "optimizer": {"model": "sonnet", "mode": "subagent"}},
            "tests": "", "release": [], "release_commands": [], "gates": [],
            "ready": ["size", "accept"], "done": ["tests", "checks", "release"],
            "notify": {"desktop": False, "bell": False, "command": ""}}
# Approval gates a project may switch on in kanban.json "gates"; each makes the card wait for the user.
GATES = ("spec", "ship", "dependency", "migration")
READY_ITEMS = ("size", "accept")  # Definition of Ready: checked by `gate` before build
DONE_ITEMS = ("tests", "checks", "release")  # Definition of Done: checked before ship
# Tools setup can install (setup.md now, the setup page later). "install" commands run in the terminal, in order.
TOOLS = {
    "graphify": {"label": "graphify (token economy: a code map the agents query)",
                 "install": ["uv tool install --upgrade graphifyy", "GRAPHIFY_BACKEND=none graphify extract . --code-only"],
                 "fallback": "pipx install --force graphifyy instead of uv"},
    "ponytail": {"label": "ponytail (the laziest solution that works)",
                 "install": ["claude plugin marketplace add DietrichGebert/ponytail",
                             "claude plugin install ponytail@ponytail --scope project"],
                 "after": "/reload-plugins"},
}
# What `/kanban update` runs per tool or framework (update.md reads this via `board.py updates`).
# "ask" commands may rewrite files the project owns: warn and ask first.
UPDATES = {
    "superpowers": {"run": ["claude plugin update superpowers@claude-plugins-official -s project -y"], "after": "/reload-plugins"},
    "speckit": {"run": ["uv tool install --force specify-cli"],
                "ask": ["specify init --here --force --non-interactive --integration claude"]},
    "bmad": {"run": [], "note": "v6: npx -y bmad-method@latest install (flags from --help); v7: the npx skills add commands in setup.md; use what setup detected"},
    "graphify": {"run": ["uv tool install --upgrade graphifyy", "graphify update ."]},
    "ponytail": {"run": ["claude plugin update ponytail@ponytail -s project -y"], "after": "/reload-plugins"},
}
RELEASES_URL = "https://api.github.com/repos/starskrime/openKanban/releases/latest"
MARKER = "# openKanban"
OLD_MARKER = "# claude-kanban"  # blocks written before the rename


def load_config(root):
    """The project's .claude/kanban.json over DEFAULTS (models merge key by key); unreadable means defaults."""
    config = json.loads(json.dumps(DEFAULTS))
    try:
        with open(os.path.join(root, ".claude", "kanban.json"), encoding="utf-8") as f:
            mine = json.load(f)
    except (OSError, ValueError):
        return config
    if isinstance(mine, dict):
        models = mine.pop("models", None)
        notify = mine.pop("notify", None)
        config.update(mine)
        if isinstance(notify, dict):
            config["notify"].update({k: v for k, v in notify.items() if k in config["notify"]})
        for role, value in (models if isinstance(models, dict) else {}).items():
            role = "implement" if role == "code" else role  # 0.1.0 wrote "code"
            if isinstance(value, str):  # 0.1.0 wrote role -> model name
                value = {"model": value} if role == "orchestrator" else {"model": value, "mode": "subagent"}
            if isinstance(value, dict):
                config["models"].setdefault(role, {}).update(value)
    return config


def set_session_model(root, model):
    """Write "model" into .claude/settings.json, keeping every other key."""
    path = os.path.join(root, ".claude", "settings.json")
    try:
        with open(path, encoding="utf-8") as f:
            settings = json.load(f)
    except FileNotFoundError:
        settings = {}
    except (OSError, ValueError):
        raise BoardError(".claude/settings.json is not readable JSON; left unchanged")
    if not isinstance(settings, dict):
        raise BoardError(".claude/settings.json is not an object; left unchanged")
    settings["model"] = model
    write_atomic(path, json.dumps(settings, indent=2) + "\n")


def release_match(root, command):
    """True when the command ships a card: RELEASE or any release_commands pattern (each tried alone). Never raises."""
    if re.search(RELEASE, command):
        return True
    try:
        patterns = load_config(root).get("release_commands")
        for p in patterns if isinstance(patterns, list) else []:
            try:
                if isinstance(p, str) and not re.search(p, "") and re.search(p, command):
                    return True
            except (re.error, TypeError, RecursionError):
                pass
    except Exception:
        pass
    return False


def init(root):
    """Returns 0 when a board exists or was made, 1 when a backlog.md that is not a board is in the way."""
    path = os.path.join(root, "backlog.md")
    if os.path.exists(path):
        if uses_board(root):
            print("backlog.md exists; left as it is.")
            return 0
        print("backlog.md exists but has no `Board:` line, so it is not a board. Nothing was changed.\n"
              "Move or rename it and run init again, or add this skeleton to it by hand:\n\n" + SKELETON)
        return 1
    with open(path, "w", encoding="utf-8") as f:
        f.write(SKELETON)
    print("Created backlog.md (Board: RUNNING; `board.py pause` is the switch).")
    return 0


def gitignore(root, framework, graphify):
    """Adds the lines this setup needs under the marker, once. Spec Kit's and BMAD's folders are committed."""
    want = [".claude/worktrees/", ".claude/kanban-web.pid", ".claude/kanban-web.url", ".claude/kanban-events.jsonl", ".claude/kanban-lead", ".claude/kanban-lead.d/"] + ([".superpowers/"] if framework == "superpowers" else []) \
        + (["graphify-out/"] if graphify else [])
    path = os.path.join(root, ".gitignore")
    text = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    have = {l.strip() for l in text.split("\n")}
    add = [w for w in want if w not in have]
    if add:
        if text and not text.endswith("\n"):
            text += "\n"
        mark = MARKER if MARKER in have or OLD_MARKER not in have else OLD_MARKER
        if mark not in have:
            text += mark + "\n"
            text += "\n".join(add) + "\n"
        else:  # the block exists (under either marker): put new lines right under it
            text = text.replace(mark + "\n", mark + "\n" + "\n".join(add) + "\n", 1)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    print("gitignore: added %s" % ", ".join(add) if add else "gitignore: nothing to add.")


def version():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(here, "..", "..", ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
        return json.load(f)["version"]


def semver(text):
    """(major, minor, patch) from 'v1.2.3' or '1.2.3', else None."""
    m = re.match(r"v?(\d+)\.(\d+)\.(\d+)", str(text).strip())
    return tuple(int(x) for x in m.groups()) if m else None


def update_check(url=RELEASES_URL, now=None):
    """One line when a newer release exists, else ''. At most once per 24 h; every error is silence."""
    if os.environ.get("KANBAN_NO_UPDATE_CHECK") == "1":
        return ""
    try:
        folder = os.environ.get("CLAUDE_PLUGIN_DATA") or os.path.join(os.path.expanduser("~"), ".cache", "openKanban")
        stamp = os.path.join(folder, "update-check")
        now = time.time() if now is None else now
        try:
            if now - os.path.getmtime(stamp) < 24 * 3600:
                return ""
        except OSError:
            pass
        os.makedirs(folder, exist_ok=True)
        with open(stamp, "w") as f:  # stamped before the request: an offline machine is not retried every session
            f.write(str(now))
        req = urllib.request.Request(url, headers={"User-Agent": "openKanban", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=3) as r:
            tag = json.load(r)["tag_name"]
        have = version()
        if semver(tag) and semver(tag) > semver(have):
            return "kanban v%s is available (you have v%s): run /kanban update" % (".".join(map(str, semver(tag))), have)
    except Exception:
        pass
    return ""


def uses_board(root):
    """A project is on the board only when the top of its backlog.md has a real Board: state line."""
    try:
        with open(os.path.join(root, "backlog.md"), encoding="utf-8") as f:
            text = f.read()
    except (OSError, ValueError):
        return False
    return bool(re.search(r"^Board: (running|pausing|paused)\b", top_part(text), re.M | re.I))


MODELS = ("opus", "sonnet", "haiku", "inherit")
MODES = ("subagent", "native")


def check_setup(body):
    """(config to write, tools to install), or BoardError. Every hook reads this file, so everything is checked."""
    if not isinstance(body, dict) or body.get("framework") not in FRAMEWORKS:
        raise BoardError("framework must be one of " + ", ".join(FRAMEWORKS))
    models = body.get("models")
    if not isinstance(models, dict) or set(models) - set(DEFAULTS["models"]):
        raise BoardError("models must be an object of known roles")
    out = {}
    for role, v in models.items():
        if not isinstance(v, dict) or v.get("model") not in MODELS:
            raise BoardError("%s: model must be one of %s" % (role, ", ".join(MODELS)))
        out[role] = {"model": v["model"]}
        if role != "orchestrator":
            if v.get("mode") not in MODES:
                raise BoardError("%s: mode must be subagent or native" % role)
            out[role]["mode"] = v["mode"]
    tools = body.get("tools", [])
    if not isinstance(tools, list) or any(t not in TOOLS for t in tools):
        raise BoardError("tools must be a list of: " + ", ".join(TOOLS))
    release = body.get("release", [])
    if not isinstance(body.get("tests", ""), str) or not isinstance(release, list) or not all(isinstance(r, str) for r in release):
        raise BoardError("tests must be text and release a list of text")
    if not isinstance(body.get("prompt_optimizer", False), bool):
        raise BoardError("prompt_optimizer must be true or false")
    parallel = body.get("parallel", DEFAULTS["parallel"])
    if type(parallel) is not int or not 1 <= parallel <= MAX_PARALLEL:
        raise BoardError("parallel must be a whole number from 1 to %d" % MAX_PARALLEL)
    gates = body.get("gates", [])
    if not isinstance(gates, list) or any(g not in GATES for g in gates):
        raise BoardError("gates must be a list of: " + ", ".join(GATES))
    lists = {}
    for key, known in (("ready", READY_ITEMS), ("done", DONE_ITEMS)):
        if key not in body:
            continue  # absent: the saved value stays (never reset to the defaults)
        given = body[key]
        if not isinstance(given, list) or any(g not in known for g in given):
            raise BoardError("%s must be a list of: %s" % (key, ", ".join(known)))
        lists[key] = [g for g in known if g in given]
    notify_in = body.get("notify", DEFAULTS["notify"])
    if (not isinstance(notify_in, dict) or set(notify_in) - set(DEFAULTS["notify"]) or not isinstance(notify_in.get("desktop", False), bool)
            or not isinstance(notify_in.get("bell", False), bool) or not isinstance(notify_in.get("command", ""), str)):
        raise BoardError("notify must be {desktop: true|false, bell: true|false, command: text}")
    config = {"framework": body["framework"], "graphify": "graphify" in tools, "prompt_optimizer": body.get("prompt_optimizer", False),
              "parallel": parallel, "models": out, "tests": body.get("tests", "").strip(), "release": [r.strip() for r in release if r.strip()],
              "gates": [g for g in GATES if g in gates], **lists,
              "notify": {"desktop": notify_in.get("desktop", False), "bell": notify_in.get("bell", False),
                         "command": notify_in.get("command", "").strip()[:500]}}
    if "release_commands" in body:
        patterns = body["release_commands"]
        if not isinstance(patterns, list) or not all(isinstance(p, str) for p in patterns):
            raise BoardError("release_commands must be a list of text")
        for p in patterns:
            try:
                matches_all = bool(p.strip()) and re.search(p, "")
            except re.error:
                raise BoardError("Not a valid pattern: " + p)
            if not p.strip():
                raise BoardError("Not a valid pattern: " + p)
            if matches_all:
                raise BoardError("This pattern matches every command: " + p)
        config["release_commands"] = patterns
    return config, tools


def write_config(root, chosen):
    """The chosen answers over the file's other keys (release_commands stays)."""
    path = os.path.join(root, ".claude", "kanban.json")
    try:
        with open(path, encoding="utf-8") as f:
            mine = json.load(f)
        mine = mine if isinstance(mine, dict) else {}
    except (OSError, ValueError):
        mine = {}
    mine.update(chosen, version=1)
    write_atomic(path, json.dumps(mine, indent=2) + "\n")
    return mine
