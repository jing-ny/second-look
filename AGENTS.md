# For AI agents

You were probably asked to check the figures of a paper with this tool. This page is enough to do that.

## Before you look at any figure

**Ask whether the paper is published**, unless the user has said so or it is plainly a public article. The scan runs on this
computer and is always fine. What matters is you: figures you open are sent to the service you run on.

- **Published:** you may open the pictures and read the printed labels.
- **Unpublished, under review, or you do not know:** do not open the figures, the report's pictures or the PDF's text. Give the user
  the numbers from `report.json` and the path of `report.html`, and let them read the labels.

## Run it

Needs Python 3.12 or newer and poppler (`brew install poppler`, or `sudo apt install poppler-utils`). From a clone of this repository:

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
scripts/run_local.sh /path/to/paper.pdf        # a PDF, a picture, or a folder of them; no network
```

Memory: up to about 2.5 GB for each paper being scanned. `run_batch.py` scans two at a time by default, which fits 8 GB;
pass `--jobs 1` on a machine with 4 GB, and count 2.5 GB for each job you add (docs/METHOD.md, "Memory").

For a paper in the PMC Open Access subset with no file at hand, use `scripts/run_paper.sh <PMCID>` instead (see README.md).

The last lines printed say where the results are. By default, in `work/local/<name>/` under the current folder:

| File | What it is |
|---|---|
| `report.json` | Read this one. The pairs with their numbers, what was not scanned, and the paths of the pictures below |
| `report.html` | The same for a person, in a browser. Large, because the pictures are inside it |
| `scan/cards/card_000.jpg` | Pair 1: both panels boxed in their figures, with the printed labels |
| `scan/cards/compare_000.jpg` | Pair 1: the first panel laid onto the second, the second, and their difference (white = same) |

In `report.json`, `a` and `box_a` are a pair's first panel (red box in the pictures), `b` and `box_b` its second (blue box).
Say "first panel" and "second panel", not A and B: figures print those letters on their own panels.

If you cannot run commands, say so, and point the user to `site/readers.html` or `site/authors.html`.

## Scan a random batch of open-access papers

If the user asks you to look for new pairs, and not to check one paper:

```sh
.venv/bin/python scripts/run_batch.py --scan 25 --minutes 60      # needs network; each run draws other papers
```

It draws published open-access articles at random from the PMC bucket, scans those whose text mentions imaging or blots, and
writes `work/batch/summary.json`: the counts, and one card per pair to read, with the figure's label and caption from the
article (`figure_a`, `caption_a`, `figure_b`, `caption_b`) when the picture could be matched to a figure file. These papers are published, so you may open the
cards. Then, for each card, do the two steps below (labels, then legend and methods), and give the user a short list.

Three numbers, and they are not the same thing. Give the user all three, with these words:

| Word | What it counts | In one draw of ours |
|---|---|---|
| **drawn** | papers taken at random from the bucket | 1315 |
| **scanned** | drawn papers that mention imaging or blots often enough; only these are compared | 328, a quarter |
| **left for a person** | scanned papers that still have a pair after you read the labels, legend and methods | 10, about 1 in 33 scanned |

`--scan 25` stops after 25 papers scanned (about 100 drawn). The seed comes from the clock unless you pass `--seed`, so two
people do not draw the same papers; `summary.json` records it.

**Until the first one.** If the user asks you to go on until something turns up: run `--scan 25`, read the cards, and stop
as soon as one paper is left for a person. Otherwise run it again, which adds to the same folder and scans nothing twice.
Stop after four rounds (100 scanned) even with nothing, and say so. In our draw the chance of at least one was about half
after 25 scanned, nearly four in five after 50 and more than nine in ten after 100.

How long: about 1 minute per scanned paper at the median (1.6 on average) on a 4-core cloud machine, so a round of 25 is
roughly half an hour (less with `--jobs`). That is one draw on one machine: your computer, your network and the papers you
draw will change it. Reading the cards afterwards is not counted.

If `summary.json` counts **errors**, say how many: those are papers whose scan did not finish (most often a download that
was refused), and they are not scanned papers. `--retry-errors` tries them again. Many errors and nothing scanned usually
means this machine cannot reach the bucket.

- Most cards have an ordinary reason. Expect to set aside nearly all of them, and say how many you set aside and why.
- Check Europe PMC or the journal page for a correction, retraction or expression of concern before you list a pair.
- Tell the user counts and the short list only. Do not publish a list of the papers scanned, and keep `work/` out of commits.
- Before anything is raised, the user compares the journal's full-size figure themselves.

## Read the labels (published papers only)

For each pair, follow [skills/read-labels.md](skills/read-labels.md): are the two panels presented as the same thing or as different
things? It asks for a fresh model. If you ran the scan yourself, you may still read the labels, but say that you did both.
Then read the legend and methods for an ordinary explanation, such as a shared control or an inset.

## What to tell the user

- Each pair: where the two panels are, their printed labels, how well they match, and any explanation the paper gives.
- That this is a lead, not a conclusion, and that a person must compare the journal's full-size figure by eye.
- That the scan misses repeats, so an empty list does not mean the figures are fine. Name anything listed as not scanned.
- What to do next, in plain steps, when a pair is left for them: follow [docs/NEXT.md](docs/NEXT.md). Do not assume that the
  user has heard of PubPeer or knows how to write to a journal. Say that leaving it is a fair choice too.

## A report the user can pass on

If the user tried the tool because someone asked them to, end with a block they can forward as it is, so that nobody has to
come back with questions. Ask the user the last three lines before you write them; do not answer for them.

```text
Batch: <drawn> drawn, <scanned> scanned, <errors> errors, <papers> left for a person. Seed <seed>.
Set aside: <papers>, for <each ordinary reason and how many>.
Left for a person, for each paper: the DOI; where the two panels are; the printed labels; how well they match;
  what the legend and methods say; where I looked for a correction.
Who did what: <who ran the scan; whether a fresh model read the labels>.
Journal's full-size figure compared by a person: <yes / not yet>.
Raising it: <I will ask myself / I would like you to take it over / I am leaving it / not decided>.
Name to show under Contributors: <a name that I do not use where I comment on papers / none>.
```

This block names a paper, so it goes from the user to that person in private. It does not go in an issue, a pull request or
any public place: there, only the numbers ([OUTCOMES.md](docs/OUTCOMES.md#add-yours)).

## Do not

- Guess at reasons or intent, or say that anyone did something wrong.
- Send or post a comment, report or message about a paper to anyone else, or draft one unasked. If your user asks, and has
  checked the journal's figure themselves, you may write a first draft; they revise it, post it and answer for it
  ([docs/WHY.md](docs/WHY.md#before-you-raise-anything)). Telling your own user what the tool found is fine.
- Name a paper, author or lab in this repository's issues or pull requests.

Changing the code? Read [CONTRIBUTING.md](CONTRIBUTING.md) first.
