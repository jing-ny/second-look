# Open experiments

Each has a question, a way to measure it, and what "done" looks like. Take one, say so in an issue, report numbers in a PR.
Use only open-access files and publicly documented notices. Report aggregates; never name a paper that has no published notice.

| # | Question | Measure | Done when |
|---|---|---|---|
| E1 | How often does tier 1 fire on ordinary papers? | tier-1 pairs per paper, before and after label reading, on ≥50 random open-access papers (fixed seed, query recorded: `scripts/pick_sample.py`) | table in `docs/LESSONS.md` |
| E2 | Does the scan recover pairs named in published correction or retraction notices? | recall on ≥30 such pairs, scanned blind (`find_corrections.py --blots` for blot strips) | recall with interval; list of misses by cause |
| E3 | How reliable is label reading? | agreement of two fresh model runs, and against a human, on ≥100 cards | confusion table; cost per card |
| E4 | Which card layout reads best? | E3 repeated for crop-only, page+crop, page+crop+legend text | best layout becomes default |
| E5 | Can touching panels be split? | share of multi-panel blocks cut correctly on 20 figures | new cutter passes synthetic tests |
| E6 | Which thresholds matter? | E1 and E2 while varying one threshold at a time | curves; revised defaults |
| E7 | Speed on papers with large supplements | minutes per paper; hits lost by pre-filtering | no paper skipped for size |
| E8 | Run manifest | commit, parameters, versions, URLs, date, SHA-256 written per run | manifest file + test |
| E9 | A worked demo on a paper whose correction notice is public | every statement taken from the notice's own words | `docs/DEMO.md`, reviewed by the owner before merge |
| E10 | How often do data tables of ordinary papers have matching columns, and why? | `datarepeats.py` hits per paper on ≥30 open-access papers with Source Data (fixed seed), each hit sorted by its legend (same data shown twice / shared control / other) | table in `docs/LESSONS.md` |
