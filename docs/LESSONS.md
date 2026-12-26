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
- On 5 pairs with a published answer, the scan plus label reading dismissed none. Five is too few to call a sensitivity.
- Data tables repeat by design far more often than by mistake. In the Source Data of 14 papers, 136 of 172 matching column
  pairs came from one sheet that repeats every figure's own sheet. Grouping pairs by sheet turned that paper's 133 lines into 11.
- Log-transformed numbers look like data but behave like axes: a log10 dose axis has many digits and matches itself at
  other offsets. Leaving out such axes must not also drop p-values or tiny measured values, which look round after 10**x
  or 2**x. A first rule did drop them; the rule now needs at least 3 different round values.
- File size is a poor guide to work: Source Data workbooks of 14 to 114 MB held 12,000 to 100,000 cells (mostly embedded
  pictures), while omics tables of 7 to 19 MB held over a million. The limit now counts cells.
- A first recall pass on notice-named problems (E2) is humbling at figure level: 8 of 44 named figures had a tier-1 pair on
  their page. Many notices concern figures whose files are no longer in the open-access bucket.
- Two groups of authors, each asked about a pair that these scripts listed, replied that a picture had been used by mistake.
  One wrote that the journal had been asked for a correction, the other that it would be. Neither paper is named here until
  a correction is published, and two replies say nothing about how often a listed pair is a mistake.
- Do not name the two panels of a pair with letters. The report and the cards said A and B, and figures print those letters
  on their own panels: in the site's example "A" was the panel printed B, and two independent reviews of the site (by
  models) both stumbled there. They are now the first and the second panel; the field names (`a`, `b`, `box_a`, `box_b`,
  `label_a`, `label_b`) are unchanged. Cards drawn before the change, among them the 23 scored for E3, carry the old title
  and were read with the old wording of the skill, so score them apart from cards drawn since, or draw them again.
