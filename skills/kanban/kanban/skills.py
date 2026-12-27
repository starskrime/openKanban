"""kanban.skills: which skill files a card agent reads. It has no Skill tool, so its brief names each one by path."""

import glob
import json
import os
import re

from .base import BoardError, read_text
from .config import load_config
from .steps import steps_framework

OWN = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))  # the plugin's skills/ folder
# framework -> (to build, on a project card also, to build if needed, to fix and ship, to fix and ship if needed).
# A name starting with ~ is a pattern for the project's own skills: a framework installs those under names that change by version.
SKILLS = {
    "superpowers": (["superpowers:test-driven-development"],
                    ["superpowers:brainstorming", "superpowers:writing-plans", "superpowers:executing-plans"], ["superpowers:systematic-debugging"],
                    ["superpowers:verification-before-completion"], ["superpowers:receiving-code-review", "superpowers:systematic-debugging"]),
    "speckit": ([], ["~speckit[.-]" + n for n in ("specify", "clarify", "plan", "tasks", "analyze", "implement")], ["~speckit[.-]converge"], [], []),
    "bmad": (["~bmad-build|dev-story|agent-dev|dev"],
             ["~product-brief|brainstorming|analyst", "~prd|pm", "~architecture|architect", "~stories|sprint-planning|po"], [],
             ["~bmad-build|dev-story|agent-dev|dev"], []),
    "none": ([], [], [], [], []),
}


def claude_home():
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


def installed_plugins(root):
    """plugin@marketplace -> its folders for this project: this project's install first, then the user's; another project's install does not count here."""
    try:
        listed = json.loads(read_text(os.path.join(claude_home(), "plugins", "installed_plugins.json")) or "{}")["plugins"]
        out = {}
        for name, entries in listed.items():
            here = [e for e in entries if e.get("projectPath") and os.path.realpath(e["projectPath"]) == os.path.realpath(root)]
            out[name] = [e["installPath"] for e in here + [e for e in entries if not e.get("projectPath")]]
        return out
    except (ValueError, KeyError, TypeError, AttributeError):
        return {}


def _plugin_folders(root, plugin):
    """Where an installed plugin's files are, over every marketplace that has it."""
    return [f for name, folders in installed_plugins(root).items() if name.split("@")[0] == plugin for f in folders]


def _project_skill(root, pattern):
    """(name, path) of the project's skill or command that matches first, in the pattern's own order."""
    base = os.path.join(root, ".claude")
    files = sorted(glob.glob(os.path.join(base, "skills", "*", "SKILL.md")) + glob.glob(os.path.join(base, "commands", "**", "*.md"), recursive=True))
    framework = "speckit" if pattern.startswith("speckit") else "bmad"
    for one in pattern.split("|"):
        for path in files:
            name = os.path.basename(os.path.dirname(path) if path.endswith("SKILL.md") else path[:-3])
            if framework in os.path.relpath(path, base).lower() and re.search(r"(?:^|[.-])(?:%s)$" % one, name):
                return name, path
    return None


def skill_file(root, name):
    """The path of a skill's file, or "" when it is not installed for this project. `plugin:skill`, or the bare name of a project or user skill."""
    if not re.fullmatch(r"[\w.-]+(:[\w.-]+)?", name):
        return ""
    plugin, _, skill = name.rpartition(":")
    if plugin == "openkanban":
        paths = [os.path.join(OWN, skill, "SKILL.md")]
    elif plugin:
        paths = [os.path.join(f, "skills", skill, "SKILL.md") for f in _plugin_folders(root, plugin)]
    else:
        homes = [os.path.join(root, ".claude"), claude_home()]
        paths = [p for h in homes for p in (os.path.join(h, "skills", skill, "SKILL.md"), os.path.join(h, "commands", skill + ".md"))]
    return next((p for p in paths if os.path.isfile(p)), "")


def with_files(root, text):
    """The text with the file's path after each framework or role skill it names."""
    def found(m):
        if m.group(0).startswith("/"):
            hit = _project_skill(root, "speckit[.-]" + m.group(0).split(".")[1])
            path = hit[1] if hit else ""
        else:
            path = skill_file(root, m.group(0))
        return "%s (%s)" % (m.group(0), "`%s`" % path if path else "not installed")
    return re.sub(r"superpowers:[\w-]+|openkanban:[\w-]+(?= skill)|/speckit\.\w+", found, text)


def skills_block(root, card, fixing, extra=()):
    """The part of a card agent's brief that names its skill files: the framework's for this stage, then those the Lead adds with --skill."""
    build, project, maybe, fix, fix_maybe = SKILLS[steps_framework(load_config(root))]
    drift = ["openkanban:researcher"]
    groups = [("Read for this stage", ["openkanban:implementer"] + (drift if card.prompt else []) + (fix if fixing else build) + list(extra)),
              ("On a project card also", [] if fixing or card.field("Size") == "small" else project),
              ("Only if needed", (fix_maybe if fixing else maybe) + ([] if card.prompt else drift))]
    lines, missing = [], []
    for title, names in groups:
        rows = []
        for name in dict.fromkeys(names):
            name, path = (_project_skill(root, name[1:]) or (name[1:].split("|")[0].replace("[.-]", "-"), "")) if name.startswith("~") else (name, skill_file(root, name))
            if path:
                rows.append("- %s: `%s`" % (name, path))
            elif name in extra:
                raise BoardError("no skill %s is installed for this project" % name)
            elif title != "Only if needed":
                missing.append(name)
        lines += [title + ":"] + rows if rows else []
    return ("\nSkill files. You have no Skill tool: where a text says to invoke, use or run a skill or a /command, Read its file here and follow it, "
            "and leave out any skill that neither this brief nor `board.py brief <slug> <step>` names. In these files `$ARGUMENTS` is the card's words and a relative path starts at the file's own folder.\n"
            + "\n".join(lines) + ("\nNot installed, so do that work by hand as the flow file says: " + ", ".join(missing) if missing else ""))
