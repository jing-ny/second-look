"""Cut a block of touching panels along straight internal borders.

A border is either a thin separator line (1-6 px of near-uniform columns or rows, light or dark,
that differs from the content on both sides) or an abrupt change in content: a step much sharper
than the picture's own gradients beside it, where the columns either side stop being alike, in most
segments along its length. A step that is one consistent light/dark edge (a gel lane, a straight
cell edge) needs a much stronger step and texture on both sides. Every cut runs the full height (or
width) of the block and leaves both sides at least MIN_SIDE px and MIN_FRAC of the block. Cuts are
applied recursively, so grids whose rows are cut differently still come apart. Steps are also looked
for at 1/2 and 1/4 size, for blurred or enlarged pictures. A block with no border is returned whole.

split(gray, box) -> list of (x0, y0, x1, y1) boxes inside box, in image coordinates; the separator
line or the one-pixel seam of a step belongs to neither side.
SECOND_LOOK_SPLIT=0 turns the cutter off (each block stays whole, as before).
Thresholds were set on synthetic grids and single panels only. They are not validated on real figures.
"""
import os
import numpy as np, cv2

ON = os.environ.get("SECOND_LOOK_SPLIT", "1") != "0"
MIN_SIDE, MIN_FRAC = 40, 0.12   # each side of a cut: at least 40 px and 12% of the (sub-)block
LINE_MAX = 6                    # widest separator line, px; a column is "uniform" if 95% of it is within 12 grey levels
LINE_CONTRAST, LINE_SHARE = 20, 0.5   # the line differs by > 20 grey levels from both neighbours in >= 50% of its length
SEG = 8                         # segments along a cut, each >= 24 px
STEP_MED, STEP_SEG = 2.5, 1.5   # r = step across the cut / gradient beside it: median >= 2.5, and >= 1.5 in SHARE of segments
COR_MED, COR_SEG = 0.4, 0.3     # c = drop in column-to-column correlation: median >= 0.4, and >= 0.3 in SHARE of segments
SHARE = 0.6
COH, STEP_COH, SHARE_COH, FLAT = 0.6, 4.0, 0.875, 6.0   # one light/dark edge (coherence > 0.6): median r >= 4, r >= 1.5 in
                                # 7 of 8 segments, and mean gradient >= 6 on both sides (more than plain noise)

def _lines(g):
    """Separator lines between columns of g (H x W). Returns [(a, b)]: columns a..b-1 are the line."""
    H, W = g.shape
    med = np.median(g, 0)
    unif = (np.abs(g - med) < 12).mean(0) > 0.95
    out, x = [], 0
    while x < W:
        if not unif[x]: x += 1; continue
        a = x
        while x < W and unif[x]: x += 1
        if x - a > LINE_MAX or a < 2 or x > W - 2: continue
        v = np.median(g[:, a:x])
        if min((np.abs(g[:, a - 2:a] - v).min(1) > LINE_CONTRAST).mean(),
               (np.abs(g[:, x:x + 2] - v).min(1) > LINE_CONTRAST).mean()) >= LINE_SHARE:
            out.append((a, x))
    return out

def _steps(g):
    """Abrupt full-length steps between columns of g. Returns [(k, k+1)]: column k is dropped.
    Per segment along the cut: r = step across the column / gradient beside it (both directions), and
    c = drop in correlation between the columns either side of it, against the columns beside it."""
    H, W = g.shape
    sg = g[:, 2:] - g[:, :-2]; d = np.abs(sg)                 # index i <-> column i + 1
    dv = np.abs(g[2:, 1:-1] - g[:-2, 1:-1])
    segs = [s for s in np.array_split(np.arange(1, H - 1), min(SEG, max(1, H // 24))) if len(s)]
    e = np.stack([d[s].mean(0) for s in segs])
    iso = (e + np.stack([dv[s - 1].mean(0) for s in segs])) / 2
    cor = []
    for s in segs:
        u = g[s, :-2] - g[s, :-2].mean(0); v = g[s, 2:] - g[s, 2:].mean(0)
        cor.append((u * v).sum(0) / np.sqrt((u * u).sum(0) * (v * v).sum(0) + 25.0 * len(s)))
    cor = np.stack(cor); em = e.mean(0); out = []
    for i in range(1, W - 3):
        nb = np.r_[max(0, i - 10):max(0, i - 2), i + 3:min(W - 2, i + 11)]
        if len(nb) < 6 or em[i] < em[i - 1:i + 2].max(): continue   # local maximum only
        r = e[:, i] / (np.median(iso[:, nb], 1) + 2.0)
        c = np.median(cor[:, nb], 1) - cor[:, i]
        coh = abs(sg[:, i].sum()) / (d[:, i].sum() + 1e-6)    # 1 = one light/dark edge along the whole cut
        if coh > COH:   # consistent edge: needs texture on both sides and a much stronger step
            side = min(np.median(iso[:, nb[nb < i]]), np.median(iso[:, nb[nb > i]])) if (nb < i).any() and (nb > i).any() else 0
            ok = side >= FLAT and np.median(r) >= STEP_COH and (r >= STEP_SEG).mean() >= SHARE_COH
        else:
            ok = (np.median(r) >= STEP_MED and (r >= STEP_SEG).mean() >= SHARE
                  and np.median(c) >= COR_MED and (c >= COR_SEG).mean() >= SHARE)
        if ok: out.append((i + 1, i + 2))
    return out

def _cuts(g):
    """Admissible vertical cuts of g, as [(a, b)] gaps, sorted, each side large enough."""
    W = g.shape[1]; side = max(MIN_SIDE, MIN_FRAC * W)
    L, S = _lines(g), set(_steps(g))
    for f in (2, 4):                # blurred or enlarged blocks: steps at a coarser scale too
        if min(g.shape) >= 2 * MIN_SIDE * f:
            S |= {(a * f, b * f) for a, b in _steps(cv2.resize(g, (g.shape[1] // f, g.shape[0] // f), interpolation=cv2.INTER_AREA))}
    c = sorted(L + [s for s in S if not any(a - 4 <= s[0] and s[1] <= b + 4 for a, b in L)])   # a line wins over its own edges
    keep, last = [], 0
    for a, b in c:
        if a - last >= side and W - b >= side: keep.append((a, b)); last = b
    return keep

def split(g, box, depth=0):
    x0, y0, x1, y1 = box
    if not ON or depth > 6: return [box]
    sub = g[y0:y1, x0:x1].astype(np.float32)
    for axis in (1, 0):
        c = _cuts(sub if axis == 1 else sub.T)
        if not c: continue
        n = x1 - x0 if axis == 1 else y1 - y0
        edges = [0] + [v for a, b in c for v in (a, b)] + [n]
        out = []
        for s, e in zip(edges[::2], edges[1::2]):
            out += split(g, (x0 + s, y0, x0 + e, y1) if axis == 1 else (x0, y0 + s, x1, y0 + e), depth + 1)
        return out
    return [box]
