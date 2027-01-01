# Lessons

Aggregate observations only. No paper names. Add yours by PR or by a "lesson" issue; this file is revised on the first of each month.

## 2026-12
- Raw match counts mean nothing: about 5,300 hits in 29 randomly chosen papers. Type rules removed about 96%.
- "Same picture twice" is normal: 20 of those 29 papers had at least one such pair. The ones looked at were a main-figure panel
  repeated in the supplement, a crop beside its uncropped source, a shaded icon, or one animal shown again larger.
- Scores cannot separate ordinary reuse from reuse under a different label. Reading the labels is a necessary step.
- Pictures extracted from a PDF have no labels on them. A first label-reading test on bare crops returned "cannot tell" for 12 of 23 cards;
  with page-level cards it was 2 of 23.
- Strong matches that are expected: one animal imaged at several time points; embedding plots coloured by different genes;
  imaging stages and holders; flow-plot axes; colocalization-plot axes.
- A larger random run: 1,315 papers drawn, 328 scanned, and 122 of the 328 had at least one tier-1 pair. Article numbers were drawn
  at random, with fixed seeds, from the PMC open-access bucket (2014 to about 2022). Kept: papers with 4 to 45 figure files, a
  text file and a PDF, under 120 MB. Skipped (959): text that mentions imaging or blots fewer than three times, or that begins
  as a correction or retraction notice. Another 28 passed that filter and were not scanned: no figure pictures came out of 20,
  6 had too many pictures, and 2 downloads failed. (These counts were first given as 1,317, 357 and 123: two papers had been
  counted twice, and the 28 had been counted as scanned.) A fresh model read the labels of up to 8 pairs per paper; after that, a reading of
  legends and methods and a second fresh reading, 13 pairs in 10 papers were left for a person. These are counts for imaging
  papers, not for papers in general. `scripts/run_batch.py` draws a batch the same way.
- On 5 pairs with a published answer, the scan plus label reading dismissed none. Five is too few to call a sensitivity.
- Data tables repeat by design far more often than by mistake. In the Source Data of 14 papers, 136 of 172 matching column
  pairs came from one sheet that repeats every figure's own sheet. Grouping pairs by sheet turned that paper's 133 lines into 11.
- Log-transformed numbers look like data but behave like axes: a log10 dose axis has many digits and matches itself at
  other offsets. Leaving out such axes must not also drop p-values or tiny measured values, which look round after 10**x
  or 2**x. A first rule did drop them; the rule now needs at least 3 different round values.
- File size is a poor guide to work: Source Data workbooks of 14 to 114 MB held 12,000 to 100,000 cells (mostly embedded
  pictures), while omics tables of 7 to 19 MB held over a million. The limit now counts cells.
- Matching columns in ordinary papers (E10): 51 random open-access papers that publish the data behind their figures, fixed seeds.
  19 of them had at least one pair of matching columns, 2,711 pairs in all. Two papers held 2,321 of these, so read the papers
  column first. A model read the legends, methods and sheets and gave each pair one kind; no person has checked the sorting.

  | Kind | Papers (of 51) | Column pairs | Without the two largest |
  |---|---|---|---|
  | Same data shown twice (a figure's numbers again in another figure, a combined sheet or an average) | 14 | 900 | 104 |
  | Shared control (the same untreated, wild-type or background readings beside several conditions) | 4 | 671 | 15 |
  | Other: an axis (time, wavelength, voltage, temperature) that the axis rule did not leave out | 7 | 884 | 235 |
  | Other: alike by construction (a filtered copy, a correction of zero, smooth curves rounded alike) | 3 | 7 | 7 |
  | Other: the labels differ, or one trace stands under two numbers, and nothing we read explains it | 7 | 249 | 29 |
  | Any pair | 19 | 2,711 | 390 |

  A paper can be in several rows. The last row says only that the numbers match and that we found no explanation in the paper.
- The axis rule (steps, logs) left out 2,181 columns there, and 884 pairs of axes still came through: times, wavelengths and
  concentrations with uneven or rounded steps. In 731 of the 884 the column's own heading says so ("Time", "Wavelength",
  "Axis"). The script reads that heading as the label and does not use it.
