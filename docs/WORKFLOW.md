# Workflow

Each step names who acts. "Model" means a language model reading images; "human" means you.

| # | Step | Who | Output |
|---|---|---|---|
| 1 | Choose a paper. Note why. | human | PMCID |
| 2 | `run_paper.sh`: fetch from the PMC OA set, prepare figures, scan panels, sort hits by type | scripts | `triage.json` |
| 3 | `tiers.py`: keep pairs with the same picture content | scripts | tier-1 list, contact sheets |
| 4 | `context_card.py`: page-level cards for each tier-1 pair | scripts | cards |
| 5 | `skills/read-labels.md`: read printed labels only, one of four answers | model (a fresh instance that has not seen your notes) | one line per card |
| 6 | For "different label" and "cannot tell": `overlay.py` for numbers and a difference picture | scripts | measurements |
| 6b | If the paper publishes Source Data or supplementary tables: `datarepeats.py` for columns of numbers that repeat | scripts | sheet pairs with counts |
| 7 | Read legends and Methods for an ordinary explanation (shared control, same animal over time, inset) | model drafts, human reads | note per pair |
| 8 | Look up corrections and notices for the paper (Crossref `updated-by`, the journal page) | model or human | already-corrected / not |
| 9 | Open the journal's own full-size figures and check each remaining pair by eye | **human** | keep / drop |
| 10 | Ask a second person | **human** | agreement or not |
| 11 | Decide what, if anything, to do | **human only** | outside this project |

For files on your own computer (a manuscript, a PDF under review), `run_local.sh` does steps 2 to 4 and the measurements of
step 6 without a network and writes one report. For step 5, a model may read the labels of a published paper; for an unpublished or confidential one, read them yourself.

Rules that hold at every step: describe what matches what, with numbers; do not guess at reasons or intent; if labels or
legends give an ordinary explanation, drop the pair and write down why.

## Summary

| Step | Scripts | Model | Human |
|---|---|---|---|
| Choose the paper | | | ✔ |
| Fetch, cut, compare, sort | ✔ | | |
| Read printed labels on context cards | | ✔ | spot-checks |
| Measure the short list (overlay, numbers) | ✔ | | |
| Compare data tables (Source Data) | ✔ | | |
| Read the public record (corrections, notices) | | ✔ | ✔ |
| Check on the journal's own full-size figure | | | ✔ |
| Decide whether anything needs raising, and do it | | | ✔ only |

