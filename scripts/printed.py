"""Is a matched region printed matter: a word, a number or a short label on an even ground? (issue #76)

Two pathway drawings hold the same word, and two docking plots drawn by one program hold the same residue label. The pixels
match and no image is repeated. triage.py asks this of the matched region in both panels; tiers.py sorts the pair "print"
when both answer yes, and a person does not have to read it.

printed(crop, mask) looks at the region at a size where its short side is SIDE px. Strokes are what a morphological closing
fills in (dark on light) or an opening takes away (light on dark), at two stroke widths. The region is printed when all of this
holds for one of them:
  - the strokes stand out, their edges are sharp in the picture as it is, and they have one level of grey;
  - what is left without them is smooth, about even, and not black (a fluorescence picture has a black ground);
  - at least half of the stroke area is glyphs that stand on a line: thin for their height, not solid blocks, and with at
    least one neighbour of about the same height at the same level. Blot bands also stand on a line; they are thick or solid.
The values are in thresholds.py. They are provisional: see docs/LESSONS.md for what they were set on and what they missed.
It is meant to miss a word rather than to call a photograph printed."""
import os, sys
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I does not add the script's folder
from thresholds import *
SIDE, WIDTHS = 64, (17, 33)        # px: the short side of the region when it is looked at, and the two widths of closing

def glyphs(ink):
    """(area of the glyphs that stand on a line with another glyph) / (area of all strokes)"""
    n, lab, st, _ = cv2.connectedComponentsWithStats(ink.astype(np.uint8))
    deep = cv2.distanceTransform(cv2.copyMakeBorder(ink.astype(np.uint8), 1, 1, 1, 1, cv2.BORDER_CONSTANT), cv2.DIST_L2, 5)[1:-1, 1:-1]
    G = []
    for i in range(1, n):
        x, y, w, h, area = (int(v) for v in st[i])
        if area < 12 or h < 9 or w > (1.8 if area >= 0.55 * w * h else 4) * h: continue     # a speck, or wider than a letter; a few letters may touch
        solid = area >= 0.72 * w * h
        if solid and w >= 0.5 * h: continue                                     # a solid block; an upright bar can be an I or a 1
        if 2 * deep[y:y + h, x:x + w][lab[y:y + h, x:x + w] == i].max() > 0.5 * h: continue      # thick for its height
        G.append((y, h, area, solid))
    on_line = bars = 0
    for i, (y, h, area, solid) in enumerate(G):
        t = max(2, 0.18 * h)
        if any(j != i and abs(v - y) <= t and abs(v + k - y - h) <= t for j, (v, k, _, _) in enumerate(G)): on_line += area; bars += area * solid
    if bars > 0.75 * on_line: return 0.0                                        # upright bars only: a bar chart, or the gaps between pictures
    return on_line / max(1, int(ink.sum()))

def printed(crop, mask=None):
    """crop: a panel (BGR). mask: the matched region in it (default: all of it). True when the region is printed matter."""
    if mask is None: mask = np.ones(crop.shape[:2], bool)
    ys, xs = np.where(mask)
    if len(ys) < 100: return False
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    m0 = mask[y0:y1, x0:x1]; g0 = cv2.cvtColor(crop[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY); H, W = g0.shape
    s = min(SIDE / min(H, W), 2.0); size = (max(1, round(W * s)), max(1, round(H * s)))
    g = cv2.resize(g0, size, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    m = cv2.resize(m0.astype(np.uint8), size, interpolation=cv2.INTER_NEAREST) > 0
    v = g0.astype(np.int32); step = np.zeros((H, W), np.float32)                # the largest step to the next pixel, in the picture as it is
    step[:, 1:] = np.abs(v[:, 1:] - v[:, :-1]); step[1:] = np.maximum(step[1:], np.abs(v[1:] - v[:-1]))
    step = cv2.dilate(step, np.ones((3, 3), np.uint8)); near = np.ones((3, 3), np.uint8)
    for dark in (True, False):
        G = g if dark else 255 - g; F = G.astype(np.float32); low = cv2.GaussianBlur(F, (0, 0), 3); fine = np.abs(F - low)
        for K in WIDTHS:
            if K >= min(g.shape): continue
            r = K // 2 + 1; k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (K, K))
            up = cv2.morphologyEx(cv2.copyMakeBorder(G, r, r, r, r, cv2.BORDER_REPLICATE), cv2.MORPH_CLOSE, k)[r:-r, r:-r].astype(np.int32) - G
            top = float(np.percentile(up[m], 97))                               # how far the strokes stand out
            if top < WORD_CONTRAST: continue
            ink = (up > 0.5 * top) & m
            rest = ~(cv2.dilate((up > 0.25 * top).astype(np.uint8), near) > 0) & m
            if ink.sum() < 30 or rest.sum() < max(50, WORD_GROUND * m.sum()): continue
            if np.median(g[rest]) < WORD_LEVEL or fine[rest].mean() > WORD_ROUGH * top or low[rest].std() > WORD_UNEVEN * top: continue
            core = cv2.erode(ink.astype(np.uint8), near) > 0; core = core if core.sum() > 20 else ink
            if G[core].std() > WORD_INK * top: continue
            if ((up > 0.2 * top) & (up < 0.6 * top) & m).sum() > WORD_HALF * ink.sum(): continue
            big = cv2.resize(ink.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST); edge = (cv2.dilate(big, near) > cv2.erode(big, near)) & m0
            if not edge.any() or np.median(step[edge]) < WORD_STEP * top: continue
            if glyphs(ink) >= WORD_GLYPHS: return True
    return False
