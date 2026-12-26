# How a script can tell that two pictures are the same

In plain words. The exact rules and thresholds are in [METHOD.md](METHOD.md).

## The idea

The scripts do not compare two pictures as wholes. They compare hundreds of small details, and then ask whether those
details are arranged the same way in both pictures.

Think of two photographs of the night sky. Any two photographs share a few stars that look alike. But if the stars of one
can all be moved onto the stars of the other by one turn, one change of size and one shift, the two show the same patch of
sky. That is the test.

## The steps

1. **Cut each figure into panels.** A figure in a paper is many small pictures side by side. The script finds the areas
   that hold a picture (not white, with texture) and cuts apart the ones that touch. Charts and text are mostly white, so
   most of them drop out here.

2. **Mark the landmarks in each panel.** A landmark is a small detail that stands out: the corner of a cell, a speck, a
   kink in a line. A panel usually gives hundreds of them. Each landmark gets a short description of the light and dark
   around it. The description is built so that it stays much the same when the picture is turned, resized or made
   brighter. (The method is called SIFT.)

3. **Pair up landmarks that look alike.** For each landmark in one panel, the script finds the most similar one in the
   other panel. It keeps the pair only when the best candidate is clearly better than the second best, so repeated
   texture does not produce a crowd of doubtful pairs.

4. **Ask whether the pairs agree.** This is the step that matters. Look-alike details turn up by chance in any two
   pictures, but they are scattered at random. If two panels show the same picture, the true pairs all obey the same
   move: one turn, one size, one shift (and perhaps a mirror) carries every landmark onto its partner, to within a pixel
   or two. The script tries many candidate moves and counts the pairs that agree with the best one. That count is the
   "points" figure in the report. (The method is called RANSAC.)

5. **Lay one panel on the other and measure.** With that move, the script places the first panel onto the second and
   measures how alike the shared area is, pixel by pixel, and colour by colour. The comparison pictures in the report
   show exactly this: the first panel laid onto the second, the second, and their difference.

6. **Sort away the ordinary matches.** Most matches are expected: a table, an icon, a scale bar, a single colour channel
   beside the merged picture, the same layout with other data. Rules sort these out, and what is left is the short list.

## Why it finds what the eye misses

People compare pictures by overall impression, and a copy that is turned, enlarged or cut differently no longer gives the
same impression. The landmarks do not care:

- **Turned or mirrored:** the move simply includes a turn or a flip.
- **Shown larger or smaller:** the move includes a change of size, for example twice or half.
- **Only part of the field shared:** the landmarks in the shared part agree, and that is enough.

## Where it is weak

- **Gels and blots.** Bands have little texture, so there are few landmarks. At published resolution the scan could not
  tell bands apart in our tests.
- **Small or blurry panels.** Too few landmarks.
- **Panels that were not cut apart correctly.** Two panels with no gap between them can be taken for one.
- **It measures likeness, nothing else.** It cannot say why two panels are alike, or whether that matters.

So an empty list does not mean the figures are fine, and a pair on the list is a lead, not a finding.

## What the scripts do not do

They say "these two areas show the same picture". Whether that is ordinary (a shared control, an inset, a panel shown
again in the supplement) is not something pixels can tell. That takes the labels printed on the figure, then the legend
and methods, and in the end a person looking at the journal's own full-size figure. See [WORKFLOW.md](WORKFLOW.md).
