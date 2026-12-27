"""Find pairs that exist only because a whole figure appears in two PDFs of one paper.

A supplement often holds the main text again, or a second copy of a figure. Every panel of that figure is then paired with
itself, at the same place in the figure and usually at another size, and these pairs fill the short list. Each one is the
same figure shown twice, so run_batch.py ranks them after all other pairs. Nothing is dropped.

A pair counts as such a repeat when all of this holds:
  - its two pictures come from different PDFs of the paper (the number after p or S in the file name);
  - it is not turned or mirrored;
  - at least MIN_PANELS panels of the one picture sit in the other at the same place, under one shared size and shift of the
    whole picture, and this pair is one of them. All matches count here, also those sorted flat or label.
A pair between two different places of the repeated figure does not fit the shared shift, so it keeps its rank."""
import re
MIN_PANELS = 3        # panels at the same place before two pictures count as one figure shown twice
MAX_ANGLE = 1.0       # degrees
SCALE_TOL = 0.03      # a pair's scale may differ from the shared one by this share
PLACE_TOL = 0.01      # a panel's centre may be off by this share of the picture's spread, at least 10 px

def pdf_of(name):
    m = re.match(r'[pS](\d+)-', name); return m.group(1) if m else None

def centre(b): return (b[0] + b[2]) / 2, (b[1] + b[3]) / 2

def key(h): return h['a'], tuple(h['box_a']), h['b'], tuple(h['box_b']), bool(h.get('flip'))

def repeats(hits):
    """The keys of the hits (triage.json) that only repeat a whole figure in another PDF of the same paper."""
    by, out = {}, set()
    for h in hits:
        ka, kb = pdf_of(h['a']), pdf_of(h['b'])
        if ka is None or kb is None or ka == kb or h.get('flip') or abs(h['angle']) > MAX_ANGLE: continue
        by.setdefault((h['a'], h['b']), []).append(h)
    for hs in by.values():
        tol = max(10, PLACE_TOL * max(max(h['box_b'][2:]) for h in hs)); best = []
        for g in sorted(hs, key=lambda h: -h['inliers'])[:10]:        # the shared size and shift, taken from a strong pair
            s = g['scale']; (ax, ay), (bx, by_) = centre(g['box_a']), centre(g['box_b']); dx, dy = bx - s * ax, by_ - s * ay
            fits = []
            for h in hs:
                (px, py), (qx, qy) = centre(h['box_a']), centre(h['box_b'])
                if abs(h['scale'] / s - 1) <= SCALE_TOL and abs(s * px + dx - qx) <= tol and abs(s * py + dy - qy) <= tol: fits.append(h)
            if len(fits) > len(best): best = fits
        if len({tuple(h['box_a']) for h in best}) >= MIN_PANELS and len({tuple(h['box_b']) for h in best}) >= MIN_PANELS: out |= {key(h) for h in best}
    return out
