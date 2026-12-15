# Method

## Matching
Panels are connected non-white regions of each figure image. A region of touching panels is then cut along straight
full-height or full-width borders: a thin light or dark separator line, or an abrupt change in content (`split_panels.py`;
`SECOND_LOOK_SPLIT=0` turns this off). Every pair is compared with SIFT keypoints (panels enlarged 3×),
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
- Touching panels are cut only where a straight border runs the whole height or width of the block, and only when both
  sides are at least 40 px and 12% of the block. Not cut: borders that stop part-way (inset panels, L-shaped layouts);
  often not cut: borders between two flat or dark edges with no separator line (fluorescence next to fluorescence),
  separator lines that resizing has blended into the picture (1 px at half size), and small panels (< 40 px). Then a match
  inside a block is still measured against the block. Over-cutting: a straight full-length light/dark edge with texture on
  both sides (a brightness step across a picture, a regular ladder whose bands line up across lanes) can be cut as a
  border. Thresholds were set on synthetic grids only; on synthetic single panels a few in a hundred were cut wrongly
  (straight streaks, fibres), and a few grids of touching panels with no separator were not cut completely.
  On real figures (three inputs, mostly micrograph grids): panels up 11 to 27%, raw hits up by about a third to a half,
  time up 20 to 40%. Most new hits are a single channel against the merged image of the same field inside one grid; they
  are sorted channel or flat and do not reach tier 1 (tier 1 unchanged on the paper checked). A match first seen as
  37 points between a whole block and a panel became 282 points between the one sub-panel and that panel. No gel or blot
  was seen cut through its lanes, but gels with ladders were barely covered by that check.
- Gel and blot bands at published resolution: no discriminating power in our tests.
- Papers with many supplementary pages are slow; the first runs skipped papers with more than 45 images.
- Labels that exist only in the legend end up as "cannot tell".
- Thresholds were set with a handful of known pairs in view. They are not validated.

## Reproducibility
Record for each run: commit, parameters, package versions, source URL, date, SHA-256 of inputs. (A manifest writer is an open task.)
