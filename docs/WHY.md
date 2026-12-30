# Why this project exists

## The problem

Figures are evidence. When the same picture appears twice in a paper under different labels, readers can no longer tell
which experiment it belongs to. This is a known, documented problem in the published literature, not a hypothetical one:
a visual screen of 20,621 papers from 40 journals (1995–2014) found figures with problematic duplications in 3.8% of them
(Bik, Casadevall and Fang, mBio 2016, doi:10.1128/mBio.00809-16). Journals issue corrections for such figures every week.

Most repeated pictures have an ordinary explanation (a shared control, a zoomed inset, a panel shown again in the supplement),
and many of the rest are honest errors in assembling a figure. Either way, the scientific record is better when they are noticed
and fixed. For years this checking has been done by a small number of volunteers looking at figures by eye. Automatic matching
alone does not replace them: in our first run on ordinary papers, about 96% of raw matches were tables, icons, scale bars and the like.

This project does the slow, mechanical part in the open, so that people spend their attention on the few pairs that need a human.


## Human accountability

The tools here produce leads, never conclusions. A match says two regions look alike; it says nothing about why.

- A named person looks at the journal's own full-size figure before believing any match.
- That person, not the software and not a model, decides what it means and is answerable for anything they say or do about it.
- Models in this workflow read printed labels and measure pixels. They do not judge people, and they do not write or send anything to anyone.
- If the legend or Methods gives an ordinary explanation, the pair is dropped and the reason written down.


## Before you raise anything

The step-by-step version of this section, for someone who has never done it, is [NEXT.md](NEXT.md).

If, after checking the journal's own full-size figure, you still think a pair needs an explanation:

- **There are three ways to ask, and a fourth choice.** Write to the corresponding author; write to the journal's editorial
  office; or comment in public on PubPeer, a website where readers comment on published papers. The first two are private.
  Or leave it: nobody owes a comment, and a lead that is not followed up still counts when you
  [tell us the numbers](OUTCOMES.md#add-yours).
- **This project does not ask for you.** It sends nothing, it does not take the names of papers, and nobody here will raise
  a pair that you found.

- **Raise it yourself, under your own name or your own PubPeer account.** Nobody posts for you, and the scan writes no post. The site's [Found something?](https://jing-ny.github.io/second-look/found.html) page puts one neutral question together from blanks you fill in, in your browser, once you have compared the journal's figure. An assistant may write a first draft if you ask for one after checking the figure yourself; you revise it and post it. You read the figure, you decide, you answer for it.
- **Describe, do not accuse.** Say which panels look alike, where, and what you checked (legend, Methods, supplement, existing corrections). Leave out guesses about why it happened. Read [PubPeer's FAQ and commenting rules](https://pubpeer.com/static/faq) before you post.
- **Box a matching region in one colour.** Use the same colour in both panels, and a new colour for each further pair (`overlay.py` takes the colour as its last argument). On PubPeer, write "no. 1" rather than "#1", which turns into a link to comment 1.
- **Know the usual routes.** Journals and institutions handle concerns under [COPE](https://publicationethics.org/) guidance. COPE's [flowchart for image concerns about a published article](https://publicationethics.org/resources/flowcharts/image-manipulation-published-article) shows the steps an editor is expected to take when a reader raises one. Writing to the journal or the authors is often the better first step.
- **Correct yourself in public.** If an author, a journal or another reader shows that a pair has an ordinary explanation, say so under your own post, as visibly as the original, unless their answer already stands there.
- **Tell us about our mistakes.** False positives and misses help most when reported here, as numbers and kinds, without naming papers.


## What it does not do

- It does not decide what a match means. A match is a prompt to look, nothing more.
- It does not send comments, reports or messages to anyone, and the scan does not write them. One page of the site lays out a single neutral question from what a person types, for that person to revise and send. The human checks the journal's original figure and owns whatever they do next.
- It holds no list of papers, authors or results. Share methods and aggregate numbers here, not names.
- It does not get around paywalls, logins or bot checks.


## Success looks like

- Few pairs per paper reach the human, and we can say how few (measured on random papers).
- Pairs that journals have already corrected are recovered when scanned blind, and we can say how often.
- Anyone can rerun a check and get the same numbers.
- People who try it report what was noise and what was missed, and the defaults improve.


## Related tools

ImageTwin, Proofig and FigCheck are established services in this area. We have not evaluated them and make no comparison.
This project is for people who want an open, inspectable workflow they can run and change.

