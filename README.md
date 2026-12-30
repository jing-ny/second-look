# SecondLook

**Website: <https://jing-ny.github.io/second-look/>** — start there if you want to check a paper or try the tool. This page is for people who want the details.

**Objective: give a careful reader a short, measured list of figure panels in a published paper that are worth checking by eye, and make that check repeatable by anyone.**

## TL;DR

- **The problem is real.** Papers sometimes show the same picture twice under different labels. A visual screen of 20,621 papers found
  problematic duplications in 3.8% of them (Bik et al., mBio 2016). Most repeats are ordinary; some are errors that journals later correct.
- **What this does.** Scripts cut figures into panels, compare every pair, and drop the ordinary matches (about 96% in our first run).
  A model then reads only the printed labels. A person gets the few pairs that remain, with numbers and overlays.
- **A human is accountable.** The output is a lead, never a conclusion. A named person checks the journal's own figure, decides what it
  means, and owns anything they say or do. Nothing here sends anything to anyone. The scan writes no comment; one page of the site puts a
  neutral question together from blanks that the person fills in, after they have checked the journal's figure.
- **Use it** on your own manuscript before submission, on a paper you are reviewing or reading, in teaching, or for aggregate studies.
- **Improve it** by running an open experiment or telling us what was noise and what was missed. No wet lab needed.
- **Status: early.** Thresholds are provisional and the tests so far are small; [docs/STATUS.md](docs/STATUS.md) lists each part and what has been measured.

## Quick start

You need Python 3.12 or newer, `curl`, and poppler (`pdfimages`, `pdftoppm`, `pdftotext`):

```sh
brew install poppler                 # macOS
sudo apt install poppler-utils       # Debian, Ubuntu
```

