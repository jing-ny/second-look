"""Compare the data areas of plots in all eight orientations: 4 turns, each with and without a mirror (issue #77).

usage: plot_match.py <dir with png> <outdir>

The panel scan matches small details, and in a flow plot or a scatter plot those are the axis numbers and printed words.
When one plot shows the points of another reflected over the diagonal, the words no longer agree and no pair is proposed.
This is a second, separate pass for such plots:

  1. Find plots: a dark upright line and a dark level line that meet at the lower left, each at least MIN_AXIS px long.
  2. Take the area inside. Leave out long straight lines (frames, gates, quadrants), keep where anything else is printed,
     and bring it to N x N. Axis numbers and axis titles are outside and drop out. Areas without at least PLOT_MARKS small
     separate marks are left out: bar charts of one style, curves and gels agree in many orientations and hold no points.
  3. Compare the fine detail (the scattered points, not the outline of the cloud) of every two plots of one folder in the
     eight orientations, allowing a shift of a few percent. The outline alone does not work: two samples with the same
     populations agree in it as well as one sample with itself (docs/LESSONS.md).
     Density plots (solid clouds coloured from blue to red) have few separate marks. Their colours are compared instead, at
     BLOB_N x BLOB_N and at a middle scale: the colour levels draw the inside of the cloud, not only its outline.
  4. "turned": one orientation other than as printed agrees (PLOT_TURNED) and stands far above the next best (PLOT_GAP).
     Colours must agree better (PLOT_BLOB_TURNED).
     These are left for a person. "as_printed": the two agree as they stand (PLOT_SAME). These are counted and kept in the
     file and get no card: one embedding coloured by several genes is the usual case, and the panel scan sees many of them. Colours alone never put a
     pair in that list: two samples stained and gated alike agree in them as they stand.

Writes <outdir>/plots.json (both lists, with boxes in the pictures' own pixels) and turned_NNN.jpg, one card per turned pair:
the first plot, the first plot's data area turned to fit the second, and the second plot. A pair is a lead for a person.
Limits: both plots must have two drawn axes over the same range of values. Plots without axis lines, with a grey or white
frame, or with an axis under MIN_AXIS px are not found. Contour plots and density plots in one colour or in other colours are
not compared. A density plot with one plain round cloud can agree with another such plot. The values are provisional (thresholds.py)."""
import os, sys, json, glob
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I does not add the script's folder
from thresholds import *
MIN_AXIS, N, SHIFT = 60, 128, 6          # px in the picture; side of the compared square; largest shift in it (about 5%)
BLOB_N, BLOB_SHIFT = 64, 3                # the same two for the colours of a density plot
UPRIGHT = (0, False)

