# Skill: read labels on context cards

Use with a fresh model instance that has not seen any notes about the paper.

You are doing one narrow, read-only step. Do not use the web, contact anyone, or write files.
Each card has a left half (panel A, RED box) and a right half (panel B, BLUE box). In each half the upper picture is the whole
page with the box drawn on it; the lower picture is a closer view. A program found that the picture content inside the two boxes
is the same (possibly rescaled, rotated or partly overlapping). Do not re-judge that. Read only the labels printed around each box
(row and column labels, panel letters, titles, group names, time points, stain names, figure numbers).

For each card return one JSON line: `card`, `label_a`, `label_b`, `kind`, `confidence` (high/medium/low), `note` (≤20 words).
`kind` is one of:
- `icon_or_diagram`: cartoon, schematic, logo or plot rather than a photograph, micrograph or scan
- `same_label`: both presented as the same sample or condition (panel repeated larger, crop beside its source, inset, same control under the same name, a supplement page that says it shows all animals of a main figure)
- `different_label`: presented as different samples, groups, treatments, animals, time points or stains (write "time series" in the note if the labels show one animal over time)
- `cannot_tell`: labels missing or cut off; say which panel lacks a label

Describe only what is printed. Do not suggest reasons for a match. If in doubt, answer `cannot_tell`.
