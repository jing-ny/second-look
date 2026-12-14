# Method

## Matching
Panels are connected non-white regions of each figure image. Every pair is compared with SIFT keypoints (panels enlarged 3×),
a ratio test, and a RANSAC similarity fit (shift, scale, rotation; also mirrored). A hit needs ≥10 consistent points.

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
Each `run_paper.sh` run writes `work/<PMCID>/manifest.json`: commit (and whether the tree had local changes), command,
parameters, Python/OpenCV/NumPy/Pillow/poppler versions, source URL, UTC time and SHA-256 of every input file. For other
runs, call `scripts/manifest.py <work dir> --inputs <dir> [--source URL] [--params k=v ...]` yourself.