def lines(dark, level):
    """[(across0, across1, along0, along1)] for dark lines of at least MIN_AXIS px and at most 8 px thick."""
    bridge, length = ((1, 3), (1, MIN_AXIS)) if level else ((3, 1), (MIN_AXIS, 1))
    m = cv2.morphologyEx(cv2.morphologyEx(dark, cv2.MORPH_CLOSE, np.ones(bridge, np.uint8)), cv2.MORPH_OPEN, np.ones(length, np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    out = [tuple(int(v) for v in st[i][:4]) for i in range(1, n)]
    return [(y, y + h, x, x + w) for x, y, w, h in out if h <= 8] if level else [(x, x + w, y, y + h) for x, y, w, h in out if w <= 8]

def plots(im):
    """Boxes (x0, y0, x1, y1) inside two axes that meet at the lower left, the largest first."""
    dark = (im.min(2) < 150).astype(np.uint8); out = []
    up = lines(dark, False)
    for y0, y1, x0, x1 in lines(dark, True):
        for u0, u1, top, foot in up:
            if abs(u0 - x0) > 8 or abs(foot - y1) > 8: continue
            w, h = x1 - u1, y0 - top
            if min(w, h) >= MIN_AXIS and 0.4 < w / h < 2.5: out.append((u1, top, x1, y0))
    keep = []
    for b in sorted(set(out), key=lambda b: (-(b[2] - b[0]) * (b[3] - b[1]), b)):
        if not any(max(abs(p - q) for p, q in zip(b, c)) < 8 for c in keep): keep.append(b)
    return keep

def area(im, b):
    """N x N map of where something is printed in the data area, 0 to 1, without long straight lines. None when it holds no
    scattered points, or is nearly empty or full."""
    c = im[b[1] + 3:b[3] - 3, b[0] + 3:b[2] - 3]; h, w = c.shape[:2]
    m = (c.min(2) < 195).astype(np.uint8); dark = (c.max(2) < 120).astype(np.uint8)
    ruled = cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((1, max(20, w // 6)), np.uint8)) | cv2.morphologyEx(dark, cv2.MORPH_OPEN, np.ones((max(20, h // 6), 1), np.uint8))
    m[cv2.dilate(ruled, np.ones((7, 7), np.uint8)) > 0] = 0                # and their soft edges, or two gates of one shape agree
    if not PLOT_INK[0] < m.mean() < PLOT_INK[1]: return None
    marks = cv2.connectedComponentsWithStats(m)[2][1:, 4]
    if (marks <= max(12, h * w / 1000)).sum() < PLOT_MARKS: return None       # bars, curves, tables, gels: no scattered points to compare
    a = cv2.resize(m.astype(np.float32), (N, N), interpolation=cv2.INTER_AREA)
    if (a.reshape(16, N // 16, 16, N // 16).max((1, 3)) > 0).sum() < PLOT_CELLS: return None      # a few marks in one corner agree with anything
    return a

def blob(im, b):
    """BLOB_N x BLOB_N x 3 map of the coloured ink of a density plot, 0 to 1. None for anything else: the ground must be white and
    the largest coloured piece must run from blue to green or yellow. Where blue is only a thin rim, it must have a red core too, or
    plots in one shade of green would pass. Black words, gates and numbers are left out."""
    c = im[b[1] + 3:b[3] - 3, b[0] + 3:b[2] - 3]
    if (c.min(2) > 225).mean() < PLOT_BLOB_WHITE: return None
    m = (c.max(2).astype(np.int16) - c.min(2) > 40).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8)))
    if n < 2: return None
    i = 1 + int(st[1:, 4].argmax())
    if st[i, 4] < PLOT_BLOB_SIZE * m.size: return None
    hue = cv2.cvtColor(c, cv2.COLOR_BGR2HSV)[..., 0][lab == i]             # OpenCV's scale: red 0 and 180, green 60, blue 120
    blue, middle, red = ((hue >= 98) & (hue <= 135)).mean(), ((hue >= 20) & (hue < 98)).mean(), ((hue < 20) | (hue >= 160)).mean()
    if middle < PLOT_BLOB_HUES or blue < (PLOT_BLOB_RIM if red >= PLOT_BLOB_CORE else PLOT_BLOB_HUES): return None
    return cv2.resize((255 - c).astype(np.float32) * m[..., None], (BLOB_N, BLOB_N), interpolation=cv2.INTER_AREA) / 255

def orientations(a):
    """((turn in degrees, counter-clockwise; mirrored left to right first), the picture so turned), as printed first."""
    for mirror in (False, True):
        for k in range(4): yield (90 * k, mirror), np.ascontiguousarray(np.rot90(a[:, ::-1] if mirror else a, k))

def detail(a):
    """The points themselves. A wider second blur would let the edge of a dense cloud in, which other samples share."""
    return cv2.GaussianBlur(a, (0, 0), 1.0) - cv2.GaussianBlur(a, (0, 0), 2.0)
def outline(a):
    v = cv2.resize(cv2.GaussianBlur(a, (0, 0), 3.0), (16, 16), interpolation=cv2.INTER_AREA).ravel(); v = v - v.mean(); return v / (np.linalg.norm(v) + 1e-9)

def compare(a, b):
    """[(agreement in fine detail, orientation)] of a against b, best first. a and b are maps from area()."""
    t = detail(b)[SHIFT:-SHIFT, SHIFT:-SHIFT]
    return sorted(((round(float(cv2.matchTemplate(detail(x), t, cv2.TM_CCOEFF_NORMED).max()), 3), o) for o, x in orientations(a)), key=lambda r: -r[0])

def levels(a): return cv2.GaussianBlur(a, (0, 0), 1.5) - cv2.GaussianBlur(a, (0, 0), 4.0)
def compare_blobs(L, t):
    """The same for two density plots. L: levels() of the first in every orientation; t: levels() of the second."""
    t = t[BLOB_SHIFT:-BLOB_SHIFT, BLOB_SHIFT:-BLOB_SHIFT]
    return sorted(((round(float(cv2.matchTemplate(x, t, cv2.TM_CCOEFF_NORMED).max()), 3), o) for o, x in L), key=lambda r: -r[0])

def inside(b, c): return b[0] >= c[0] - 8 and b[1] >= c[1] - 8 and b[2] <= c[2] + 8 and b[3] <= c[3] + 8
def overlap(b, c): return min(b[2], c[2]) > max(b[0], c[0]) and min(b[3], c[3]) > max(b[1], c[1])

def same_plot(B):
    """For each box of one picture, the number of the plot it belongs to. Boxes come largest first. An outer frame and the axes
    drawn inside it are one plot; a gate, much smaller than the plot it is in, is counted by itself."""
    size = lambda b: (b[2] - b[0]) * (b[3] - b[1]); of = []
    for i, b in enumerate(B): of.append(next((of[k] for k in range(i) if inside(b, B[k]) and size(b) > PLOT_NESTED * size(B[k])), i))
    return of

def frame(b, B, of):
    """Is b an outer frame, with the axes of the same plot inside it and room for their numbers at the left and below? Its area
    would bring the numbers and titles in, so only the axes are compared."""
    k = of[B.index(b)]
    return any(c != b and of[i] == k and inside(c, b) and c[0] - b[0] >= 12 and b[3] - c[3] >= 12 and c[0] - b[0] + b[3] - c[3] > b[2] - c[2] + c[1] - b[1] for i, c in enumerate(B))

def scan(P):
    """P: [dict(fig, box, plot, map, blob)]; map or blob may be None. Returns (turned, as_printed, pairs of plots compared); a gate
    inside a listed plot is not listed again."""
    V = [None if p['map'] is None else np.stack([outline(x) for _, x in orientations(p['map'])]) for p in P]; T, S, n = [], [], set()
    B = [None if p['blob'] is None else [(o, levels(x)) for o, x in orientations(p['blob'])] for p in P]
    for j in range(len(P)):
        for i in range(j):
            if P[i]['fig'] == P[j]['fig'] and overlap(P[i]['box'], P[j]['box']): continue
            points = V[i] is not None and V[j] is not None; colours = B[i] is not None and B[j] is not None
            if points or colours: n.add((P[i]['plot'], P[j]['plot']))
            def keep(L, r, by): (best, o), second = r[0], r[1][0]; L.append(dict(a=P[i]['fig'], box_a=list(P[i]['box']), b=P[j]['fig'], box_b=list(P[j]['box']), agreement=best, next_best=second, turn=o[0], mirrored=o[1], by=by))
            if points and (V[i] @ V[j][0]).max() >= PLOT_OUTLINE:          # else the clouds do not even have a like outline in any orientation
                r = compare(P[i]['map'], P[j]['map']); up = r[0][1] == UPRIGHT
                if r[0][0] >= (PLOT_SAME if up else PLOT_TURNED) and r[0][0] - r[1][0] >= PLOT_GAP: keep(S if up else T, r, 'points'); continue
            if colours:
                r = compare_blobs(B[i], B[j][0][1])
                if r[0][1] != UPRIGHT and r[0][0] >= PLOT_BLOB_TURNED and r[0][0] - r[1][0] >= PLOT_GAP: keep(T, r, 'colours')
    def once(L):
        size = lambda q: sum((b[2] - b[0]) * (b[3] - b[1]) for b in (q['box_a'], q['box_b'])); keep = []
        for q in sorted(L, key=lambda q: -size(q)):
            if not any(q['a'] == k['a'] and q['b'] == k['b'] and inside(q['box_a'], k['box_a']) and inside(q['box_b'], k['box_b']) for k in keep): keep.append(q)
        return sorted(keep, key=lambda q: -q['agreement'])
    return once(T), once(S), len(n)

def card(src, q):
    """The first plot, its data area turned to fit the second, the second plot."""
    def cut(name, b, m):
        im = cv2.imread(os.path.join(src, name)); return im[max(0, b[1] - m):b[3] + m, max(0, b[0] - m):b[2] + m]
    a, b = cut(q['a'], q['box_a'], 50), cut(q['b'], q['box_b'], 50); t = cut(q['a'], q['box_a'], 0)
    t = np.ascontiguousarray(np.rot90(t[:, ::-1] if q['mirrored'] else t, q['turn'] // 90)); row = []
    for c in (a, t, b):
        s = min(400 / c.shape[1], 400 / c.shape[0]); c = cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
        f = np.full((440, 420, 3), 255, np.uint8); f[30:30 + c.shape[0], 10:10 + c.shape[1]] = c; row.append(f)
    for f, w in zip(row, ('first plot', f"first plot, {'mirrored, ' if q['mirrored'] else ''}turned {q['turn']}", f"second plot   agreement {q['agreement']:.2f}, next {q['next_best']:.2f}")):
        cv2.putText(f, w, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 160), 1)
    return np.hstack(row)

def main():
    if len(sys.argv) != 3: sys.exit(__doc__.split('\n\n')[1])
    src, out = sys.argv[1:3]; files = sorted(glob.glob(os.path.join(glob.escape(src), '*.png')))
    if not files: sys.exit(f'no png files in {src}')
    os.makedirs(out, exist_ok=True); P = []; found = 0
    for f in files:
        im = cv2.imread(f)
        if im is None: print('could not be read:', os.path.basename(f), file=sys.stderr); continue
        boxes = plots(im); of = same_plot(boxes); found += len(set(of))
        for b, k in zip(boxes, of):
            if frame(b, boxes, of): continue
            m, c = area(im, b), blob(im, b)
            if m is not None or c is not None: P.append(dict(fig=os.path.basename(f), box=b, plot=(f, k), map=m, blob=c))
    T, S, n = scan(P)
    for k, q in enumerate(T): q['card'] = f'turned_{k:03d}.jpg'; cv2.imwrite(os.path.join(out, q['card']), card(src, q))
    json.dump(dict(images=len(files), plots=found, compared_plots=len({p['plot'] for p in P}), pairs_compared=n, turned=T, as_printed=S), open(os.path.join(out, 'plots.json'), 'w'), indent=1)
    print(f"{len(files)} images, {found} plots with two axes, {len({p['plot'] for p in P})} with points or density colours, {n} pairs compared")
    print(f'{len(T)} pair(s) that agree after a turn or a mirror, for a person to look at; {len(S)} that agree as printed (in plots.json, no card)')

if __name__ == '__main__': main()
