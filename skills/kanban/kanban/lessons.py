"""kanban.lessons: part of the split of board.py."""

import glob
import hashlib
import json
import os
import re
import unicodedata

from .base import BoardError, git, git_retry, read_text, write_atomic
from .scratchpad import scratchpad_sections


LESSON_MIN, LESSON_MAX = 10, 160
HIDDEN_CATEGORIES = {"Cc", "Cf", "Zl", "Zp", "Co"}  # control, format (zero-width, tags), line and paragraph separators, private use


def check_lesson_text(text):
    """A lesson's text: trimmed, one line, 10-160 chars, no backtick; else BoardError."""
    text = str(text).strip()
    if "\n" in text or "\r" in text:
        raise BoardError("a lesson is one line")
    if "`" in text:
        raise BoardError("a lesson has no backticks")
    if any(unicodedata.category(ch) in HIDDEN_CATEGORIES for ch in text):
        raise BoardError("a lesson has no hidden or control characters")
    if not LESSON_MIN <= len(text) <= LESSON_MAX:
        raise BoardError("a lesson is %d-%d characters (this one is %d)" % (LESSON_MIN, LESSON_MAX, len(text)))
    return text


FIX_WAVE = re.compile(r"^- .*(?:fix (?:wave|round)|review fix)", re.M | re.I)  # a Done line that records a fix round (retro and metrics)


def lesson_id(text):
    """L + 6 hex of sha1 over the text lowercased, punctuation removed, whitespace collapsed."""
    norm = " ".join(re.sub(r"[^\w\s]", "", text.lower()).split())
    return "L" + hashlib.sha1(norm.encode("utf-8")).hexdigest()[:6]


LESSONS_FILE, REJECTED_FILE, LESSONS_CAP = ".claude/kanban-lessons.md", ".claude/kanban-lessons-rejected.txt", 28  # lesson lines (`- `)
LESSONS_HEAD = ("# Kanban lessons\n<!-- Accepted by the user. board.py lessons writes this file; the agent never does. Max %d lessons. -->\n"
                % LESSONS_CAP)


def lessons_data(root):
    """{accepted, candidates, rejected, used, cap}: candidates are the `Lesson candidate:` lines of archived stories' Retro blocks
    that are neither accepted nor rejected, most repeated first, then newest story."""
    text = read_text(os.path.join(root, LESSONS_FILE))
    accepted = [{"id": m.group(2), "text": m.group(1), "cards": [c for c in m.group(3).split(", ") if c]}
                for m in re.finditer(r"^- (.+) \[(L[0-9a-f]{6})\] \((.*)\)$", text, re.M)]
    rejected = {m.group(1) for m in re.finditer(r"^(L[0-9a-f]{6}) ", read_text(os.path.join(root, REJECTED_FILE)), re.M)}
    done = {a["id"] for a in accepted} | rejected
    found = {}
    files = [f for f in glob.glob(os.path.join(root, "docs", "superpowers", "cards", "*.md"))
             if re.fullmatch(r"[A-Za-z0-9][\w-]*", os.path.basename(f)[:-3])]

    def story_date(f):  # commit date of the story (0 when untracked), not mtime
        out = git(root, "log", "-1", "--format=%ct", "--", os.path.relpath(f, root), timeout=5).stdout.strip()
        return int(out) if out.isdigit() else 0
    for path in sorted(files, key=lambda f: (-story_date(f), os.path.basename(f))):
        slug = os.path.basename(path)[:-3]
        retro_text = scratchpad_sections(read_text(path)).get("Retro", "")
        for m in re.finditer(r"^Lesson candidate: (.+)$", retro_text, re.M):
            try:
                t = check_lesson_text(m.group(1))
            except BoardError:
                continue
            i = lesson_id(t)
            if i in done:
                continue
            c = found.setdefault(i, {"id": i, "text": t, "count": 0, "cards": []})
            if slug not in c["cards"]:
                c["cards"].append(slug)
                c["count"] += 1
    cands = sorted(found.values(), key=lambda c: -c["count"])  # stable: newest story first within a count
    return {"accepted": accepted, "candidates": cands, "rejected": len(rejected), "used": len(re.findall(r"^- ", text, re.M)), "cap": LESSONS_CAP}


