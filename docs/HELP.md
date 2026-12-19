# Helping without writing code: check a pair

The scripts find pairs of panels that look alike. Whether two panels really show the same picture is still a person's call,
and we want to know how often people agree with each other and with the scripts. You can help by looking at pairs and
saying what you see. It takes a minute a pair and needs only a GitHub account.

## What you look at

Every pair is in [`site/pairs/`](../site/pairs/). The picture for a pair (`img/P01.jpg` and so on) shows the left panel and
the right panel, nothing else: decide from the panels themselves.

After you have answered, each pair has a second picture (`img/P01_fit.jpg`, linked from `answers.json`) with the left panel
fitted onto the right (turned, mirrored or resized if that is what fits best) and the difference where they overlap: white
means the same grey level, dark means different, grey means outside the overlap. "No fit found" means the scripts found no way
to lay one onto the other. Please look at it only after answering, because it gives the answer away.

There are only two kinds of pair, and no others will be added:
- **Practice pairs**, drawn by a script from computer-made pictures. Some are one picture reused (shifted, cropped, mirrored,
  enlarged, made lighter or blurred) and some are two different pictures made to look alike. Their answers, and the
  fitted pictures, are in `site/pairs/answers.json`; please answer before you look there.
- **Pairs from published notices**, from papers whose own correction or retraction notice says that a picture was repeated.
  Each such entry gives the notice's DOI.

## How to answer

1. Open [a new "Check a pair" issue](https://github.com/jing-ny/second-look/issues/new?template=check-a-pair.yml).
2. Pick the pair's id, then **same**, **different** or **can't tell**. "Same" means the two panels show the same picture, in
   whole or in part, after any turning, mirroring or resizing.
3. Write one line about what you looked at, such as "the same three dark spots at the top left, mirrored".
   "Can't tell" with a reason is as useful as a firm answer.

One answer per pair per person is counted: if you send two, the later one counts. `scripts/tally_pairs.py` does the counting.

## What this form is not

It is not a place to raise concerns about papers. The form only accepts pairs from the list, and issues that name or link a
paper, author or lab are closed and their text removed. If, after checking the journal's own full-size figure, you have a
concern about a published paper, [`WHY.md`](WHY.md) says what to check first and where such concerns go. Whatever you decide there is yours to
do under your own name; this project does not post or report on anyone's behalf.

## What the answers are for

They feed experiments E2 and E3 in [`EXPERIMENTS.md`](../EXPERIMENTS.md): how well people agree on a pair, and whether the
pairs the scripts rank highest are the ones people call the same. Summary numbers are posted in the issues; individual
answers stay in their own issues.
