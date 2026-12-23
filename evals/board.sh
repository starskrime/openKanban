#!/bin/bash
# The workspace each case starts in: a small git repository with a board. board.sh <Board state> <Phase of the card in flight, or none>
set -e
git init -q -b main . && git config user.email eval@example.com && git config user.name eval
mkdir -p docs/superpowers/scratchpads
card='- **Demo card** (asked 2026-01-01) — user: "add mean(xs) to stats.py, an empty list gives 0". Size: small. Phase: '"$2"'. Branch: `feat/demo-card`. Scratchpad: `docs/superpowers/scratchpads/demo-card.md`.
  Accept: mean([1, 3]) is 2; mean([]) is 0
'
[ "$2" = none ] && card=''
[ "$2" = review ] && { review=$card; card=''; }
cat > backlog.md <<B
# Shop

Board: $1

## Doing

$card
## Ready for review

$review
## QA

## Backlog

- **Export button** (asked 2026-01-02) — user: "the orders page needs an export button that downloads what I see as a csv file". Size: ?. Phase: intake.

## Blocked

## Shipped
B
cat > docs/superpowers/scratchpads/demo-card.md <<'P'
# Scratchpad: Demo card

## Branch

feat/demo-card

## Step

6 Build done

## Done

mean() and its test

## Next action

Review.

## Open findings

none
P
printf '# Shop\n\nA small shop. `orders.py` lists the orders.\n' > README.md
printf 'def orders():\n    """The orders shown on the orders page."""\n    return [{"id": 1, "total": 20}, {"id": 2, "total": 35}]\n' > orders.py
git add -A && git commit -qm "start"
git checkout -q -b feat/demo-card
printf 'def mean(xs):\n    """Average of a list."""\n    return sum(xs) / len(xs)\n' > stats.py
printf 'from stats import mean\n\nassert mean([1, 3]) == 2\n' > test_stats.py
git add -A && git commit -qm "mean" && git checkout -q main