Then, from a clone of this repo, install once:

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python tests/test_synthetic.py                              # no network; should print "ok"
```

| You have | Run | Result |
|---|---|---|
| **A file**: a PDF, a picture or a folder of figures | `scripts/run_local.sh <file or folder>` | one report to open in a browser |
| **Nothing yet**: you want to look for new pairs | `.venv/bin/python scripts/run_batch.py --scan 25 --minutes 60` | counts and cards for a random batch of open-access papers |
| **A PMCID** of an open-access paper | `scripts/run_paper.sh <PMCID>`, then the two lines below | cards and contact sheets |

**AI agents:** read [AGENTS.md](AGENTS.md) first.

**A paper by PMCID:**

```sh
scripts/run_paper.sh PMC0000000                                       # any open-access PMCID: fetch, scan, sort
.venv/bin/python scripts/tiers.py work work/out PMC0000000            # tier-1 pairs + contact sheets
.venv/bin/python scripts/context_card.py work/out.json work work/cards
```

Replace `PMC0000000` with the PMCID of an article in the PMC Open Access subset. [docs/DEMO.md](docs/DEMO.md) walks
through one real run, step by step, with what each command printed. `run_paper.sh` downloads the article's files from the
public PMC Open Access bucket on AWS, so it needs a network connection; nothing else does.

**A file on your computer:** a manuscript, a downloaded PDF or a folder of figures (PDF, PNG, JPEG, TIFF, BMP):

```sh
scripts/run_local.sh ~/my-manuscript/figures        # or one PDF, or one picture
```

It uses no network and no model, and writes one page to open in a browser: `work/local/<name>/report.html`
under the current folder. `report.json` beside it holds the same result for programs. PDF pages are drawn whole here, so the numbers
differ slightly from a `run_paper.sh` run of the same paper. Running it again
replaces that report. Short guides: [before you submit](site/authors.html), [reviewing or reading](site/readers.html).

**What the output means**

| You see | It means |
|---|---|
| `0 pairs to look at` from `run_local.sh` | Nothing reached the short list. The report says what was not scanned or held no picture panels. |
| `0 cards` from `context_card.py`, `tier1 per paper: [0]` from `tiers.py` | Nothing reached tier 1. The run worked; no pair is left for a person to check. This is the usual result. |
| `N pairs left without a card, in M papers: ...` from `context_card.py` | When the report holds several papers, each gets at most 8 cards, and there are at most 60 in all. The line names the papers and how many pairs each has left. Change it with `--per-paper N` (0: no limit) and with a number after the output folder. |
| `not scanned: Python not found at …`, `not scanned: pdfimages not found` | The tool is not installed yet: make the `.venv` folder, or install poppler (Quick start above). Nothing was downloaded or scanned. |
| `download failed, not scanned; run again` | The package could not be fetched. This says nothing about the paper. |
| `preparing the figures failed`, `comparing the panels failed`, `sorting the hits failed`, each with `not scanned` | A step stopped. The line ends with the step's last message and the path of its log. The paper was not scanned; this is not a clean result. |
| `the PDF holds no pictures` | The PDF's figures are drawn as lines and text, or it has none. Nothing to compare. |
| `the PDF holds N pictures, all smaller than 600 x 500 pixels` | The pictures are there but too small for this pass. `run_local.sh` on the PDF draws whole pages and may still scan it. |
| `no PDF in the open-access bucket` | The article is not in the PMC Open Access subset, or its package holds no PDF, so it cannot be scanned this way. |
| `N images, skipped as too large for this pass` | The article has more than 45 figure images. This pass skips it to keep run time short; see METHOD.md for the limits. |
| `already done` | `work/<PMCID>/triage/triage.json` exists. Delete `work/<PMCID>` to run it again. |

**Memory.** Scanning one paper needs up to about 2.5 GB. `run_batch.py` scans two papers at a time unless you pass `--jobs`,
which fits a computer with 8 GB; use `--jobs 1` with 4 GB, and count 2.5 GB for each job you add. Numbers: [docs/METHOD.md](docs/METHOD.md#memory).

**Reading the labels on the cards.** A model may read the labels of a published paper. Do not send unpublished or confidential figures to one; read those labels yourself. Each card shows the two matched panels inside their figures. The next step is narrow:
someone reads only the printed labels and says whether the two panels are presented as the same thing or as different things.

1. Open a fresh conversation with a chat model that can read images, with no notes about the paper.
2. Paste the text of [`skills/read-labels.md`](skills/read-labels.md), then attach the card images (`work/cards/card_000.jpg`, ...).
   Send a few cards per message if the model limits attachments.
3. The model answers with one JSON line per card, for example:
   `{"card": 0, "label_a": "Fig 3C, control", "label_b": "Fig 3D, treated", "kind": "different_label", "confidence": "high", "note": "two different groups"}`
4. Cards marked `different_label` or `cannot_tell` are the ones a person checks by eye on the journal's own figure.
   Read [docs/WHY.md](docs/WHY.md#before-you-raise-anything) before doing anything with a result.

You can also read the labels yourself; the step needs no model.

**Data tables.** When a paper publishes the numbers behind its figures (Source Data, supplementary CSV or XLSX), one more
script compares every numeric column with every other and reports runs of identical values:

```sh
.venv/bin/python scripts/datarepeats.py SourceData_Fig1.xlsx SourceData_Fig2.xlsx --out work/tables.json
```

It prints one line per pair of sheets that share a run of numbers. Most such lines are the same data shown twice on
purpose; [docs/METHOD.md](docs/METHOD.md#data-tables-datarepeatspy) says what counts and what does not.

**Windows.** The scripts are POSIX shell plus Python. Use WSL (Ubuntu) and follow the Linux lines above.

## Read more

| If you want to know | Read |
|---|---|
| Why this exists, what it will not do, who is accountable | [docs/WHY.md](docs/WHY.md) |
| A pair was left for you: what to do next, step by step | [docs/NEXT.md](docs/NEXT.md), or as a page: [site/found.html](site/found.html) |
| Before you raise a concern anywhere: who posts, how, correcting yourself | [docs/WHY.md#before-you-raise-anything](docs/WHY.md#before-you-raise-anything) |
| What you can use it for | [docs/USES.md](docs/USES.md) |
| Who does what at each step (scripts, model, human) | [docs/WORKFLOW.md](docs/WORKFLOW.md) |
| How a script can tell that two pictures are the same, in plain words | [docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md) |
| How matching and sorting work, and the known limits | [docs/METHOD.md](docs/METHOD.md) |
| What we have learned so far, in numbers | [docs/LESSONS.md](docs/LESSONS.md) |
| How far along it is | [docs/STATUS.md](docs/STATUS.md) |
| Open experiments you can pick up | [EXPERIMENTS.md](EXPERIMENTS.md) |
| How to contribute | [CONTRIBUTING.md](CONTRIBUTING.md) |

## Licence

MIT. See [LICENSE](LICENSE).