def lessons_write(root, rel, new, message):
    """Write rel atomically and commit just it; refuse (409) when it is dirty or a rebase or merge runs."""
    for name in ("rebase-merge", "rebase-apply", "MERGE_HEAD"):
        where = git(root, "rev-parse", "--git-path", name).stdout.strip()
        if where and os.path.exists(os.path.join(root, where)):
            raise BoardError("a rebase or merge is in progress: finish it, then try again", 409)
    path = os.path.join(root, rel)
    ign = git(root, "check-ignore", "-v", "--", rel)
    if ign.returncode == 0 and ign.stdout.strip():
        rule = ign.stdout.split("\t")[0].strip()
        raise BoardError("%s is ignored by the gitignore rule %s: remove that rule, then try again" % (rel, rule))
    if git(root, "status", "--porcelain", "--", rel).stdout.strip():
        raise BoardError("%s has uncommitted changes: commit or discard them, then try again" % rel, 409)
    old = read_text(path) if os.path.exists(path) else None
    write_atomic(path, new)
    done = git_retry(root, "add", "--", rel)
    if not done.returncode:
        done = git_retry(root, "commit", "-q", "-m", message, "--", rel)
    if done.returncode:
        git(root, "reset", "-q", "--", rel)
        if old is None:
            os.remove(path)
        else:
            write_atomic(path, old)
        raise BoardError("the commit failed: " + (done.stderr or done.stdout).strip())


def lesson_candidate(root, id):
    if not re.fullmatch(r"L[0-9a-f]{6}", str(id)):
        raise BoardError("not a lesson id: %s" % id)
    data = lessons_data(root)
    found = next((c for c in data["candidates"] if c["id"] == id), None)
    if not found:
        raise BoardError("%s is not an open candidate (unknown, accepted or rejected)" % id)
    return found, data


def lessons_accept(root, id, text=None):
    found, data = lesson_candidate(root, id)
    text = check_lesson_text(found["text"] if text is None else text)
    have = read_text(os.path.join(root, LESSONS_FILE))
    if data["used"] + 1 > LESSONS_CAP:
        raise BoardError("lessons file is full (%d of %d): remove one by hand, then accept" % (data["used"], LESSONS_CAP))
    have = have or LESSONS_HEAD
    have += ("" if have.endswith("\n") else "\n") + "- %s [%s] (%s)\n" % (text, id, ", ".join(found["cards"]))
    lessons_write(root, LESSONS_FILE, have, "lessons: accept " + id)


def lessons_reject(root, id):
    found, _ = lesson_candidate(root, id)
    have = read_text(os.path.join(root, REJECTED_FILE))
    have += ("" if not have or have.endswith("\n") else "\n") + "%s %s\n" % (id, found["text"])
    lessons_write(root, REJECTED_FILE, have, "lessons: reject " + id)


def lessons_command(root, args):
    try:
        if args[:1] == ["accept"] and len(args) in (2, 4) and args[2:3] in ([], ["--text"]):
            lessons_accept(root, args[1], args[3] if len(args) == 4 else None)
            print("Accepted %s." % args[1])
        elif args[:1] == ["reject"] and len(args) == 2:
            lessons_reject(root, args[1])
            print("Rejected %s." % args[1])
        elif args in ([], ["--json"]):
            data = lessons_data(root)
            if args:
                print(json.dumps(data))
                return 0
            print("Accepted: %d lessons, %d of %d lines used. Rejected: %d." % (len(data["accepted"]), data["used"], data["cap"], data["rejected"]))
            for c in data["candidates"]:
                print("%s  %d card%s  %s  (%s)" % (c["id"], c["count"], "" if c["count"] == 1 else "s", c["text"], ", ".join(c["cards"])))
            if not data["candidates"]:
                print("No candidates yet. They appear when a card ships with `board.py retro`.")
        else:
            print('ERROR: usage: board.py lessons [--json] | lessons accept <id> [--text "<edited>"] | lessons reject <id>')
            return 1
    except BoardError as e:
        print("ERROR: %s" % e)
        return 1
    return 0
