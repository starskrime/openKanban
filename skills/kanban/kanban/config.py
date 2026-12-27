"""kanban.config: part of the split of board.py."""

import json
import os
import re
import time

from .base import BoardError, MAX_PARALLEL, RELEASE, SKELETON, top_part, write_atomic


FRAMEWORKS = ("superpowers", "speckit", "bmad", "none")
DEFAULTS = {"version": 1, "framework": "none", "steps": False, "graphify": False, "prompt_optimizer": False, "parallel": 1,
            "models": {"orchestrator": {"model": "opus"}},  # the session and each openkanban:card agent; the other roles are skills
            "tests": "", "release": [], "release_commands": [], "release_per": "card", "gates": [],
            "ready": ["size", "accept"], "done": ["tests", "checks", "release"],
            "notify": {"desktop": False, "bell": False, "command": ""},
            "watch": {"idle_minutes": 10, "loop_count": 3},
            "limits": {"tokens": 20000000, "minutes": 240, "ui_minutes": 5}}  # per card over all its agents, 0 is none: 3 of 31 cards measured 2026-12-27 went over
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
    "bmad": {"run": [], "note": "v6: npx -y bmad-method@latest install (flags from --help); v7: npx skills add bmad-code-org/BMAD-METHOD/skills/core-tools --skill '*' and npx skills add bmad-code-org/BMAD-METHOD/skills/method --skill '*'; use the version the project has"},
    "graphify": {"run": ["uv tool install --upgrade graphifyy", "graphify update ."]},
    "ponytail": {"run": ["claude plugin update ponytail@ponytail -s project -y"], "after": "/reload-plugins"},
}
RELEASES_URL = "https://api.github.com/repos/starskrime/openKanban/releases/latest"
# v0.50.0 renamed the plugin; an old install moves with these (README § Upgrading, update.md step 1)
MIGRATE = ["claude plugin uninstall kanban@kanban-plugins", "claude plugin marketplace remove kanban-plugins",
           "claude plugin marketplace add starskrime/openKanban", "claude plugin install openkanban@openkanban"]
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
        value = models.get("orchestrator") if isinstance(models, dict) else None  # older role keys (implement, review, ...) are ignored
        if isinstance(value, str):  # 0.1.0 wrote role -> model name
            value = {"model": value}
        if isinstance(value, dict):
            config["models"]["orchestrator"].update({k: v for k, v in value.items() if k == "model"})
    return config


def read_settings(root, name):
    """The project's .claude/<name> as a dict ({} when missing), or BoardError when it cannot be read: the caller must not write it then."""
    try:
        with open(os.path.join(root, ".claude", name), encoding="utf-8") as f:
            settings = json.load(f)
    except FileNotFoundError:
        settings = {}
    except (OSError, ValueError):
        raise BoardError(".claude/%s is not readable JSON; left unchanged" % name)
    if not isinstance(settings, dict):
        raise BoardError(".claude/%s is not an object; left unchanged" % name)
    return settings


def set_session_model(root, model):
    """Write "model" into .claude/settings.json, keeping every other key."""
    settings = read_settings(root, "settings.json")
    settings["model"] = model
    write_atomic(os.path.join(root, ".claude", "settings.json"), json.dumps(settings, indent=2) + "\n")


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
    add = ignore(root, want)
    print("gitignore: added %s" % ", ".join(add) if add else "gitignore: nothing to add.")


def ignore(root, want):
    """Adds the lines .gitignore does not have yet, under the marker; returns them."""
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
    return add


CLAUDE_MD = ("<!-- openKanban -->\n"
             "Development tasks (code changes, fixes, features) go to the board: add them with the `openkanban:add` skill, then the user starts the board with `/kanban start`; do not do them directly in chat.\n"
             "<!-- /openKanban -->\n")
CLAUDE_MD_OLD = ("<!-- openKanban -->\n"  # up to v0.60: it named a command Claude cannot run
                 "Development tasks (code changes, fixes, features) go to the board: `/kanban backlog add <task>`, then the board works them; do not do them directly in chat.\n"
                 "<!-- /openKanban -->\n")


def claude_md(root):
    """Adds the openKanban rule to the project's CLAUDE.md once; delete the marked block to remove it."""
    path = os.path.join(root, "CLAUDE.md")
    text = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    if CLAUDE_MD_OLD in text:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text.replace(CLAUDE_MD_OLD, CLAUDE_MD))
        print("CLAUDE.md: rule brought up to date.")
        return
    if "<!-- openKanban -->" in text:
        print("CLAUDE.md: rule already there.")
        return
    with open(path, "w", encoding="utf-8") as f:
        f.write(text + ("\n" if text and not text.endswith("\n") else "") + ("\n" if text else "") + CLAUDE_MD)
    print("CLAUDE.md: added the openKanban rule.")


def version():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with open(os.path.join(here, "..", "..", ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
        return json.load(f)["version"]


def semver(text):
    """(major, minor, patch) from 'v1.2.3' or '1.2.3', else None."""
    m = re.match(r"v?(\d+)\.(\d+)\.(\d+)", str(text).strip())
    return tuple(int(x) for x in m.groups()) if m else None


def old_install_note():
    """The migration commands when the pre-rename kanban@kanban-plugins is still installed, else ''."""
    folder = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    try:
        with open(os.path.join(folder, "plugins", "installed_plugins.json"), encoding="utf-8") as f:
            old = json.load(f)["plugins"].get("kanban@kanban-plugins")
        scope = old[0].get("scope", "user") if old else ""
    except Exception:
        return ""
    if not scope:
        return ""
    cmds = [MIGRATE[0] + ("" if scope == "user" else " -s " + scope)] + MIGRATE[1:]
    return "kanban@kanban-plugins is now openkanban@openkanban. Move to it in a terminal: %s; then /reload-plugins." % "; ".join(cmds)


def update_check(url=RELEASES_URL, now=None):
    """One line when a newer release exists, else ''. At most once per 24 h; every error is silence. An old install is named every session."""
    if os.environ.get("KANBAN_NO_UPDATE_CHECK") == "1":
        return ""
    note = old_install_note()
    if note:
        return note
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
        import urllib.request  # here, not on top: 30 ms the hook would pay on every Read and Bash
        req = urllib.request.Request(url, headers={"User-Agent": "openKanban", "Accept": "application/vnd.github+json"})
        with urllib.request.urlopen(req, timeout=3) as r:
            tag = json.load(r)["tag_name"]
        have = version()
        if semver(tag) and semver(tag) > semver(have):
            return "openKanban v%s is available (you have v%s): run /kanban update" % (".".join(map(str, semver(tag))), have)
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


def check_setup(body):
    """(config to write, tools to install), or BoardError. Every hook reads this file, so everything is checked."""
    if not isinstance(body, dict) or body.get("framework") not in FRAMEWORKS:
        raise BoardError("framework must be one of " + ", ".join(FRAMEWORKS))
    models = body.get("models")
    if not isinstance(models, dict) or set(models) != {"orchestrator"}:
        raise BoardError("models must be {orchestrator: {model}}: the other roles are skills in the card agent")
    v = models["orchestrator"]
    if not isinstance(v, dict) or v.get("model") not in MODELS:
        raise BoardError("orchestrator: model must be one of %s" % ", ".join(MODELS))
    out = {"orchestrator": {"model": v["model"]}}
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
    if body.get("release_per", "card") not in ("card", "run"):
        raise BoardError('release_per must be "card" or "run"')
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
    if "release_per" in body:
        config["release_per"] = body["release_per"]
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
