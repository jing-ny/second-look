# Method

## Matching
Panels are connected non-white regions of each figure image. Pairs are compared with SIFT keypoints (panels enlarged 3×),
a ratio test, and a RANSAC similarity fit (shift, scale, rotation; also mirrored). A hit needs ≥10 consistent points.

Only candidate pairs get that fit (`candidates.py`; `panelscan.py --exhaustive` fits every pair as before). One FLANN
kd-tree holds every panel's RootSIFT descriptors, at most 1000 per panel (a random sample above that). Every panel queries
it with all its descriptors, plain and mirrored. Per query point, the two nearest other panels get a vote if they are
closer than 0.6 × the third nearest panel (16 neighbours, 64 checks). Pairs with ≥3 votes go to the fit.
This stage can lose leads, never add them. Synthetic benchmark (`tests/bench_candidates.py`, 1,000 panels, 20 planted
copies rotated, rescaled, mirrored or partly overlapping): all 20 kept, weakest planted pair 13 votes, strongest unrelated
pair 5; 35 of 499,500 pairs fitted; 82 s in all on 4 cores, 39 s of it first stage; the index adds about 0.9 GB per million
points. Exhaustive took 306 s on a 300-panel subset (about an hour projected for 1,000) and found the same hits.
Not yet measured on real figures, where unrelated panels of one experiment look alike and more pairs will reach the fit;
small or flat panels with few points are the ones most at risk of dropping out.

## Sorting (`triage.py`, `tiers.py`) — provisional thresholds
| Type | Rule |
|---|---|
| flat | a few grey levels dominate (tables, icons, charts, text) |
| overlap | two boxes of one image that intersect |
| different | after fitting, blurred grey correlation in the matched region < 0.8 |
| channel | picture matches but one colour channel is absent or different |
| label | matched region < 15% of the smaller panel |
| partial | < 30 points and the panels differ outside the matched region |
| similar | correlation < 0.95 or weakest channel < 0.90 |
| **tier 1** | the rest, or ≥ 50 points after a rotation, mirror or rescale |

## Label reading
Pictures taken out of a PDF carry no text, so cards are drawn on the rendered page. A model reads printed labels and answers
icon_or_diagram / same_label / different_label / cannot_tell. It does not re-judge the image match.

## Known limits
- Touching panels are cut as one block; a match inside a block is measured against the block.
- Gel and blot bands at published resolution: no discriminating power in our tests.
- Papers with many supplementary pages are slow; the first runs skipped papers with more than 45 images.
- Labels that exist only in the legend end up as "cannot tell".
- Thresholds were set with a handful of known pairs in view. They are not validated.

## Reproducibility
Record for each run: commit, parameters, package versions, source URL, date, SHA-256 of inputs. (A manifest writer is an open task.)
