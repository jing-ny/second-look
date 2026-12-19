# Pairs for the "check a pair" form

Each pair has two pictures. `img/Pxx.jpg`, the one the form asks about, shows the left and right panels only.
`img/Pxx_fit.jpg` adds the left one fitted onto the right with the same kind of fit the scripts use, showing the difference
where they overlap; it gives the answer away, so only `answers.json` links it, for looking at after answering. `pairs.json` lists every pair the form may ask about; the
form's Pair dropdown must list exactly those ids (`tests/test_pairs.py` checks this).

Only two kinds of pair may be added:
- `synthetic`: drawn by `make_pairs.py` from computer-generated pictures. Their answers and fitted pictures are in `answers.json`; `pairs.json` carries nothing that gives an answer away.
- `public-notice`: a pair from a paper whose own published correction or retraction notice names the repeat. The entry
  needs `notice_doi`, and the paper's licence must allow the picture to be shown here.

No other pair, from any paper, goes in this folder. To redraw the synthetic pairs: `python site/pairs/make_pairs.py`.
