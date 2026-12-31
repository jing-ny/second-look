"""Sorting thresholds used by triage.py and tiers.py, in one place. Provisional: set by hand with a handful of known pairs
in view, not validated (see docs/METHOD.md). Change a value here only with numbers that show why."""
# triage.py
FLAT_DARK = 20            # grey levels below this are background, not "flat colour" (black fluorescence background)
FLAT_LEVELS = 3           # how many of the most common grey levels are summed
FLAT_SHARE = 0.35         # flat: those levels cover more than this share of either panel
CH_EMPTY_STD = 4          # a colour channel with spread under this in both panels is empty and skipped
CH_WEAK_RATIO = 0.35      # a channel whose spread in one panel is under this share of the other counts as missing (0.0)
CH_MINOR_RATIO = 1 / 3    # a channel whose spread in both panels is under this share of the strongest channel's is left out of min_channel (#78)
PRINT_WHITE = 200         # a pixel over this in every colour channel is print or blank paper, and is left out of the kept per-channel numbers ...
PRINT_EDGE = 9            # ... with this many pixels around it (soft edges of letters)
MIN_COMPARE_PX = 400      # fewer pixels in the compared region -> nofit
DIFFERENT_ZNCC = 0.8      # different: blurred grey correlation in the matched region under this
AFFINE_MAX_SKEW = 0.1      # x/y refit (issue #24): used only if the two axes stay within ~6 degrees of square ...
AFFINE_MAX_RATIO = 1.5    # ... and x and y stretch differ by less than this factor
AFFINE_MIN_GAIN = 1.2     # ... and it keeps at least this many times the points of the one-scale fit (chosen on 131 papers, #25)
CHANNEL_MIN = 0.6         # channel: weakest colour-channel correlation under this
# tiers.py
LABEL_SHARE = 0.15        # label: matched region under this share of the smaller panel
PARTIAL_ZNCC_WHOLE = 0.8  # partial: grey correlation over the whole overlap under this ...
PARTIAL_INLIERS = 30      # ... and fewer consistent points than this
MOVED_ANGLE = 5           # moved: rotation over this many degrees ...
MOVED_SCALE = (0.9, 1.1)  # ... or scale outside this range, or a mirror
MOVED_INLIERS = 50        # tier1 straight away: moved and at least this many points
SIMILAR_ZNCC = 0.95       # similar: grey correlation under this ...
SIMILAR_CHANNEL = 0.90    # ... or weakest colour channel under this
STRONG_INLIERS = 100      # strong: at least this many consistent points ...
STRONG_SHARE = 0.30       # ... over at least this share of the smaller panel ...
STRONG_ZNCC = 0.90        # ... grey correlation at least this (the example pair had 0.92; why it was not higher is not known) ...
STRONG_CHANNEL_GAP = 0.03 # ... and no colour channel more than this below it (a channel beside its merge is further off)
LAYER_SAME = 0.95         # layer: one colour channel agrees at least this well ...
LAYER_EVEN = 0.7          # ... while another, about as strong in both panels (smaller spread at least this share of the larger) ...
LAYER_OTHER = 0.6         # ... correlates under this: one staining layer the same, another not (#78)
UNDER_PRINT = 0.90        # under print: every colour channel that is not minor agrees at least this well once near-white pixels are left out ...
UNDER_PRINT_SPREAD = 8    # ... and one of them has at least this spread there, so there is a picture under the print to compare (#92)
UNDER_PRINT_SHARE = 0.5   # ... and at least this share of the matched region is left then: on a light ground nearly all of it would go, and with it whatever differs
# graphic / printed-word check on the matched region (#76)
GRAPHIC_SMOOTH = 0.55       # smooth non-dark ground share (outside edges, 3x3 curvature < 1.2)
GRAPHIC_SHARP = 0.25        # share of non-flat pixels (gradient >= 4) with a sharp edge (>= 35)
GRAPHIC_EDGE = 70.0         # 95th-percentile gradient magnitude in the matched region
GRAPHIC_ORTHO = 0.15        # bidirectional orthogonal stroke alignment: 4-fold * (1 - 2-fold), near 0 for 1-way bands/fibers
GRAPHIC_GLYPH = 0.50        # share of interior RGB gradient energy on aligned letter-like strokes (keeps plots, blots and photos)
GRAPHIC_STROKE = 105.0      # crisp strokes on dark or coloured ground (above soft photographic edges) ...
GRAPHIC_STROKE_SHARP = 0.40 # ... making up at least this share of non-flat pixels
GRAPHIC_BOLD = 0.35         # when only two marks stand on a line, neither is thicker than this share of its height
GRAPHIC_DARK = 115          # print on a ground darker than this (median of the strongest channel) is not taken for words when the picture under it is the same in both panels
# plot_match.py (#77)
PLOT_INK = (0.004, 0.7)   # a data area with less or more than this share printed is not compared
PLOT_CELLS = 16           # ... nor one with something printed in fewer of its 256 squares (16 x 16) than this
PLOT_MARKS = 25           # ... nor one with fewer small separate marks than this (bar charts, curves, tables, gels)
PLOT_OUTLINE = 0.4        # blurred outlines must correlate this well in one orientation before the detail is compared
PLOT_TURNED = 0.35        # turned: fine detail agrees at least this well in one orientation other than as printed ...
PLOT_GAP = 0.2            # ... and this much better than in the next best orientation
PLOT_SAME = 0.6           # as printed: fine detail agrees at least this well (counted, not left for a person)
PLOT_NESTED = 0.35        # a box inside another and larger than this share of it is the same plot (outer frame and axes)
PLOT_BLOB_WHITE = 0.3     # density plot: at least this share of the data area is white ground ...
PLOT_BLOB_SIZE = 0.03     # ... the largest coloured piece covers at least this share of it ...
PLOT_BLOB_HUES = 0.05     # ... and holds at least this share of blue or violet and of green to yellow
PLOT_BLOB_TURNED = 0.8    # turned: the colours agree at least this well in one orientation other than as printed (and PLOT_GAP)
