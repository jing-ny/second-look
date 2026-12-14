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

## Fetching politely
- Only open sources that need no login: the PMC Open Access bucket on AWS (`fetch_pmc_oa.sh`) and the Europe PMC REST search (`find_corrections.py`).
- One request every 2 seconds. Files already on disk are not fetched again.
- Every request names the project: `User-Agent: second-look/0.1 (+https://github.com/jing-ny/second-look)`, so a site can see who is calling and where to read about it.
- Neither script calls NCBI E-utilities, so no API key is needed. A new script that does should read the key from an environment variable (`NCBI_API_KEY`), keep the same pause and User-Agent, and never put a key or a personal email address in the repository.
- Stop at logins, paywalls and bot checks.

## Reproducibility
Record for each run: commit, parameters, package versions, source URL, date, SHA-256 of inputs. (A manifest writer is an open task.)
