# You have a lead. What now?

The scan, or an assistant that ran it for you, has left one or more pairs of panels "for a person". This page says what to do
with one, step by step. It assumes you have never done this before.

The same steps as a web page, for a pair found in any way, with blanks to fill in for one message:
[Found something?](https://jing-ny.github.io/second-look/found.html)

A lead is a place to look. Most leads have an ordinary explanation, and looking is the whole of your duty: nobody has to raise
anything.

## 1. Look at the journal's own figure

The pictures in the report come from the PDF and are small. Decide nothing from them.

1. Open the paper on the journal's website. The DOI link (`https://doi.org/...`) takes you there.
2. Open each of the two figures at full size. Most journals have "View full size", "Download figure" or "Open in new tab"
   under the figure.
3. Put the two panels side by side and zoom both to the same place. Pick three or four small things in the first panel: a
   speck, the outline of one cell, a scratch, the shape of an edge. Find each of them in the second panel.
4. If the report says the panel is turned, mirrored or shown at another size, allow for that. If it says the two overlap
   only in part, the matching things are in the shared part.

If you cannot find them, stop here. The scan was wrong about this pair, and that is worth telling us (step 6).

## 2. Look for an ordinary explanation

Read these before you think about writing to anyone:

| Where | What to look for |
|---|---|
| The labels printed on both panels | The same sample and condition under the same name: a control shown again, a crop beside its source, an inset |
| The legends of both figures | "The same control as in Fig. X", "representative image", one animal or one dish over time, one field in several colour channels |
| Methods and supplement | Experiments run together that share a control group |
| The journal's page for the article | A correction, an editor's note or a retraction. It is usually a banner or a link near the title |
| [PubPeer](https://pubpeer.com), searched by the DOI | Somebody may have asked already, and the authors may have answered |

If one of these explains the pair, it is an ordinary repeat. Set it aside.

## 3. Decide

| What you found | What to do |
|---|---|
| The panels are not the same picture | Nothing. Tell us the scan was wrong (step 6) |
| The same picture, and the paper explains it | Nothing. Count it as an ordinary explanation |
| You are not sure they are the same | Ask one other person only this: "Are these the same picture?" |
| The same picture under the same label in both places, and no number or statement in the paper disagrees | Nothing. A control or a treated group shown again is usually an ordinary repeat, even when no legend says so |
| The same picture, the labels say it should differ, and nothing in the paper explains it | It may be worth a question. Go to step 4, or stop here if you prefer |

**Same label, same picture is not enough.** We raised one such pair on PubPeer: the same two groups, under the same labels, shown
in two figures. A moderator refused the comment, asking whether the conditions differed in any way that
mattered. Before you ask about panels that carry the same label, find something in the paper that the shared picture contradicts,
such as different numbers for the same group, and say that in your question.

Stopping is a fair choice. You do not owe anyone a comment, and a lead that nobody follows up harms no one.

## 4. Three ways to ask

All three ask the same question: "these two panels look like the same picture; can you say why?" Pick any. You write it, you
send it under your own name or account, and you answer for it. This project does not send anything for you and does not take
the names of papers. The three stand side by side: none is the first step, and the table is not a ranking.

| Way | What it is | Good when | To know |
|---|---|---|---|
| **Write to the authors** | An email to the corresponding author. The address is on the article's first page | You would like to ask them directly | Private, so other readers see neither the question nor the answer. They may not answer |
| **Write to the journal** | An email to the editorial office, from the journal's "Contact" page. Many publishers also have a research-integrity address | You would like the editors to look at it. Only the journal can publish a correction | Private. Editors follow [COPE](https://publicationethics.org/)'s steps for image concerns, and that can take months |
| **Comment on PubPeer** | [PubPeer](https://pubpeer.com) is a public website where anyone can comment on a published paper. You make a free account, find the paper by its DOI, and write there. Your comment appears on PubPeer's own page for that paper, not on the journal's website | You would like other readers of the paper to find the question and any answer | Public and lasting. A moderator may read a comment before it appears. Read [its FAQ and rules](https://pubpeer.com/static/faq) first: comments must stick to what can be checked in the paper. Authors can reply under your comment |

You can use more than one. Whichever you pick, steps 1 to 3 come before it: most of the work is making sure that the pair is real
and that nothing in the paper explains it.

## 5. What to write

First, explain it in your own words, without an assistant:

1. What is the paper about?
2. What is this figure meant to show?
3. Does the repeat matter for the paper's main point?

If you cannot do the first two, read more or ask someone who knows the field before you write: whoever raises a question should be
able to explain it. If you cannot tell the third, say so in your message.

Describe, do not accuse. A short message is enough:

```text
In Figure 2B, the panel labelled "control, 24 h" and, in Figure 5A, the panel labelled "treated, 48 h" appear to show the
same field, the second turned by about 90 degrees. I compared the full-size figures on the journal's website (picture
attached, the matching area boxed in the same colour in both). I could not find a note in the legends or the Methods that
the two panels share an image.

Could the authors say whether these two panels come from the same sample?
```

- **Say:** which two panels, what is printed on each, how they match (turned, resized, overlapping), and what you checked.
- **Attach three pictures, in this order,** and number them in the text in the order you upload them: (1) the whole first
  figure with its printed labels, the panel boxed; (2) the whole second figure, the same way; (3) the two panels side by
  side at the same size. A reader, or a moderator, must be able to see the labels without opening the paper: a PubPeer
  moderator sent a comment of ours back because it showed only the cropped panels. `report.html` holds such pictures, and
  `scripts/overlay.py` draws the third. PubPeer takes pictures up to about 3 MB each.
- **Give each figure one or two sentences of context,** taken from its legend: what the figure shows, and what the rows
  and columns stand for. Then say which panel the box marks.
- **Check the numbering before you send:** every "image no." in the text has a picture, and no picture is left over.
- **Leave out:** why it might have happened, anything about the people, and anything you did not check yourself.
- On PubPeer write "no. 1", not "#1", which turns into a link to comment 1.
- An assistant may write a first draft **if you ask it to and have compared the journal's figure yourself**. You revise it and
  send it.

Do not start with social media, the authors' employer or their funders. Those are not places to ask a question.

## 6. Afterwards

- **If someone explains it elsewhere** (in an email, or in a correction), say so under your question, as visibly as the
  question. An ordinary explanation is a good outcome.
- **If the authors answer in full where you asked,** leave it there. A thank-you in public costs a moderator's time.
- **Tell us how it ended,** as numbers only: see [Add yours in OUTCOMES.md](OUTCOMES.md#add-yours). How many papers you
  scanned, and how many ended as: scan was wrong, ordinary explanation, not followed up, raised with no reply yet, comment
  refused by a moderator, mistake confirmed. Do not name the paper, the authors or the journal, here or in an issue.

More on why the project works this way: [Before you raise anything](WHY.md#before-you-raise-anything).
