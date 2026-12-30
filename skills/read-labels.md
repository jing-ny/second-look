# Skill: read labels on context cards

Use with a fresh model instance that has not seen any notes about the paper.

You are doing one narrow, read-only step. Do not use the web, contact anyone, or write files.
Each card has a left half (the first panel, RED box) and a right half (the second panel, BLUE box). In each half the upper picture is the whole
page with the box drawn on it; the lower picture is a closer view (crop-only cards have just the closer view). A program found that the picture content inside the two boxes
is the same (possibly rescaled, rotated or partly overlapping). Do not re-judge that. Read only the labels printed around each box
(row and column labels, panel letters, titles, group names, time points, stain names, figure numbers).
If a half has typed text under it ("legend, page N"), that is the figure legend taken from the PDF text of the same page;
read it like the labels printed on the page.
A block headed "page N text" is not a legend: no legend was found, so it is other text from that page. Do not take labels from it.

For each card return one JSON line: `card`, `label_a` (what is printed for the first panel), `label_b` (for the second), `kind`,
`confidence` (high/medium/low), `note` (≤20 words).
`kind` is one of:
- `icon_or_diagram`: cartoon, schematic, logo or plot rather than a photograph, micrograph or scan
- `same_label`: both presented as the same sample or condition (panel repeated larger, crop beside its source, inset, same control under the same name, a supplement page that says it shows all animals of a main figure)
- `different_label`: presented as different samples, groups, treatments, animals, time points or stains (write "time series" in the note if the labels show one animal over time)
- `cannot_tell`: labels missing or cut off; say which panel (first or second) lacks a label

Describe only what is printed. Do not suggest reasons for a match. If in doubt, answer `cannot_tell`.

## Measuring the reader: two independent reads, scored (for the person running this step, not for the reader)

1. Make the cards once: `context_card.py [--layout crop|page+crop|page+crop+legend] <tiers json> <work root> <cards dir>`
   (`page+crop` is the default; `page+crop+legend` types the legend from the PDF text layer of the same page under each half).
2. Give the same cards and only this file to two fresh model instances that share no notes and have not seen each other's
   answers. Save each reply as it came back, one file per run (`run1.jsonl`, `run2.jsonl`); text around the JSON lines is fine.
3. Optionally a person answers the same cards: one line per card, `{"card": 12, "kind": "same_label"}` or `12 same_label`.
4. `python -I scripts/score_labels.py run1.jsonl run2.jsonl [--truth human.txt] [--json scores.json]`
   prints the agreement of all runs, per pair a 4×4 table with Cohen's kappa, counts by confidence, the cards where runs
   disagree, and accuracy against the person's answers. Look at the disagreeing cards by eye; report aggregates only.

For a layout comparison (E4), make one set of cards per layout and repeat steps 2-4 for each set.