- A first recall pass on notice-named problems (E2) looked humbling at figure level: 8 of 44 named figures had a tier-1
  pair on their page. It read too low, because nobody checked whether the file still showed the repeat.
- Before counting a miss on a corrected paper, look at the file. Of 79 papers whose notice names two panels, the
  open-access bucket already held the corrected figure in 24, and the named figure was not among the scanned pictures in
  12. Only 35 still showed the repeat. A first reading called 27 corrected; a check against the figures in the notices
  found that 3 of them still held the original, with the two named panels not showing as one picture. On the 35 the named pair was on the list for a person in 21: 60%, with a 95%
  interval of 44% to 74%.
- On those 35, half of the misses were lost before any comparison: in seven a named panel was not cut out as a panel of
  its own (three flow plots, two blot strips, a pale tissue picture, a tight grid). Blots were not the largest cause.
- Four of the misses were matched on many points and typed "different" (#92). In three the pictures agree and white
  print made the difference: a scale bar, a time label and arrowheads, the white gaps in a box of stacked pictures.
  Without near-white pixels their grey correlation is 0.95 or more. Letting every well-matched "different" pair through
  is no answer: among the 157 papers scanned for this test (those whose notice names a figure with a word for a repeat)
  167 such pairs have 100 or more points over half of the panel, in 37 papers.
- A narrower rule is in (#92): a "different" pair goes to a person when every colour channel that is not faint agrees at
  0.90 or more with the near-white parts left out. It was found on the same papers, so it proves nothing about recall,
  and the 21 of 35 stands. On those 157 papers it moves 11 of 1786 "different" pairs, in 9 papers: the 3 it was made
  for (4 pairs), 2 pairs of a picture beside a copy with lines drawn on it, 1 enlarged part beside its source, 1
  uncropped blot beside its crop, 1 pair of two different pictures, and 2 in which one field carries two different
  labels or overlaps another, which is what a person should see. With 8 cards a paper that is 5 more cards on 482, and
  one paper gets its first card. One of the three named pairs is in tier 1 now and still gets no card: its paper has
  more than 8 tier-1 pairs and it is not among the first.
  The rule was narrowed twice. Its first form moved 22: 7 were a picture beside its merge with a few cells in a faint
  second colour, so it stops when a channel is there in one panel and all but missing in the other. A second session
  then showed that on a light ground (tissue on white, blots) leaving out near white leaves out the ground, and with it
  whatever only one panel has: made-up pictures with three pieces shared and eight more in each went to tier 1 in 18
  of 300 tries. The rule now needs half of the matched region to be left, which took 4 more of the 22 away, among them
  one pair of overlapping fields on a light ground. On randomly drawn papers it moves 1 of 174 pairs in 24 papers (one
  field under two labels, no new card) and, counted by the second session, 2 of 434 in 54 papers (one field shown
  again with boxes and lines drawn on it, 2 more cards). Each session sorted its own pairs by eye, alone.
  When the printed-words check of #76 went in as well, the pair of two different pictures was set aside again, because what
  matched in it was the print: 10 of the 1786 moved, and the other ten were the same pairs as before. On the 16 papers
  that had moved a pair, triaged again then, every one of 4414 hits was sorted as under #76's rules alone, except where this
  rule fires. Since the later change to #76 for dim pictures (below), that check no longer stops this rule on a dark ground,
  so such a pair on a dark ground can go to a person again. This one was triaged again and stays aside: its ground is light
  (about 150, the limit is 115).
  Not helped: smaller print. With a grey correlation of 0.8 to 0.95 the pair is typed "similar" and this rule is never
  asked. With white print put on 40 real dark panels, that was 12 of the 40 at a correlation around 0.87.
- Two groups of authors, each asked about a pair that these scripts listed, replied that a picture had been used by mistake.
  One wrote that the journal had been asked for a correction, the other that it would be. Neither paper is named here until
  a correction is published, and two replies say nothing about how often a listed pair is a mistake.
- Do not name the two panels of a pair with letters. The report and the cards said A and B, and figures print those letters
  on their own panels: in the site's example "A" was the panel printed B, and two independent reviews of the site (by
  models) both stumbled there. They are now the first and the second panel; the field names (`a`, `b`, `box_a`, `box_b`,
  `label_a`, `label_b`) are unchanged. Cards drawn before the change, among them the 23 scored for E3, carry the old title
  and were read with the old wording of the skill, so score them apart from cards drawn since, or draw them again.
- `skills/read-labels.md` now says that a block headed "page N text" is not a legend (#22). It only concerns cards drawn with
  `--layout page+crop+legend`. Score readings of such cards made before this change apart from later ones.
- Plots turned or mirrored (#77, `scripts/plot_match.py`). The first idea, to correlate the blurred clouds in 8 orientations, finds a
  reflected plot and also finds plots that are not the same: on made-up clouds, two samples of the same populations agreed at 0.94 to
  0.99, as well as a sample with itself. Flow plots of one staining all look like that. The points themselves tell them apart: with
  the outline removed (blur of 1 less blur of 2, at 128 x 128) a sample saved again as a small JPEG agreed with itself at 0.52 or
  more and with another sample at 0.24 at most (24 made-up clouds). A wider second blur let the edge of the cloud back in (0.63).
- Density plots need another comparison (#77). Solid clouds coloured from blue or violet to red have few separate marks, so the rule above
  drops them, and the figure behind the issue is made of them. Their colours are compared instead: the colour levels inside the
  cloud, at a middle scale (blur of 1.5 less blur of 4, at 64 x 64). The blurred colours as they are gave 38 false pairs at 0.8 on
  19,017 pairs of such plots in 73 papers; with the wide blur taken away, 3. This cannot tell two samples with the same populations
  apart, so pairs that agree as printed are not listed from colours, and a plain cloud with one centre can agree with another one.
- Which plots count as density plots (#77). The first rule asked for blue and for green or yellow, 5% of the cloud each. It lost the
  figure behind the issue. Lowering the blue share to 1% let in 98 more plots of 220 papers, mostly bars, curves and clouds in one
  shade of green, and turned pairs by colour went from 6 to 41. Asking for a red core with little blue added no pair, and still lost
  the figure. The shares measured on it (blue 2 to 3%, green to yellow 30%, red about 1%) leave two thirds of the cloud in the one
  band that no rule looked at: violet. So its colours seem to run from violet to yellow, with blue as the step between. The rule now takes
  blue and violet together as the low end. On 257 papers that lets in 52 more plots, none of them a density plot of this kind, and no
  more pairs. So these papers show that the change does little harm, not how often it helps. List all shares, with what is left over,
  before moving a limit.
- What that pass adds on real papers: 11 pairs for a person in 6 of 257 papers. Two of them, in one paper, are real reflections with a
  plain cause: two shares that add up to 100%, drawn in two plots, are each other upside down. The other nine are not repeats.
  An outer frame and the axes inside it now count as one plot.

  | Papers with pictures | Plots with two axes | Pairs compared | Turned: for a person | As printed: counted only |
  |---|---|---|---|---|
  | 22 flow cytometry | 1,200 | 17,726 | 2 | 86 |
  | 69 docking, pathway, specimen | 2,265 | 7,605 | 1 | 12 |
  | 44 random imaging papers | 1,111 | 1,921 | 0 | 5 |
  | 48 more (30 of them flow cytometry) | 3,336 | 34,932 | 1 | 293 |
  | 37 more flow cytometry, not used to set the agreement values | 2,219 | 37,383 | 3 | 190 |
  | 37 more flow cytometry, first looked at after everything but the violet band was set | 2,113 | 21,563 | 4 | 95 |

  Of the nine, seven are density plots with one plain cloud, found by the colours, and one more is two different density plots found
  by the points. The last is two box plots of one style.
  The papers come from Europe PMC searches and one draw from the bucket, with fixed seeds. An earlier version without the limit on
  small marks added 15 pairs on the random papers: 12 of bar charts, 2 of gels, 1 of contour plots, none a repeat.
- What it finds: one plot was drawn from each flow figure that had one, turned or mirrored 4 ways, given new axes and numbers, and
  saved again. Plots with points: 71 from the first set, and 75 from the 48 papers. Density colours, with or without points: 170
  from the flow, pathway and random papers above, 78 from the 37 papers of the fifth row, and 91 from the 37 of the last row.

  | Copy | Points, 71 plots | Points, 75 plots | Colours, 170 plots | Colours, 78 plots | Colours, 91 plots, last row |
  |---|---|---|---|---|---|
  | same size, JPEG quality 95 | 282 of 284 | 283 of 300 | 623 of 680 | 288 of 312 | 331 of 364 |
  | 0.8 of the size, quality 75 | 281 | 273 | 601 | 279 | 317 |
  | 0.7 of the size, quality 40 | 256 | 236 | 552 | 262 | 312 |
  | 0.5 of the size, quality 40 | not tried | not tried | 457 | 238 | 272 |
  | 1.3 times the size, quality 40 | 280 | 286 | not tried | not tried | not tried |

  Of these plots, 47, 15 and 25 had too few separate marks for the first rule and hang on the colours alone. Of their copies,
  143 of 188, 44 of 60 and 77 of 100 were found at the same size, and 114, 39 and 65 at 0.7 and quality 40. Most misses are clouds that
  look much the same in two orientations. All plots drawn had axes that this pass had already found, so this is not a rate for plots
  in general. A photograph turned by 90 degrees and mirrored needs nothing new: the ordinary scan finds it in all 8 orientations on a
  made-up picture.
- Planted copies, a first measure of what the scan finds (#43, `scripts/plant_copies.py`, seed 1). 100 panels drawn from 226
  figure images of 24 papers, each planted 11 ways, one change per scan: 1,100 scans. Found means that the pair reached the
  list left for a person.

  | Change to the copy | Photographs (94) | Wide grey strips (6) | Lost at |
  |---|---|---|---|
  | none | 94 | 6 | |
  | turned 90° | 94 | 6 | |
  | turned 180° | 94 | 6 | |
  | turned 5° | 94 | 5 | no match: 1 strip |
  | mirrored | 94 | 6 | |
  | 0.6 of the size | 94 | 6 | |
  | 1.5 times the size | 94 | 6 | |
  | saved as JPEG, quality 40 | 73 | 6 | "similar": 13; set aside as another colour channel: 8 |
  | the middle 0.7 of each side | 94 | 6 | |
  | gamma 0.7 and contrast 1.2 | 89 | 5 | no match: 5 photographs, 1 strip |
  | turned 5°, 0.7 of the size, JPEG quality 60 | 81 | 5 | another colour channel: 11; no match: 1 and 1 strip; no fit: 1 |

  "Photographs" means every panel that is not a wide grey strip, so some blots, gels and heat maps can be among them (9 of 58 in
  the second draw, below). Geometry alone lost nothing among photographs. Heavy JPEG saving lost 21 of 94, and none of them at
  the matching step: the pair was matched, and the rules after it put it down as merely similar or as two colour channels. That
  is where to look next. Read the numbers with these limits: the papers are ones in which the scan had already listed a pair, not
  a random draw; the copy stands alone on white beside the figure, which is easier than a copy inside another figure; six
  strips are too few to say anything about blots; and one seed was run.
- Planted copies, checked again and extended to partial overlap (#43). Another session ran `scripts/plant_copies.py` with seed 2 on
  60 panels, 58 of them not strips, from 32 papers of a random draw. The shares were close to the ones above: JPEG quality 40
  found 47 of 58, contrast 56, mixed 50. Of the 11 JPEG losses, 10 were matched and then set aside. The 4 put down as "similar" had
  a grey correlation of 0.99 or more; only their weakest colour channel, 0.87 to 0.89, was just under the limit of 0.90.
- Partial overlap is a different case from "the middle 0.7", which lies wholly inside the source. Two windows of one panel were
  planted that each show something the other does not. The script for this is not in the repository. Every panel stood free on
  white and had no match in the untouched paper. A model sorted them by eye into photographs and
  blots, and left out heat maps and drawings. Found:

  | Share of each window that both show | Photographs (177, from 47 papers) | Blots and gels (36, from 15 papers) |
  |---|---|---|
  | 75% | 175 | 31 |
  | 50% | 174 | 25 |
  | 25% | 164 | 14 |

  An unchanged copy of the same 36 blots was found 35 times, so the loss comes with the partial windows, which are also smaller
  than the panel (57 to 80% of its long side). Most lost blots had no match at all. Of the 13 photographs lost at 25%, 8 were
  matched but sorted "label", because the matched region is under 15% of the panel. 36 blots are few: 14 of 36 is anywhere from
  25 to 55%. Not measured: panels under 120 px on the short side, panels that touch a neighbour, and overlap together with
  turning, resizing or JPEG.

  The photograph column holds for panels chosen as described, and is not a general rate. A second session, with other panels and
  its own script, found 22, 19 and 17 of 24 at 75, 50 and 25%, with most losses set aside as "flat". One cause lies in how the
  copies are planted: both scripts whiten the part of the source that is not to be shown. Where a panel touches a neighbour, this
  leaves a white hole in the block, the cutter takes hole and window as one panel, and the white makes it "flat". In a first run
  here that explained 14 of 15 such losses, which is why only free-standing panels are counted above. Whether it explains the
  losses of the second session was not checked.
- A strong match is no longer set aside as "similar" only because its correlation is a little under the limit (#75). A figure posted
  in public as an exercise, with its answer, held two panels that share half their field: 603 matched points, no turn, overlap
  0.53, correlation 0.92 in grey and in the weakest channel. The rules put it down as "similar" and the report listed nothing.
  The exception in `scripts/tiers.py` now leaves such a pair for a person. On the 23 papers at hand that had triage files (papers in
  which the scan had listed a pair, not a random draw), tier 1 went from 117 to 119 pairs and "similar" from 46 to 44. Of 12
  "similar" pairs with many points that were looked at, 7 were one colour channel beside its merge; the channel condition keeps
  those set aside. What the other 5 were was not written down, and only the author of the change looked at the 2 added pairs.
  Why the example's correlation is 0.92 and not higher is not known. JPEG saving alone does not explain it: a second session
  saved 91 photograph-like panels twice as JPEG, and none fell under 0.95 in grey at quality 40, 25 or 15 (6 did at quality
  10 and 27 at quality 5); uneven brightness in one panel of a made-up figure did lower it to 0.92 to 0.94. The channel
  condition cannot act on pictures printed in grey, where all channels are equal: in that session's random draw (61 papers
  scanned, tier 1 from 349 to 350 pairs) the one added pair was two stains of one tissue section, each printed in grey, an
  ordinary pair. The planted-copy rerun for this change ran partly on another branch; the 13 cases lost as "similar", the
  only ones the rule can move, were run again on this one.
- That exception does not help the planted JPEG copies, and was not expected to. `scripts/plant_copies.py`, seed 1, 100 panels, gave
  the same counts with it as without: JPEG quality 40 found 73 of 94 photographs, 13 lost as "similar" and 8 as "channel". All 13
  were run again alone: grey correlation 0.985 to 0.999 and 143 to 1,649 points, with the weakest colour channel at 0.62 to
  0.89. So heavy JPEG saving loses these copies through one colour channel, not through the grey picture. A channel beside its
  merge gives the same numbers, so the two cannot be told apart by them; comparing the channels one by one is #78.
- Supplementary image files were downloaded and never compared (#79). The bucket folder of a paper holds three kinds of
  picture: the PDF, small copies of each figure, and whatever image files the authors gave as supplementary material. Only the
  PDFs were read. On 24 papers of one author (not a random draw), 13 had such files, 31 pictures in all after small ones and
  repeats were dropped. Scanning them added 30 pairs to the 37 that a person already had to read in those 13 papers. 27 of the
  30 were one supplementary figure of plots that share a layout and differ in colouring, which is #76 and #77 again. Of the
  other three, two had an ordinary reading (a full blot beside its cropped band; a gating example shown again in the main
  figure) and one was left for a person: the same culture dish in two supplementary figures under different labels. One
  reader looked at these, the same one who wrote the change. The idea that the small figure copies would be the better
  picture was wrong, and measuring first showed it: see "Which pictures are scanned" in METHOD.md.
  A later look at 404 papers drawn at random found such files in 22 of them, and in 15 of the 75 that mention imaging or blots
  three times or more. Of the 69 files opened, none was 16-bit or float, which the first version turned white or black, but
  3 had a see-through background: 2 of those came out mostly black, one with its axes and text gone. They are now laid on white.
- Looking at the colour channels one by one found most of the planted JPEG copies that were lost (#78). The 13 copies lost as
  "similar" all had one channel with little in it, in both panels: its spread was under a third of the strongest channel's.
  JPEG saving scrambles such a channel, and the weakest-channel measure then read 0.62 to 0.89 for a picture whose grey
  version agreed at 0.99. That channel is now left out. `scripts/plant_copies.py`, seed 1, the same 100 panels: JPEG
  quality 40 went from 73 to 91 of 94 photographs, and turned, resized and saved as JPEG from 81 to 92 of 94. The cost on 12
  real papers of one author (not a random draw): 68 pairs for a person became 70, and the two added ones were ordinary (one
  field with and without a faint third stain; a full blot beside a strip cut from it). One reader looked at them, the same
  one who wrote the change. That was one seed, with panels from papers in which the scan had already listed a pair.
  A second seed, on which the value one third was not chosen, gave the same picture (seed 2, 100 other panels, the code before
  and after the change run side by side): JPEG quality 40 went from 79 to 90 of 93 photographs, and turned, resized and saved
  as JPEG from 83 to 90 of 93. What is still lost there: 2 as "similar" and 4 with no match.
  Those 100 panels come from the same papers as the first seed's, papers in which the scan had already listed a pair. A
  second session ran seed 2 on 100 panels from 24 randomly drawn papers: JPEG quality 40 from 82 to 88 of 96, and turned,
  resized and saved as JPEG from 85 to 88 of 96. The same direction, with a smaller gain.
- A second rule from #78 has no real example yet: a pair in which one colour channel agrees and another, about as strong in
  both panels, does not, is left for a person. It is meant for a composite in which one staining layer is repeated under other
  nuclei. On made-up pictures it holds, and a picture beside its merge stays set aside, because there the added channel is much
  stronger on one side. On the 12 papers it fired once, on a few cells of a heat map, and now needs 30 points.
  A second session then ran both rules on 54 papers from a random draw: tier 1 went from 281 to 286 pairs, in the same 25
  papers. The faint-channel rule added 2 of the 5: one ordinary, and one that was left for a person, which the weakest
  channel had hidden before. The layer rule added 3, all ordinary and all for one reason: white labels, arrows and scale
  bars are in every channel, so a channel with nothing else in it agreed. One of the three was a channel beside its merge.
  The rule now looks at each channel without the near-white parts, and none of the 3 is left. It also reads pairs typed
  "different": blue weighs little in the grey picture, but another green or red layer pulled the grey correlation under 0.8
  and the rule was never asked. That added no pair in the 54 papers. Back to the first 12: five pairs sorted
  "similar" in those papers were all a nuclear stain beside its merge, which is why the rule asks for equal strength.
- The figure label and caption can be had from files that are already downloaded (#79, second part). The pictures scanned
  come out of the PDF and carry no figure number; the bucket's small figure files do, through the XML. Matching the two as
  thumbnails named 150 of the 161 pictures from the article PDFs of 25 papers of one author, one of which gave no picture (not a random draw), and no two
  pictures took the same figure file. The 11 without a name were figures that the PDF holds in pieces, and a logo or two;
  supplementary pictures have no figure file to match. Of 70 pairs for a person in those papers, both pictures had a label
  in 25, one in 8 and neither in 37, nearly all of the last being supplementary pages. One card was looked at, and its two
  labels were right. A second session ran it on a random draw: 192 of 297 pictures named in 43 papers, none wrong, and one
  case where a figure file is also the unlabelled graphical abstract, which gave "Figure 10 or " with nothing after it: an unlabelled copy now gives way to the labelled one. Two labelled figure files that are the same picture get both labels ("Figure 3 or Figure 8"); that case is made up for the test and was not seen in the draw. A first version read `<fig-count>` as the start of a figure
  and took a table's label for it: the test now holds that case. The idea is from `fetchpdf` (MIT) by The Metascience
  Observatory.
- Many pictures had no figure label because the PDF does not hold the figure as one picture (#91): it is cut in rows or
  panels, the letters and axes are drawn over it as text, or the margins differ. Such a picture is now looked for inside
  each figure file. On 57 randomly drawn papers 298 of the 369 article pictures have a label, before 263, and 11 of the
  86 supplementary pages and files, before none (they were pages that show an article figure). The limits were chosen on
  those papers. On 22 further papers, drawn afterwards and not used to choose anything, it is 92 of 105, before 72. All
  labels given before are the same. One session looked at the new labels: in the 57 papers 33 of the 35 on article
  pictures have that figure's caption on the same PDF page, and the other two and the 11 pages were compared with the
  figure file by eye; so were all 20 in the 22 papers. None was wrong. Two checks for wrong labels: the 263 pictures
  that the thumbnail had named, searched for as if it had not, got the same figure in 262 cases and no figure in one;
  and 455 pictures searched for in the figure files of another paper got no label. A second session, which did not write
  it, ran it on 173 other open-access papers, many with plots that look alike: 1,126 of 1,356 article pictures have a
  label, before 951, and none of the 180 new labels (5 of them on supplementary pages) was wrong. It also searched for
  each labelled picture in the other figure files of its paper only: 8 of 15,471 tries found a place, all in papers with
  plots of one design, and none became a label because the true figure fits better. So a wrong label is possible only
  where the file of the true figure is missing. Still without a label: pieces whose printed parts are missing in the PDF
  picture (blots, bar charts, traces), sparse plots with little to match, pictures on a black ground, and pictures that
  are in no figure file. It adds about 7 seconds a paper.
- Printed words in shaded pathway boxes, docking residue labels and numeric heat-map tables slipped past `flatness()` because
  gradients, multi-colour cells, JPEG ringing or dark backgrounds spread the grey histogram beyond three exact levels (#76).
  A first version checked only smoothness, sharpness, gradient magnitude and bidirectional orthogonal alignment (`r4 * (1 - r2)`)
  on the second panel; on 118 open-access papers that cut pairs for a person from 882 to 656, but a panel frame, white gaps
  between blot rows, a scale bar or a printed name laid over a picture (especially blue DAPI hidden by greyscale luminance)
  also passed, catching about 30 of 3,200 picture panels (21 self-paired as `label`) plus 3 repeated plots (1 flow plot, 2 box
  plots) and 1 bar chart in a 45-paper set, and swapping panel order changed 7 of the 30. Requiring ≥ 2 aligned letter-like
  strokes to account for ≥ 50% of interior max-channel RGB gradient energy (`glyph`), measuring both panels on their native
  pixels (`graphic_a`, `graphic_b`) and setting a pair aside only when both agree fixes those cases while keeping repeated bar
  charts, box plots, violin plots, flow plots, blots with white gaps and named fluorescence pictures in tier 1. On 14 open-access papers
  spanning docking/pathway drawings, western blots, fluorescence micrographs and statistical plots (1,279 non-flat panels, seed
  86), self-panel flags fell from 98 (first version, including 16 blots, 1 named fluorescence micrograph, 4 bar charts and 3
  line plots) to 26 (25 printed word boxes, residue labels or numeric tables and 1 dense dendrogram strip; 0 photographs,
  blots, fluorescence micrographs or charts), and within-paper tier-1 pairs (1,856 hits: 52 base, 50 first version, 52 after)
  recovered a real blue/red DAPI micrograph with a `100µm` scale bar that the first version had dropped. Checked on two further
  unseen open-access draws across docking/pathway, western-blot/DAPI and flow/box/violin/bar papers: (a) 18 papers (2024, seed
  2026, 1,469 non-flat panels) flagged 22 panels (all 22 printed gene nodes or workflow boxes, 0 photographs/blots/charts) and
  cut within-paper tier-1 pairs from 93 to 88 (all 5 removed were short shared gene-name pairs; 0 of 15 high-glyph pairs
  flipped on panel swap), which prompted lowering the minimum aligned glyph count from 3 to 2 and setting the wide-core check
  to `cw >= 22`; (b) a second unseen draw run after that change (12 papers, 2023, seed 2023, 1,315 non-flat panels) flagged 9
  panels (6 self-paired as `label`: 3 printed labels, 1 dendrogram strip, 2 heat-map barcode strips; 0 photographs, blots,
  micrographs or charts) and cut within-paper tier-1 pairs from 37 to 35 (both removed were printed-label matches: a `DAPI`/`DA`
  pair and two distinct micrographs matched only on their overlaid text legend; 0 of 6 high-glyph pairs flipped on swap).
  Known limits: rotated non-axis-aligned words (e.g. 45°), round-only glyphs with low orthogonal alignment and narrow-column
  barcode heat maps remain edge cases. One reader checked the flagged panels and removed pairs by eye, the same one who wrote
  the change.
- The printed-words rule of #76 set aside exact repeats of dim fluorescence pictures with names printed on them, because nearly all
  the contrast of such a picture is in the print. With white names put on 80 real dark panels at three sizes, 14 of 240 repeats were
  set aside; on 367 other dark panels, with other words, sizes and colours, 59 of 1101. A pair on a dark ground is now kept when what is
  left without the print is the same picture: 3 of 240 and 14 of 1101. What stays lost is mostly panels that are nearly black apart
  from the print (nothing is left to compare), then panels on a lighter ground. Two different dim pictures under the same
  print are still set aside: on 347 pairs of dark panels from one paper, each under one print at two sizes, 76 of 694 reach tier 1,
  before the change 75. A first version asked only for something under the print, not for the same thing, and sent such pairs to tier 1.
  A second session put two printed words, white and green, on 241 dark panels of 39 other papers: repeats set aside fall from
  97 to 14 of 1446. Two different panels under the same green print reach tier 1 a little more often, 138 of 717 against 126,
  because only near-white print is left out; under white print nothing changes (144 of 717). On 125 papers it adds 2 pairs for a person.
  Small box plots with touching data points looked like words too: points that touch form knots, and two knots stand on a line
  by chance. Two marks alone must now be thin. One of three such real plots is still taken for words. On the 118 papers of the
  first check, pairs for a person go from 766 to 769; the 3 are two pairs of numbered table cells and one drawing of a tube with a name on it.
  Not helped: words printed in colour alone on black now go to a person (55 of 60 made-up ones, before 4), since only near-white
  print is left out; no pair of the 118 papers was like that. White words on an even dark ground stay set aside as before (176 of 180).
