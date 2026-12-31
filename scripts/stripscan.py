"""Strip-level pass for western blots and gels: find band rows ("strips") and compare every pair.

Panel-level SIFT finds few keypoints on smooth bands and misses a strip that was reused at a slightly
different size. This pass compares whole band rows by template matching over a range of scales, both
orders and mirrored, and reports two scores:
  raw  ZNCC of the grey values
  hp   ZNCC after removing a Gaussian blur (sigma 2.5): band shape and background speckle, not intensity
A pair is flagged ("stands_out") when hp >= hp_min and it is clearly above the pairs that share neither of
its strips (hp - 95th percentile of those >= gap). Smooth bands of similar shape score 0.7-0.85 on hp
without being copies, so the absolute value alone is not enough. Thresholds are provisional: on one
ORI-named case the copied pair scored hp 0.95 while unflagged papers peaked at 0.80-0.87.
Blobs with a sharp edge (rendered glyphs, lane bars, rules) are not bands and are dropped. A pair that is
pixel-identical at scale 1.00 (raw >= 0.999) is typed "identical_render" and never stands out: on rendered
supplementary pages that is the same vector text drawn twice. A real band row reused unchanged inside one embedded
image would also land there, so look at that type too, but separately.

usage: stripscan.py <dir with png> <out.json> [hp_min=0.90] [gap=0.05]
"""
import sys, os, json, glob, itertools
import numpy as np, cv2

SCALES = np.linspace(0.82, 1.22, 21)
PAD = 14
HALO_MIN = 1.0                       # bands fade out over several px; rendered text and lines stop within ~1 px
RENDER_RAW = 0.999                   # pixel-identical at scale 1.00: the same vector text or line rendered twice

def _halo(g, m):
    """Grey pixels (< 220) in a 4 px ring around a blob, per pixel of its 1 px ring. Photographed bands fade out
    (about 2-4 on blots we looked at); rendered text, lane bars and rules stop sharply (below about 0.6)."""
    d = lambda r: cv2.dilate(m.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2*r+1, 2*r+1))) > 0
    r1, r4 = d(1) & ~m, d(4) & ~m
    return (g[r4] < 220).sum() / max(1, r1.sum())

def strips(g):
    """Band rows in a grey image: dark, wider-than-tall blobs merged along the row.
    A strip needs >= 2 blobs >= 18 px wide and must be >= 80 px wide, which drops most text labels."""
    dark = (g < 140).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(dark, 8)
    keep = np.zeros_like(dark)
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if w < 18 or h < 6 or h > 60 or w > 400: continue
        if a / (w * h) < 0.45 or w / h < 1.3: continue
        if _halo(g, lab == i) < HALO_MIN: continue   # sharp edge: rendered glyph, lane bar or rule, not a band
        keep[lab == i] = 1
    blobs = cv2.connectedComponents(keep, connectivity=8)[1]
    rows = cv2.morphologyEx(keep, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (45, 3)))
    n, lab, st, _ = cv2.connectedComponentsWithStats(rows, 8)
    out = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if w < 80 or h < 6: continue
        if len(np.unique(blobs[y:y+h, x:x+w])) - 1 < 2: continue
        pad = max(6, h // 2)
        x0, y0, x1, y1 = max(0, x - 10), max(0, y - pad), min(g.shape[1], x + w + 10), min(g.shape[0], y + h + pad)
        if (g[y0:y1, x0:x1] < 140).mean() < 0.08: continue
        out.append((int(x0), int(y0), int(x1), int(y1)))
    return out

def _hp(x):
    x = x.astype(np.float32); return x - cv2.GaussianBlur(x, (0, 0), 2.5)

def _zncc(a, b):
    a = a.ravel() - a.mean(); b = b.ravel() - b.mean()
    return float((a * b).sum() / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-6))

def compare(a, b):
    """Best match of the narrower strip inside the wider one over SCALES. Returns raw, scale, hp."""
    a = a.astype(np.float32); b = b.astype(np.float32)
    if a.shape[1] > b.shape[1]: a, b = b, a
    B = cv2.copyMakeBorder(b, PAD, PAD, PAD, PAD, cv2.BORDER_REPLICATE)
    best = None
    for s in SCALES:
        t = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
        if t.shape[0] < 8 or t.shape[1] < 30 or t.shape[0] > B.shape[0] or t.shape[1] > B.shape[1]: continue
        _, m, _, loc = cv2.minMaxLoc(cv2.matchTemplate(B, t, cv2.TM_CCOEFF_NORMED))
        if best is None or m > best[0]: best = (m, s, loc, t)
    if best is None: return None
    m, s, (x, y), t = best
    w = B[y:y + t.shape[0], x:x + t.shape[1]]
    return float(m), float(s), _zncc(_hp(t), _hp(w))

def scan(src):
    items = []
    for f in sorted(glob.glob(os.path.join(src, '*.png'))):
        g = cv2.imread(f, 0)
        for i, (x0, y0, x1, y1) in enumerate(strips(g)):
            items.append(dict(img=os.path.basename(f), idx=i, box=[x0, y0, x1, y1], pix=g[y0:y1, x0:x1]))
    pairs = []
    for A, B in itertools.combinations(items, 2):
        r = A['pix'].shape[1] / B['pix'].shape[1]
        if not 0.6 <= r <= 1.67: continue
        for flip in (False, True):
            o = compare(A['pix'], cv2.flip(B['pix'], 1) if flip else B['pix'])
            if o: pairs.append(dict(a=A['img'], box_a=A['box'], b=B['img'], box_b=B['box'], flip=flip,
                                    raw=round(o[0], 3), scale=round(o[1], 3), hp=round(o[2], 3)))
    return items, pairs

def _key(img, box): return (img, tuple(box))

def flag(pairs, hp_min=0.90, gap=0.05):
    """Keep the better orientation per strip pair, then compare each pair with the pairs that share
    neither of its strips."""
    best = {}
    for p in pairs:
        k = frozenset([_key(p['a'], p['box_a']), _key(p['b'], p['box_b'])])
        if k not in best or p['hp'] > best[k]['hp']: best[k] = p
    pairs = list(best.values())
    for p in pairs:
        ka, kb = _key(p['a'], p['box_a']), _key(p['b'], p['box_b'])
        others = [q['hp'] for q in pairs if not {ka, kb} & {_key(q['a'], q['box_a']), _key(q['b'], q['box_b'])}]
        base = float(np.percentile(others, 95)) if others else 0.0
        p['baseline'] = round(base, 3)
        p['type'] = 'identical_render' if p['raw'] >= RENDER_RAW and abs(p['scale'] - 1) < 0.01 else 'strip'
        p['stands_out'] = bool(p['type'] == 'strip' and p['hp'] >= hp_min and p['hp'] - base >= gap)
    return sorted(pairs, key=lambda p: -p['hp'])

if __name__ == '__main__':
    src, out = sys.argv[1], sys.argv[2]
    hp_min = float(sys.argv[3]) if len(sys.argv) > 3 else 0.90
    gap = float(sys.argv[4]) if len(sys.argv) > 4 else 0.05
    items, pairs = scan(src)
    pairs = flag(pairs, hp_min, gap)
    json.dump(dict(params=dict(scales=[float(SCALES[0]), float(SCALES[-1])], hp_min=hp_min, gap=gap),
                   strips=[dict(img=i['img'], idx=i['idx'], box=i['box']) for i in items], pairs=pairs),
              open(out, 'w'), indent=1)
    print(f"{len(items)} strips, {len(pairs)} pairs, {sum(p['stands_out'] for p in pairs)} stand out")
    for p in pairs[:10]: print(p)
