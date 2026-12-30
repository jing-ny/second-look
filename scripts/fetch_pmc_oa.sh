#!/bin/sh
# Fetch one article's files from the PMC Open Access bucket on AWS (public, no login).
# usage: fetch_pmc_oa.sh <PMCID> <outdir>      e.g. fetch_pmc_oa.sh PMC0000000 data/PMC0000000
# Only works for articles in the PMC Open Access subset. Sleeps 2 s between files.
# Exit code 1 when the bucket cannot be reached or a file fails; run it again to fetch what is missing.
set -eu
ID="$1"; OUT="$2"; UA='second-look/0.1 (+https://github.com/jing-ny/second-look)'; B='https://pmc-oa-opendata.s3.amazonaws.com'
mkdir -p "$OUT"
curl -fsS --retry 3 -A "$UA" -o "$OUT/_listing.xml" "$B/?list-type=2&prefix=$ID.&max-keys=500" || { echo "$ID: could not reach the open-access bucket"; exit 1; }
sed 's/<Key>/\
<Key>/g' "$OUT/_listing.xml" | sed -n 's/^<Key>\([^<]*\)<.*/\1/p' > "$OUT/_keys.txt"; rm -f "$OUT/_listing.xml"
[ -s "$OUT/_keys.txt" ] || { echo "$ID: not in the open-access bucket"; exit 0; }
# An article can be there in several versions (PMC123.1/, PMC123.2/). Take the highest only, not a mix of them.
V=$(sed -n "s/^$ID\.\([0-9][0-9]*\)\/.*/\1/p" "$OUT/_keys.txt" | sort -n | tail -1)
[ -n "$V" ] && { grep "^$ID\.$V/" "$OUT/_keys.txt" > "$OUT/_keys.one"; mv "$OUT/_keys.one" "$OUT/_keys.txt"; }
while read -r K || [ -n "$K" ]; do   # the listing has no newline after its last key; plain `read` would drop that file
  F="$OUT/$(basename "$K")"
  [ -s "$F" ] && continue
  curl -fsS --retry 3 -A "$UA" -o "$F.part" "$B/$K" || { rm -f "$F.part"; echo "$ID: could not fetch $(basename "$K")"; exit 1; }
  mv "$F.part" "$F"; sleep 2
done < "$OUT/_keys.txt"
echo "$ID: $(grep -c . "$OUT/_keys.txt") files"
