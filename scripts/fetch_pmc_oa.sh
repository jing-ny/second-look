#!/bin/sh
# Fetch one article's files from the PMC Open Access bucket on AWS (public, no login).
# usage: fetch_pmc_oa.sh <PMCID> <outdir>      e.g. fetch_pmc_oa.sh PMC0000000 data/PMC0000000
# Only works for articles in the PMC Open Access subset. Sleeps 2 s between files.
set -eu
ID="$1"; OUT="$2"; UA='second-look/0.1 (+https://github.com/jing-ny/second-look)'; B='https://pmc-oa-opendata.s3.amazonaws.com'
mkdir -p "$OUT"
curl -sS -A "$UA" "$B/?list-type=2&prefix=$ID.&max-keys=500" | sed 's/<Key>/\
<Key>/g' | sed -n 's/^<Key>\([^<]*\)<.*/\1/p' > "$OUT/_keys.txt"
[ -s "$OUT/_keys.txt" ] || { echo "$ID: not in the open-access bucket"; exit 0; }
while read -r K; do
  F="$OUT/$(basename "$K")"
  [ -s "$F" ] && continue
  curl -sS -A "$UA" -o "$F" "$B/$K"; sleep 2
done < "$OUT/_keys.txt"
echo "$ID: $(wc -l < "$OUT/_keys.txt" | tr -d ' ') files"
