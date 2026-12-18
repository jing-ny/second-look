#!/bin/sh
# One paper end to end: fetch from the PMC Open Access bucket, prepare figures, scan panels, sort hits.
# usage: run_paper.sh <PMCID> [data root=data] [work root=work]
# Writes <work>/<PMCID>/manifest.json (commit, parameters, versions, source, time, SHA-256 of inputs).
set -u
ID="$1"; D="${2:-data}/$ID/oa"; W="${3:-work}/$ID"; HERE="$(dirname "$0")"; PY="${PYTHON:-.venv/bin/python}"
[ -s "$W/triage/triage.json" ] && { echo "$ID: already done"; exit 0; }
"$HERE/fetch_pmc_oa.sh" "$ID" "$D" >/dev/null || { echo "$ID: download failed, not scanned; run again"; exit 1; }
ls "$D"/*.pdf >/dev/null 2>&1 || { echo "$ID: no PDF in the open-access bucket"; exit 0; }
"$PY" -I "$HERE/prep_pdf_figs.py" "$D" "$W/in" >/dev/null 2>&1
N=$(ls "$W/in"/*.png 2>/dev/null | wc -l | tr -d ' ')
[ "$N" -gt 0 ] || { echo "$ID: no figure images"; exit 0; }
[ "$N" -gt 45 ] && { echo "$ID: $N images, skipped as too large for this pass"; exit 0; }
"$PY" -I "$HERE/panelscan.py" "$W/in" "$W/panelscan" 10 > "$W/panelscan.log" 2>&1
"$PY" -I "$HERE/triage.py" "$W/in" "$W/panelscan/hits.json" "$W/triage" 2>/dev/null | head -1 | sed "s/^in /$ID: $N images, $(tail -1 "$W/panelscan.log" | sed 's/,.*//'), /"
"$PY" -I "$HERE/manifest.py" "$W" --inputs "$D" --source "https://pmc-oa-opendata.s3.amazonaws.com/?prefix=$ID." \
  --params min_points=10 max_images=45 --cmd "run_paper.sh $ID" >/dev/null 2>&1 || echo "$ID: manifest not written"
