#!/usr/bin/env bash
# Usage: scripts/release.sh X.Y.Z   (run from a clean main)
set -euo pipefail
cd "$(dirname "$0")/.."
v="${1:-}"
[[ "$v" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "usage: $0 X.Y.Z" >&2; exit 64; }
[[ "$(git rev-parse --abbrev-ref HEAD)" == main ]] || { echo "not on main" >&2; exit 1; }
[[ -z "$(git status --porcelain)" ]] || { echo "working tree not clean" >&2; exit 1; }
! git rev-parse -q --verify "refs/tags/v$v" >/dev/null || { echo "tag v$v exists" >&2; exit 1; }
cur="$(python3 -c 'import json; print(json.load(open(".claude-plugin/plugin.json"))["version"])')"
[[ "$(printf '%s\n%s\n' "$cur" "$v" | sort -V | tail -1)" == "$v" && "$cur" != "$v" ]] || { echo "$v is not higher than $cur" >&2; exit 1; }
section="$(awk -v v="$v" '$0 ~ "^## \\[" v "\\]" {f=1; next} /^## \[/ {f=0} f' CHANGELOG.md)"
[[ -n "${section//[[:space:]]/}" ]] || { echo "CHANGELOG.md has no [$v] section" >&2; exit 1; }
# Every group, each in its own process, six at a time; xargs fails when one is red, and set -e stops the release here.
python3 skills/kanban/board.py selftest list | awk '{print $1}' | xargs -P 6 -n 1 sh -c \
  'out="$(python3 skills/kanban/board.py selftest "$0" 2>&1)" || { echo "$out"; echo "selftest $0: red" >&2; exit 1; }; echo "selftest $0: passed"'
python3 - "$v" <<'PY'
import json, sys
p = ".claude-plugin/plugin.json"
d = json.load(open(p)); d["version"] = sys.argv[1]
open(p, "w").write(json.dumps(d, indent=2) + "\n")
PY
git add .claude-plugin/plugin.json
git commit -m "release v$v" --allow-empty
git tag -a "v$v" -m "v$v"
git push --atomic -u origin main "v$v"
if gh auth status >/dev/null 2>&1; then
  gh release create "v$v" --title "v$v" --notes "$section"
else
  echo "gh is not signed in. Create the release by hand: gh release create v$v --notes-file <(changelog section)" >&2
fi
