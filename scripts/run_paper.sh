#!/bin/sh
# One paper end to end: fetch from the PMC Open Access bucket, prepare figures, scan panels, sort hits.
# usage: run_paper.sh <PMCID> [data root=data] [work root=work]
# Writes <work>/<PMCID>/manifest.json (commit, parameters, versions, source, time, SHA-256 of inputs).
# Exit code 0: scanned, or nothing here to scan (the line printed says which). 1: a step failed. 2: Python or poppler is missing.
set -u
[ $# -ge 1 ] || { sed -n '2,3s/^# //p' "$0"; exit 2; }
ID="$1"; D="${2:-data}/$ID/oa"; W="${3:-work}/$ID"; HERE="$(cd "$(dirname "$0")" && pwd)"; PY="${PYTHON:-$HERE/../.venv/bin/python}"
[ -s "$W/triage/triage.json" ] && { echo "$ID: already done"; exit 0; }
command -v "$PY" >/dev/null 2>&1 || { echo "$ID: not scanned: Python not found at $PY. Install first (see Quick start in README.md), or set PYTHON."; exit 2; }
for T in pdfimages pdftoppm; do
  command -v $T >/dev/null 2>&1 || { echo "$ID: not scanned: $T not found. Install poppler (see Quick start in README.md)."; exit 2; }
done
last() { grep -v '^[[:space:]]*$' "$1" 2>/dev/null | tail -1 | cut -c1-160; }
"$HERE/fetch_pmc_oa.sh" "$ID" "$D" >/dev/null || { echo "$ID: download failed, not scanned; run again"; exit 1; }
ls "$D"/*.pdf >/dev/null 2>&1 || { echo "$ID: no PDF in the open-access bucket"; exit 0; }
mkdir -p "$W"
"$PY" -I "$HERE/prep_pdf_figs.py" "$D" "$W/in" > "$W/prep.log" 2>&1 \
  || { echo "$ID: preparing the figures failed, not scanned: $(last "$W/prep.log") (log: $W/prep.log)"; exit 1; }
N=$(ls "$W/in"/*.png 2>/dev/null | wc -l | tr -d ' ')
"$PY" -I "$HERE/figure_names.py" "$D" "$W/in" "$W/figures.json" >/dev/null 2>&1 || rm -f "$W/figures.json"   # figure label and caption; the scan does not need them
[ "$N" -gt 0 ] || { echo "$ID: $(sed -n 's/^nothing to scan: //p' "$W/prep.log" | tail -1 | grep . || echo 'no figure images')"; exit 0; }
LEFT=0                                       # supplementary image files (X<n>.png) must not push a paper over the limit
for F in $(cd "$W/in" && ls X*.png 2>/dev/null | sort -t X -k 2 -rn); do   # the last ones first: X10 before X9
  [ "$N" -gt 45 ] || break
  rm "$W/in/$F"; N=$((N - 1)); LEFT=$((LEFT + 1))
done
NOTE=''; [ "$LEFT" -gt 0 ] && NOTE=" ($LEFT supplementary image files left out to stay within 45)"
[ "$N" -gt 45 ] && { echo "$ID: $N images, skipped as too large for this pass"; exit 0; }
"$PY" -I "$HERE/panelscan.py" "$W/in" "$W/panelscan" 10 > "$W/panelscan.log" 2>&1 \
  || { echo "$ID: comparing the panels failed (exit code $?), not scanned: $(last "$W/panelscan.log") (log: $W/panelscan.log)"; exit 1; }
"$PY" -I "$HERE/triage.py" "$W/in" "$W/panelscan/hits.json" "$W/triage" > "$W/triage.log" 2>&1 \
  || { echo "$ID: sorting the hits failed (exit code $?), not scanned: $(last "$W/triage.log") (log: $W/triage.log)"; rm -f "$W/triage/triage.json"; exit 1; }
head -1 "$W/triage.log" | sed "s/^in /$ID: $N images$NOTE, $(tail -1 "$W/panelscan.log" | sed 's/,.*//'), /"
"$PY" -I "$HERE/manifest.py" "$W" --inputs "$D" --source "https://pmc-oa-opendata.s3.amazonaws.com/?prefix=$ID." \
  --params min_points=10 max_images=45 --cmd "run_paper.sh $ID" >/dev/null 2>&1 || echo "$ID: manifest not written"
exit 0
