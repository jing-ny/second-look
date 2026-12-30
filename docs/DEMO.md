# Worked demo: one paper, from PMCID to a pair worth checking

This walks through the whole pipeline on a paper whose own correction notice names a repeated image. It shows what a real
hit looks like. Every statement about the paper comes from the published correction notice.

**Paper.** Liu N et al. *MiR-451 inhibits cell growth and invasion by targeting MIF and is associated with survival in
nasopharyngeal carcinoma.* Mol Cancer 2013;12:123. doi:[10.1186/1476-4598-12-123](https://doi.org/10.1186/1476-4598-12-123),
PMC3853142. Open access, [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/).

**Correction notice.** Mol Cancer 2026, doi:[10.1186/s12943-026-02595-9](https://doi.org/10.1186/s12943-026-02595-9),
PMC12908383. In the notice's words:

> "Due to the similarity in file naming between the migration and invasion assay images of SUNE1, we mistakenly saved an image
> of SUNE1-miR-451 migration group into the folder of SUNE1-miR-451 invasion group, making the careless mistake of images
> overlap in Figure 3C and 3D during figure assembly. The authors have now provided the correct images for Figure 3D."

The notice prints the corrected figure. The original article's files in the PMC Open Access bucket still hold the figure as
first published, which is why this paper works as a demo.

## Run it

From a fresh clone, after the install line in the README. The first command downloads the article's files, so it needs a
network connection; the other two do not.

```sh
scripts/run_paper.sh PMC3853142
.venv/bin/python scripts/tiers.py work work/demo PMC3853142
.venv/bin/python scripts/context_card.py work/demo.json work work/demo_cards
```

What each step printed on 2026-12-16 (commit 03654be, macOS, Python 3.14, OpenCV 5.1):

| Step | Output | Meaning |
|---|---|---|
| `run_paper.sh` | `PMC3853142: 5 images, 45 panels, 1 hits: {'same': 1}` | 5 figure images were cut into 45 panels and candidate pairs were compared. One pair matched, and the sorting rules call it `same`: the matched areas agree closely in grey level and in every colour channel. It took 20 s. |
| `tiers.py` | `tier1 per paper: [1]` | That pair passes into tier 1, the short list for a person. |
| `context_card.py` | `1 cards in work/demo_cards` | One card was drawn for the label-reading step. |

`work/PMC3853142/manifest.json` records the commit, the parameters, the tool versions, the source URL and a SHA-256 for every
input file. Someone else can check that they ran on the same files.

## The hit

| | First panel (red box) | Second panel (blue box) |
|---|---|---|
| Page image | `p0-002.png` (Fig 3) | `p0-002.png` (Fig 3) |
| Box, px | 263, 513 – 473, 675 | 1243, 513 – 1454, 675 |

- 175 matched points; scale 1.00; rotation 0°.
- Correlation over the shared area: 0.96.
- About 29% of each panel is shared: the two photos overlap in a vertical strip, the left edge of one and the right edge of the
  other.

The count of matched points can differ by a few between systems. A second run on 2026-12-26 (Linux, Python 3.13, OpenCV 5.1,
poppler 24.02) printed the same three lines and gave the same boxes, scale, correlation and shared area, with 179 matched points.

![Context card for the one tier-1 pair](img/demo_card.jpg)

*Context card as the pipeline draws it, from that second run. Upper half: whole page with the box; lower half: closer view.
From Liu et al., Mol Cancer 2013, [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/); boxes and layout added.*

## Label reading

In normal use, the card goes to a fresh model with [`skills/read-labels.md`](../skills/read-labels.md), which reads only the printed labels. For this demo a person read the labels from the card:

- First panel: Fig 3C, row SUNE-1, column miR-451 (the migration assay, per the legend)
- Second panel: Fig 3D, row SUNE-1, column miR-451 (the invasion assay, per the legend)
- So the kind is `different_label`: two different assays.

A fresh model (Claude, one run on 2026-12-16), given only the skill and this card as they were then (both called the two
panels A and B), gave the same kind:

```json
{"card": 0, "label_a": "Figure 3C, migration, SUNE-1, miR-451", "label_b": "Figure 3D, invasion, SUNE-1, miR-451", "kind": "different_label", "confidence": "high", "note": "Same cell line and treatment; panel C is labelled migration, panel D invasion."}
```

One card says nothing about how reliable label reading is in general; that is E3.

Kept for a person to check by eye.

## What a person does next

Open the journal's own Figure 3 and compare the two panels at full size. Here the journal has already published a correction
that names this pair, so there is nothing left to raise. On a paper without a notice, read
[WHY.md](WHY.md#before-you-raise-anything) before doing anything with a result.

## What this demo does and does not show

- It shows the pipeline end to end on real files, and one hit that a published notice confirms.
- It is one paper. How often tier 1 fires on ordinary papers (E1) and how many notice-named pairs it finds (E2) are measured
  separately; see [LESSONS.md](LESSONS.md) and [EXPERIMENTS.md](../EXPERIMENTS.md).
