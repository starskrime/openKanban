#!/usr/bin/env bash
# The whole selftest: every group, each in its own process, six at a time. Exit 1 when one is red. Used by release.sh and CI.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 skills/kanban/board.py selftest list | awk '{print $1}' | xargs -P 6 -n 1 sh -c \
  'out="$(python3 skills/kanban/board.py selftest "$0" 2>&1)" || { echo "$out"; echo "selftest $0: red" >&2; exit 1; }; echo "selftest $0: passed"'
