# Status

**Early, usable, not validated.** Every part below runs and has tests that need no network. None of the thresholds is
validated, and recall on real published problems is measured once, on 35 papers. Treat every output as a lead for a person to check.

Updated 2026-12-30. Numbers behind this: [LESSONS.md](LESSONS.md). Open questions: [../EXPERIMENTS.md](../EXPERIMENTS.md).

## Parts

| Part | Script | State | Tested on |
|---|---|---|---|
| Fetch an open-access paper | `fetch_pmc_oa.sh`, `run_paper.sh` | works; a failed download is reported as such | 138 real packages, one rerun of 26 |
| Check files on your own computer | `run_local.sh`, `prep_local.py`, `local_report.py` | works offline; not compared with `run_paper.sh` on a sample | made-up figures and one real paper |
| Panel scan and sorting | `panelscan.py`, `triage.py`, `tiers.py` | works; thresholds provisional | about 5,300 raw matches in 29 random papers, 96% sorted away by type |
| Plots turned or mirrored | `plot_match.py` | works by itself; not yet run by the other scripts | made-up plots, planted copies of real ones, 257 real papers (11 pairs in 6 papers; 2 are real reflections with a plain cause, none a repeat) |
| Context cards with the legend | `context_card.py`, `pdf_legend.py` | works; reads the next page when a figure fills its page | 302 real cards; layouts compared in E4 (open) |
| Label reading | `skills/read-labels.md` | works with any chat model that reads images | 23 cards scored; E3 (open) |
| Data tables | `datarepeats.py` | works; one line per pair of sheets | Source Data of 14 papers: all finished, slowest 125 s. Of 51 more (E10), one was stopped unfinished after about 6 minutes: long columns of slowly changing values |
| Correction notices | `find_corrections.py` | works | used to build the E2 set |
| Sample for E1 only | `pick_sample.py` | works; fixed seed, resumes after an interruption. Two fields, and every paper must mention western blots: it was built for E1, not for finding new pairs. Needs the Europe PMC search | the 60-paper E1 sample |
| Random batch, any field | `run_batch.py` | works on one draw; draws from the PMC bucket by number and keeps papers whose text mentions imaging or blots. Not yet run end to end by anyone but its author | one draw of 1315 papers |
| Run record | `manifest.py` | written by every `run_paper.sh` run | tests only |
| Blot strips | `stripscan.py` (PR #5) | **experimental, not merged** | 3 ordinary papers; recall not measured |
| Public site (no code) | `site/` | five static pages; not published yet | `tests/test_site.py`; looked at from 320 to 1920 pixels wide, light and dark, in one browser (Chromium) |

## What is measured and what is not

- **False flags on ordinary papers (E1):** 60 random open-access papers picked with `pick_sample.py`; the table of tier-1
  pairs per paper is not written yet.
- **Recall on published problems (E2):** one pass at panel level, on correction notices from 2026 that name two panels
  of one paper as showing the same picture. One pair is counted per paper: one that the notice names, the first in all but 2 papers. Of 86 such
  papers, 79 were scanned without the notice (6 had too many pictures for the scan and 1 had no PDF in the bucket).
  Models then opened the pictures of each paper, first to say whether the repeat is still in the file, then whether the
  scan had listed it. In 35 the repeat was still in the file; in 24 the bucket already held the corrected figure; in 3 it still held the original, but the two named panels do not
  show as one picture there; in 12
  the named figure was not among the scanned pictures; 5 could not be judged. **Of the 35, the named pair was on the
  list for a person in 21, was found but set aside in 7, and was never compared in 7.** That is 60% (95% interval 44% to
  74%), on 35 papers. A second model checked 24 of the 35 against the notices,
  all 14 misses among them, and agreed. A second model checked the 24 and the 3 by file date, and about half
  of them also against the figures in the notices. The 12 and the 5 have not been checked a second time. If those 3 were counted as misses, it
  would be 21 of 38 (55%, 95% interval 40% to 70%). In one of the 2 papers where the counted pair is not the first that
  the notice names, the scan has no hit for the first; counted strictly by the first, it would be 20 of 35.
  The misses, by the step that lost them. Seven were never compared, because a named panel was not cut out as a panel of
  its own: three flow plots (#77), two blot strips (#2), one pale tissue picture, and one tight grid. Four were typed
  "different" (#92). In three of those the pictures agree, and white print (a scale bar, a label, arrows, the gaps
  between pictures) made the difference; a rule for those three is in, found on these same papers, so the number
  above stands. The fourth has another colour overlay. Three were set aside by a limit: a
  shared region under 15% of the panel, too few matched points, and one colour channel that differs.
  An earlier figure-level pass (8 of 44 named figures) did not check whether the file still held the repeat, so it read
  too low.
- **Label reading (E3):** too few cards to give an agreement rate. The 23 scored cards were drawn before the two panels of
  a pair were renamed from A and B to first and second, on the cards and in the skill.
- **Data tables (E10):** hits on 14 papers sorted by hand (see METHOD.md); a random sample of 30 is still open.
