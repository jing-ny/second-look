# second-look

## Objective

**Give a careful reader a short, measured list of figure panels in a published paper that are worth checking by eye, and make that check repeatable by anyone.**

That is the whole objective. The project is finished with a paper when a person has a few panel pairs in front of them, each with
numbers, an overlay picture and the printed labels, and can open the journal's own figure and look for themselves.
What the match means, and whether to do anything about it, is the reader's call and happens outside this project.

## Why

Papers sometimes show the same picture twice under different labels. Usually there is an ordinary reason (a shared control,
a zoomed inset, a panel repeated in the supplement); sometimes it is an error that the journal later corrects.
Checking by eye is slow, and automatic matching alone is noisy: in our first run on ordinary papers, about 96% of raw matches
were tables, icons, scale bars and the like. This project does the slow, mechanical part in the open, so that people spend
their attention on the few pairs that need a human.

## Success looks like

- Few pairs per paper reach the human, and we can say how few (measured on random papers).
- Pairs that journals have already corrected are recovered when scanned blind, and we can say how often.
- Anyone can rerun a check and get the same numbers.
- People who try it report what was noise and what was missed, and the defaults improve.

## What it does

1. Fetches an open-access paper's files from the PMC Open Access set.
2. Cuts figures into panels and compares every panel with every other (shift, scale, rotation, mirror).
3. Sorts the matches by type and drops the ordinary ones (tables, icons, single channel against merge, scale bars).
4. Builds a *context card* for each remaining pair and lets a model read only the printed labels: same label, different label, or cannot tell.
5. Gives a person the pairs with different or unreadable labels, each with numbers and an overlay picture.

## What it does not do

- It does not decide what a match means. A match is a prompt to look, nothing more.
- It does not write, format or send comments, reports or messages to anyone. The human checks the journal's original figure and owns whatever they do next.
- It holds no list of papers, authors or results. Share methods and aggregate numbers here, not names.
- It does not get around paywalls, logins or bot checks.

## Status (honest)

Early. On 29 randomly chosen papers the raw scan gave about 5,300 matches; type rules removed about 96%; the label-reading
step is new and has been tested on 23 cards only. Thresholds are provisional. See `docs/LESSONS.md` for what we know and
`EXPERIMENTS.md` for what we don't.

## Quick start

```sh
python -m venv .venv && .venv/bin/pip install -r requirements.txt     # also needs poppler (pdfimages, pdftoppm)
.venv/bin/python tests/test_synthetic.py                              # no network; should print "ok"
scripts/run_paper.sh PMC0000000                                       # any open-access PMCID: fetch, scan, sort
.venv/bin/python scripts/tiers.py work work/out PMC0000000            # tier-1 pairs + contact sheets
.venv/bin/python scripts/context_card.py work/out.json work work/cards
```
Then give the cards to a model with `skills/read-labels.md`, and check what remains by eye (`docs/WORKFLOW.md`).

## Who does what

| Step | Scripts | Model | Human |
|---|---|---|---|
| Choose the paper | | | ✔ |
| Fetch, cut, compare, sort | ✔ | | |
| Read printed labels on context cards | | ✔ | spot-checks |
| Measure the short list (overlay, numbers) | ✔ | | |
| Read the public record (corrections, notices) | | ✔ | ✔ |
| Check on the journal's own full-size figure | | | ✔ |
| Decide whether anything needs raising, and do it | | | ✔ only |

## Contribute

Two ways, both welcome (`CONTRIBUTING.md`):
- **Improve the method**: pick an item from `EXPERIMENTS.md`, run it, open a PR with numbers.
- **Use it and tell us what happened**: open a "lesson" issue. Misses and false alarms are the most useful reports.

## Related tools

ImageTwin, Proofig and FigCheck are established services in this area. We have not evaluated them and make no comparison.
This project is for people who want an open, inspectable workflow they can run and change.

## Licence

MIT. See `LICENSE`.
