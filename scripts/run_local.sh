#!/bin/sh
# Check files on this computer: a PDF, a picture, or a folder of them. Uses no network; nothing leaves the computer.
# usage: run_local.sh <PDF, picture or folder> [outdir=work/local/<name>]
# Writes <outdir>/report.html (for a browser), report.json (for programs), and working files in <outdir>/scan. A rerun replaces them.
set -eu
[ $# -ge 1 ] || { sed -n '2,4s/^# //p' "$0"; exit 2; }
IN="$1"; [ -e "$IN" ] || { echo "not found: $IN"; exit 2; }
HERE="$(cd "$(dirname "$0")" && pwd)"; PY="${PYTHON:-$HERE/../.venv/bin/python}"; MAX="${MAX_IMAGES:-100}"
command -v "$PY" >/dev/null 2>&1 || { echo "Python not found at $PY. Install first (see Quick start in README.md)."; exit 2; }
NAME="$(basename "$IN")"; [ -f "$IN" ] && NAME="${NAME%.*}"
case "$NAME" in .|..|/) NAME=figures;; esac
OUT="${2:-work/local/$NAME}"
if [ -e "$OUT/scan" ] || [ -e "$OUT/report.html" ]; then   # only clear what an earlier run made
  [ -f "$OUT/.second-look" ] || { echo "$OUT already holds files that this script did not make; choose another outdir"; exit 2; }
  rm -rf "$OUT/scan" "$OUT/report.html" "$OUT/report.json"
fi
mkdir -p "$OUT"; : > "$OUT/.second-look"; S="$OUT/scan/local"; LOG="$OUT/scan/log.txt"; mkdir -p "$S"
"$PY" -I "$HERE/prep_local.py" "$IN" "$S/in"
N=$(find "$S/in" -name '*.png' | wc -l | tr -d ' ')
[ "$N" -le "$MAX" ] || { echo "$N pictures is more than $MAX, so nothing was scanned. Give a smaller folder, or set MAX_IMAGES=$N."; exit 1; }
echo "Comparing panels; this can take a few minutes."
step() { "$PY" -I "$HERE/$@" >> "$LOG" 2>&1 || { echo "The scan stopped at $1. Details: $LOG"; exit 1; }; }
step panelscan.py "$S/in" "$S/panelscan" 10
step triage.py "$S/in" "$S/panelscan/hits.json" "$S/triage"
step tiers.py "$OUT/scan" "$OUT/scan/tiers" local
step context_card.py "$OUT/scan/tiers.json" "$OUT/scan" "$OUT/scan/cards"
"$PY" -I "$HERE/local_report.py" "$S" "$OUT/scan/tiers.json" "$OUT/scan/cards" "$OUT/report.html"
echo "Report: $OUT/report.html (same result for programs: $OUT/report.json)"
