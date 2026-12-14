# second-look

**Objective: give a careful reader a short, measured list of figure panels in a published paper that are worth checking by eye, and make that check repeatable by anyone.**

## TL;DR

- **The problem is real.** Papers sometimes show the same picture twice under different labels. A visual screen of 20,621 papers found
  problematic duplications in 3.8% of them (Bik et al., mBio 2016). Most repeats are ordinary; some are errors that journals later correct.
- **What this does.** Scripts cut figures into panels, compare every pair, and drop the ordinary matches (about 96% in our first run).
  A model then reads only the printed labels. A person gets the few pairs that remain, with numbers and overlays.
- **A human is accountable.** The output is a lead, never a conclusion. A named person checks the journal's own figure, decides what it
  means, and owns anything they say or do. Nothing here writes or sends anything to anyone.
- **Use it** on your own manuscript before submission, on a paper you are reviewing or reading, in teaching, or for aggregate studies.
- **Improve it** by running an open experiment or telling us what was noise and what was missed. No wet lab needed.
- **Status: early.** Thresholds are provisional and the tests so far are small.

## Quick start

```sh
python -m venv .venv && .venv/bin/pip install -r requirements.txt     # also needs poppler (pdfimages, pdftoppm)
.venv/bin/python tests/test_synthetic.py                              # no network; should print "ok"
scripts/run_paper.sh PMC0000000                                       # any open-access PMCID: fetch, scan, sort
.venv/bin/python scripts/tiers.py work work/out PMC0000000            # tier-1 pairs + contact sheets
.venv/bin/python scripts/context_card.py work/out.json work work/cards
```
Then give the cards to a model with [`skills/read-labels.md`](skills/read-labels.md) and check what remains by eye.

## Read more

| If you want to know | Read |
|---|---|
| Why this exists, what it will not do, who is accountable | [docs/WHY.md](docs/WHY.md) |
| Before you raise a concern anywhere: who posts, how, correcting yourself | [docs/WHY.md#before-you-raise-anything](docs/WHY.md#before-you-raise-anything) |
| What you can use it for | [docs/USES.md](docs/USES.md) |
| Who does what at each step (scripts, model, human) | [docs/WORKFLOW.md](docs/WORKFLOW.md) |
| How matching and sorting work, and the known limits | [docs/METHOD.md](docs/METHOD.md) |
| What we have learned so far, in numbers | [docs/LESSONS.md](docs/LESSONS.md) |
| How far along it is | [docs/STATUS.md](docs/STATUS.md) |
| Open experiments you can pick up | [EXPERIMENTS.md](EXPERIMENTS.md) |
| How to contribute | [CONTRIBUTING.md](CONTRIBUTING.md) |

## Licence

MIT. See [LICENSE](LICENSE).
