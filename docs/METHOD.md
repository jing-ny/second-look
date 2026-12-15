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
- Labels that exist only in the legend end up as "cannot tell" with the default cards; `context_card.py --layout page+crop+legend` types the legend
  from the PDF text layer onto the card (whether that helps is E4; score runs with `score_labels.py`).
  Poppler versions tried for the legend: 26.04 (macOS), where `pdftotext -bbox-layout` aborts on some PDFs and the card
  falls back to plain `pdftotext -layout` (first caption on the page, said in the legend heading); 24.02 (Linux), where
  both routes worked on a small test PDF. The heading on each card says which route was used.
- Thresholds were set with a handful of known pairs in view. They are not validated.

## Reproducibility
Record for each run: commit, parameters, package versions, source URL, date, SHA-256 of inputs. (A manifest writer is an open task.)
