# Method

For the idea in plain words, read [HOW-IT-WORKS.md](HOW-IT-WORKS.md) first.

## Which pictures are scanned
For a paper from the PMC open-access bucket, `prep_pdf_figs.py` takes the images inside the article PDF, the pages of
supplementary PDFs, and the image files (TIFF, JPEG, PNG) that the article's XML lists as supplementary material. It leaves
out the figure files that the XML lists under `<fig>`: on 23 papers those were the web-size copies, about 800 px on the long
side against about 2,000 px inside the PDF, and one seventh of the pixels. Supplementary files in other formats (Word,
PowerPoint, archives) are not opened. A paper with more than 45 pictures is not scanned; supplementary image files are left
out, the last in the order of their file names first, where they would take a paper over that limit, and the line that `run_paper.sh` prints says how many.

The small figure files are still used, to say which figure a picture is. `figure_names.py` compares each scanned picture
with them as a 48 × 48 grey thumbnail and, on a match (correlation ≥ 0.9, nearly the same shape), gives the picture the
label ("Figure 4") and caption that the XML holds for that file. The card's first line then names the figure, and
`cards.json` and `summary.json` carry `figure_a`, `caption_a`, `figure_b`, `caption_b`. When two figure files are the same picture, the label names both ("Figure 3 or Figure 8"). A picture that is not the
whole of a figure file is looked for inside each of them (#91), because a PDF often holds a figure in pieces, or without its
printed letters, or with other margins: SIFT points, one upright placement with ≥ 30 consistent points that covers ≥ 80% of the
picture or of the figure file, and a blurred grey correlation of ≥ 0.85 there. When a second figure file fits about as well, both
labels are given. A picture that is on no figure file gets no label (most supplementary pages and files). Nothing is guessed from the order of pages. The
caption on the card with `--layout page+crop+legend` still comes from the PDF's text; the two can be compared.

Panels are connected non-white regions of each figure image. A region of touching panels is then cut along straight
full-height or full-width borders: a thin light or dark separator line, or an abrupt change in content (`split_panels.py`;
`SECOND_LOOK_SPLIT=0` turns this off). Pairs are compared with SIFT keypoints (panels enlarged 3×, large ones less; see [Memory](#memory)),
a ratio test, and a RANSAC similarity fit (shift, scale, rotation; also mirrored). A hit needs ≥10 consistent points.
The ratio test is computed with one matrix product (`knn.py`) and gives the same matches as OpenCV's brute-force matcher
(`tests/test_knn.py`).

Only candidate pairs get that fit (`candidates.py`; `panelscan.py --exhaustive` fits every pair as before). One FLANN
kd-tree holds every panel's RootSIFT descriptors, at most 1000 per panel (a random sample above that). Every panel queries
it with all its descriptors, plain and mirrored. Per query point, the two nearest other panels get a vote if they are
closer than 0.6 × the third nearest panel (16 neighbours, 64 checks). When the third panel is as close as the first two
(a picture used four or more times), the point votes instead for every panel before the first gap in distance
(d_j + 0.02 < 0.6 × (d_j+1 + 0.02)); without this, a picture used four or more times got no votes at all, so a copy in
a paper with many repeated elements could be crowded out. Pairs with ≥3 votes go to the fit.

When all panels together have no more than 64 points, the index is a plain list that is searched in full: with hardly more points than
neighbours asked for, OpenCV's tree search can stop with an error, and the paper was then not scanned.
This stage can lose leads, never add them. Synthetic benchmark (`tests/bench_candidates.py`, 1,000 panels, 20 planted
copies rotated, rescaled, mirrored or partly overlapping): all 20 kept, 35 of 499,500 pairs fitted, 87 s in all on 4
cores, 39 s of it first stage; the index adds about 0.9 GB per million points. `tests/test_candidates.py` also plants
one picture used 4 and 8 times (identical, and with light noise) and checks every pair of copies is kept.

Measured on real figures (five papers scanned before, default against `--exhaustive`, run by a second contributor
and compared with `tests/compare_hits.py`): **the default run does not give an identical hit list, and it can lose a
tier-1 hit.** Two papers lost no hits; with the gap rule the other three lost 2, 3 and 68. Of those, one was tier 1: 13 points between two
neighbouring lanes of one uncropped blot (scale 0.98), on one paper of five; it was not checked whether the first stage
or the fit dropped it. The other lost hits had at most 39 points and were sorted label, similar, different, channel,
nofit or flat. Before the gap rule the paper that now loses 68 lost 99, among them an identical strip repeated on six pages
(800 points or more); all 26 of those are now kept. The default run was 10 to 20 times faster (17 s against 213 s on a
240-panel paper). Two papers over the old 45-image limit (364 and 197 panels) took 46 s and 39 s with a peak memory of
3.6 and 4.7 GB. Use `--exhaustive` when every pair must be fitted.
To check a new paper or setting, run both and compare: `compare_hits.py <default triage.json> <exhaustive triage.json>`
lists any tier-1 hit lost.

### Memory
SIFT needs about 235 bytes for each pixel it is given (measured from 1.5 to 35 megapixels), so the peak follows the **largest
panel** of a paper, not the number of panels. With every panel enlarged 3×, one panel that filled a page could need 14 GB.
A panel is now enlarged 3× only up to 8 megapixels after enlarging (about 940 × 940 px before); a larger one is enlarged less
(`enlarge.py`). Descriptors are kept as bytes, which takes a quarter of the memory and changes no result.

| Panels in the paper | Largest panel, enlarged 3× | Peak before | Peak now |
|---|---|---|---|
| 618 | 0.8 megapixels | not measured | 0.5 GB |
| 211 | 31.7 | 7.4 GB | 1.9 GB |
| 16 | 52.6 | 12.4 GB | 2.1 GB |
| 39 | 60.0 | killed at 13.8 GB | 2.1 GB |

The highest peak seen now was 2.4 GB. Nine papers with the largest panels we have, scanned two at a time (`panelscan.py`, then
`triage.py`) inside a 7 GB limit, as on a computer with 8 GB: all nine finished, 4.6 GB at most for both together. The code
before this change was killed on the first two.

What it does to the results. A paper without a panel over the limit gives the same files as before (checked on 2 papers, with
618 and 286 panels). Of 306 papers with a tier-1 pair, from one random draw, 47 have a panel over the limit. On 20 of those 47
the hit list changed a little: 1,307 hits before and 1,300 now. None of their 86 tier-1 pairs was lost, and 3 were added (one had no
repeatable fit before, one was sorted similar, one was not found). Papers without a tier-1 pair were not compared.

### Plots, turned or mirrored (`plot_match.py`)
A separate pass, not yet part of `run_local.sh`, `run_paper.sh` or `run_batch.py`: `scripts/plot_match.py <folder of figure png> <outdir>`.
The panel scan matches small details. In a flow plot or a scatter plot those are the axis numbers and printed words, so when one plot
shows the points of another reflected over the diagonal, no pair is proposed (#77). This pass looks for two dark axes that meet at
the lower left (each at least 60 px), takes the area inside, leaves out long straight lines (frames, gates, quadrants), drops areas without scattered points (bar charts, curves), and compares
every two such areas in 8 orientations: 4 turns, each with and without a mirror. What is compared is the fine detail (blur of 1 less
blur of 2, at 128 x 128), not the outline of the cloud. A pair is **turned** when one orientation other than as printed agrees by
0.35 or more and by 0.2 more than the next best. Density plots (a white ground and a solid cloud that runs from blue or violet
to green or yellow) are compared by their colours instead, at 64 x 64 (blur of 1.5 less blur of 4), and must agree by 0.8 or more in the turned
orientation, by 0.2 more than the next best. Turned pairs get a card. `plots.json` says for each pair whether points or colours found it. Pairs that agree **as printed** (0.6 or more) are counted and
listed in `plots.json` and get no card: most are one embedding coloured by several genes. Colours alone never put a pair in that list.

Limits. Both plots need drawn, dark axes over the same range of values: with 2% of the range missing from one plot the pair was
still found in 69 of 71 planted copies, with 4% in 44 and with 6% in 17. Printed words inside the data area are not taken out for the points; for the colours, black words are.
Colours do not tell two samples with the same populations apart, and a plain cloud with one centre can agree with another one.
Contour plots and density plots in one colour or in other colours are not compared.
Plots with grey, white or no axis lines are not found. The numbers are in [LESSONS.md](LESSONS.md).

### Across papers
`scan_together.py` takes a folder with one subfolder of figure images per paper, puts every panel in one pool and runs the
same scripts on it. Matches inside one paper are dropped after `panelscan.py`; what is left goes through `triage.py` and
`tiers.py` as usual and gets a card for each pair. It compares the papers that it is given, tens and not thousands. It is
not a search of the literature.

The output folder must be new or empty. A picture in the pool is named by the number of its paper, and the paper is looked up
by that number, so folder names cannot be mistaken for one another. The run stops with an error, and writes no `across.json`,
when a step leaves no result or when the cards do not match the pairs one for one. The first version (before #73 was reviewed)
did none of this: it could merge two papers whose folder names differed only in underscores, count a match between two
papers as one inside a paper, reuse results of an earlier run, stop at 500 cards without saying so, and delete pictures in a
neighbouring folder when the output folder's name held `[`, `*` or `?`. An independent review found these with made-up
folders; `tests/test_scan_together.py` now holds those cases.

One measurement of whether it runs, not of what it finds, on a 4-core cloud machine with other work running beside it: 24 papers drawn at random, 226 images,
2,945 panels, 13 minutes, peak memory 4.3 GB. Every panel's keypoints are held at once, so memory grows with the number of
panels and not only with the largest one. The scan found 50 matches between two papers and 1,861 inside one paper.
The 50 are matches between panels, not 50 pairs of papers. All 50 were sorted as flat areas of one colour by the rules, and
no person checked that; none was left for a person. These papers have nothing to do with each other, so that is the expected
answer. It says nothing about papers that do share a picture: no set with known shared pictures has been scanned, so there is
no figure for how many it finds or misses, and the only test is on made-up figures (`tests/test_scan_together.py`). That
measurement was made with the first version; the folder names in it held no underscores or pattern characters and each run
had its own new folder, so the faults above are not expected to have touched it, but it was not run again.

## Sorting (`triage.py`, `tiers.py`) — provisional thresholds
Values live in `scripts/thresholds.py`; `tests/test_triage.py` has one synthetic case per type.

| Type | Rule |
|---|---|
| flat | a few grey levels dominate (tables, icons, charts, text) |
| overlap | two boxes of one image that intersect |
| different | after fitting, blurred grey correlation in the matched region < 0.8. Exception, to tier 1 (#92): with ≥ 30 points over ≥ 15% of the smaller panel, every colour channel that is not faint agrees at ≥ 0.90 once the near-white parts of either panel are left out, and one of them has a spread of 8 or more there. That is one picture under white print that only one panel carries, or that sits elsewhere on the other: a scale bar, a label, arrowheads. Not when a channel is there in one panel and all but missing in the other, which is a picture beside its merge, nor when under half of the matched region is left after that: on a light ground the ground itself is near white, and whatever only one panel has would go with it |
| channel | picture matches but one colour channel is absent or different. A channel that is faint in both panels (under a third of the strongest channel's spread) is not counted: heavy JPEG saving scrambles it. Exception, to tier 1, also for a pair typed "different": with ≥ 30 points over ≥ 15% of the smaller panel and a non-graphic matched region, one channel agrees (≥ 0.95) while another, about as strong in both panels, does not (< 0.6): one staining layer the same, another not. For this exception alone, the near-white parts of either panel are left out, because white labels, arrows and scale bars are in every channel and would make an empty channel agree; where a merge is so bright that it turns white, that part is left out too. The weakest channel (`min_channel`) is still measured with the white parts in. `triage.json` keeps each channel's spread and correlation, measured without them, under `channels` |
| label | matched region < 15% of the smaller panel, or both matched regions look like sharp printed letter strokes on a smooth ground (words in pathway drawings, docking residue labels, numeric tables; #76). `triage.json` records `graphic_a` and `graphic_b` (`smooth`, `sharp`, `edge_p95`, `ortho` — rotation-invariant bidirectional orthogonal edge alignment `r4 * (1 - r2)`, and `glyph` — share of interior max-channel gradient energy on ≥ 2 aligned letter-like strokes). Both panels are measured on their native pixels and both must match; repeated charts and plots (bar charts, box plots, violin plots, flow plots), blots with white gaps, and fluorescence pictures with scale bars and printed names are kept for a person. On a dark ground (`ground`, the median of the strongest channel, under 115) print alone is not enough: when the picture left without the near-white print agrees in every channel that is not faint (as in #92), the pair is kept for a person, because a dim picture with names printed large on it looks like words. Two marks on a line count as letters only when both are thin |
| partial | < 30 points and the panels differ outside the matched region |
| similar | correlation < 0.95 or weakest channel < 0.90, unless the match is strong: ≥ 100 points over ≥ 30% of the smaller panel, correlation ≥ 0.90, and no colour channel more than 0.03 below it. A strong match goes to tier 1 |
| **tier 1** | the rest, or ≥ 50 points after a rotation, mirror or rescale |

The fit used for these measures is first one scale (rotation, scale, shift). `triage.py` then refits the same matches with
separate x and y stretch and uses that refit when it keeps at least 1.2 times as many consistent points and the axes stay
square (skew < 0.1, x/y ratio within 1.5). The factor 1.2 is provisional: it was chosen on the same 131 papers it was
measured on (tier 1 615 -> 638, 24 pairs gained, 1 lost; with 1.0 it was 40 gained, 21 lost, mostly pairs that gained few
or no points), so it needs checking on fresh papers. Each measured hit records `fit` (partial / affine), `partial_inliers`, `refit_inliers`,
`stretch_x`, `stretch_y` and `stretch_ratio`. A ratio well away from 1 means one picture was resized unevenly; the refit
only changes the measures of pairs the scan already reported (issue #24). On a synthetic copy stretched 1.07 × 1.18 the
matched region goes from 20% to 99% of the panel (`tests/test_affine_refit.py`).

**Order of the cards in a batch.** `run_batch.py` draws cards for the first 8 tier-1 pairs of a paper: moved first, then
across two images, then most points. Pairs that only show a whole figure again in another PDF of the same paper come after all
others (`figure_repeats.py`): a supplement often holds the main text once more, and every panel then matches itself at
another size. A pair counts as such a repeat when at least three panels of the one picture sit at the same place in the
other, under one shared size and shift, and the pair is one of them. Nothing is dropped, and `summary.json` counts them
(`ranked_last`). On 421 papers with 5,279 tier-1 pairs from one random draw, 455 pairs in 21 papers were moved down and 83 pairs
got a card in their place. Of 437 pairs whose labels had been read before, 65 were moved down: 60 with the same label
and 5 icons or diagrams, none with different labels. In one paper the pair that mattered went from rank 33 to rank 3.

## Label reading
Pictures taken out of a PDF carry no text, so cards are drawn on the rendered page. A model reads printed labels and answers
icon_or_diagram / same_label / different_label / cannot_tell. It does not re-judge the image match.

## Data tables (`datarepeats.py`)
Some journals publish the numbers behind each figure (Source Data, supplementary CSV or XLSX). `datarepeats.py` reads
every numeric column in those files and reports pairs of columns whose values line up, at some row offset, and are
mostly identical: how many aligned values match, the longest identical stretch, and each position where they differ,
sorted into a sign change, a whole number in place of a decimal, a one-character change, or other.
Only informative values count as evidence: not whole numbers, and at least 3 significant digits. Axes (voltage steps,
time points, concentrations) repeat in every table and are left out that way; so is a column whose values are mostly
round after 10**x, e**x or 2**x (a log dose axis) or mostly evenly spaced. The log rule needs at least 3 different
round values, fewer than 20% of them equal to 1, so p-values, columns of tiny measured values (0.0002) and constant
columns stay in. Whole numbers never count, so columns of
counts (cells, colonies) cannot match. A pair needs at least 8 matching informative values, making up at least 80% of
the informative values at that offset (`--min-info`, `--min-share`). Pairs between the same two sheets are reported as
one group. A file with more than 1,000,000 filled cells (`--max-cells`) is skipped with a message: large omics tables
are slow and their columns often coincide by construction (coverage columns, a filtered copy of a column). The limit
counts cells, not megabytes, because Source Data workbooks are often large only for their embedded pictures (a 5 MB
limit skipped a 14 MB workbook that held 4 of the 10 pairs below). Each file's cell count is saved in the output.
A hit means only that the numbers match. The same measurement plotted in a main and an extended figure, or a shared
control, matches too; the legends and Methods decide. On the supplementary tables of 14 open-access papers (first
version, before the axis rule and grouping) 172 column pairs came up in 9 papers: 136 were a sheet that combines all
figures repeating each figure's sheet, 11 omics columns that coincide by nature, 5 repeated statistics output, 4 the
same data under labels that agree, 3 a log10 dose axis, 3 unexplained shared rows, and 10 the same numbers where the
labels say they should differ, left for a person to read.

## Known limits
- Touching panels are cut only where a straight border runs the whole height or width of the block, and only when both
  sides are at least 40 px and 12% of the block. Not cut: borders that stop part-way (inset panels, L-shaped layouts);
  often not cut: borders between two flat or dark edges with no separator line (fluorescence next to fluorescence),
  separator lines that resizing has blended into the picture (1 px at half size), and small panels (< 40 px). Then a match
  inside a block is still measured against the block. Over-cutting: a straight full-length light/dark edge with texture on
  both sides (a brightness step across a picture, a regular ladder whose bands line up across lanes) can be cut as a
  border. Thresholds were set on synthetic grids only; on synthetic single panels a few in a hundred were cut wrongly
  (straight streaks, fibres), and a few grids of touching panels with no separator were not cut completely.
  On real figures (three inputs, mostly micrograph grids): panels up 11 to 27%, raw hits up by a fifth to a half,
  time up 20 to 40%. Most new hits are a single channel against the merged image of the same field inside one grid; they
  are sorted channel or flat and do not reach tier 1 (tier 1 unchanged on the paper checked). A match first seen as
  37 points between a whole block and a panel became 282 points between the one sub-panel and that panel. No gel or blot
  was seen cut through its lanes, but gels with ladders were barely covered by that check.
- Gel and blot bands at published resolution: no discriminating power in our tests.
- Papers with many supplementary pages are slow. `run_paper.sh` still skips papers with more than 45 images (E7), although two such papers (364 and 197 panels) took under a minute each with the default first stage.
- Cards are limited, so a paper with many tier-1 pairs is not shown whole: 8 per paper in a batch (`run_batch.py --top`) and when
  `context_card.py` gets a report with several papers (`--per-paper`), taken in the order of the contact sheets (moved, then
  across two images, then most points). `context_card.py` prints how many pairs of which paper have no card. The contact sheets
  of `tiers.py` are not cut by this limit.
- Labels that exist only in the legend end up as "cannot tell" with the default cards; `context_card.py --layout page+crop+legend` types the legend
  from the PDF text layer onto the card (whether that helps is E4; score runs with `score_labels.py`).
  Poppler versions tried for the legend: 26.04 (macOS), where `pdftotext -bbox-layout` aborts on some PDFs and the card
  falls back to plain `pdftotext -layout` (which caption it took is said in the legend heading); 24.02 (Linux), where
  both routes worked on a small test PDF. The heading on each card says which route was used.
  When the panel's page has no caption (a figure that fills its page), the card takes a caption that starts in the top
  40% of the next page, and the heading says so. When a page has captions of more than one figure, the plain route takes the
  one nearest the panel if the panel's place on the page is known. Checked on 126 real PDFs (86 pages with captions of two or
  more figures, a place just above each caption, 194 places): the plain route gave the same figure as the positioned route at
  180 places, against 91 when it took the first caption (#22). Poppler 24.02 only.
- Thresholds were set with a handful of known pairs in view. They are not validated.

## Fetching politely
- Only open sources that need no login: the PMC Open Access bucket on AWS (`fetch_pmc_oa.sh`) and the Europe PMC REST search (`find_corrections.py`, `pick_sample.py`).
- One request every 2 seconds. Files already on disk are not fetched again.
- Every request names the project: `User-Agent: second-look/0.1 (+https://github.com/jing-ny/second-look)`, so a site can see who is calling and where to read about it.
- Neither script calls NCBI E-utilities, so no API key is needed. A new script that does should read the key from an environment variable (`NCBI_API_KEY`), keep the same pause and User-Agent, and never put a key or a personal email address in the repository.
- Stop at logins, paywalls and bot checks.

## Reproducibility
Each `run_paper.sh` run writes `work/<PMCID>/manifest.json`: commit (and whether the tree had local changes), command,
parameters, Python/OpenCV/NumPy/Pillow/poppler versions, source URL, UTC time and SHA-256 of every input file. For other
runs, call `scripts/manifest.py <work dir> --inputs <dir> [--source URL] [--params k=v ...]` yourself.
