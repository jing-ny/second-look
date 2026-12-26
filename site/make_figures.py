"""Draw the pictures of the public site. Everything is computer-made: no real cells, no real paper.

usage: python site/make_figures.py          (needs numpy, opencv and Pillow; uses no network)

Writes into site/img/:
  hero-a.webp ... hero-f.webp   six panels that look like fluorescence micrographs of a cell layer (actin in grey,
                                nuclei in blue). Panels B and F are cut from ONE exposure of ONE field, so that 45% of
                                each shows the same cells; the other four are separate fields.
  example-figure.jpg            the same six panels assembled as a labelled figure, to try the tool on.
Then it runs scripts/run_local.sh on example-figure.jpg and writes
  site/example-report.html      the report the tool gives for that figure, with a box added at its top: links back to
                                the site and its two guides, what A and B stand for, and that the box was added
  img/report-card.jpg, img/report-compare.jpg   the two pictures inside that report (the first cut to its top half)
  img/example.json              the numbers the pages quote (tests/test_site.py compares them with the pages)
"""
import json, os, shutil, subprocess, sys, tempfile, time
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); IMG = os.path.join(HERE, 'img')
PW, PH, SHARE = 420, 336, 0.45                      # panel size in pixels; share of a panel that B and F have in common
COLS, ROWS = ('Vehicle', '10 nM', '100 nM'), ('Day 1', 'Day 3')
PAIR = ('B', 'F')
# The report is shown as the tool wrote it. This box goes on top: the way back to the site and to the two guides, and
# what A and B stand for, because the figure's own panels are lettered too.
_LINK = 'display:inline-flex;align-items:center;min-height:44px;color:var(--a);font-weight:600'
BACK = ('<div style="margin:0 0 1.6rem;padding-bottom:.9rem;border-bottom:1px solid var(--l)">'
        '<p style="display:flex;flex-wrap:wrap;gap:0 1.5rem;margin:0;max-width:none">'
        f'<a href="index.html" style="{_LINK}">&larr; second-look</a>'
        f'<a href="authors.html" style="{_LINK}">Guide for authors</a>'
        f'<a href="readers.html" style="{_LINK}">Guide for reviewers and readers</a></p>'
        '<p class="m" style="margin:.3rem 0 0">Below is the report the tool wrote for the made-up figure on the home page. '
        'Only this box was added. A report calls the two panels of a pair A and B: in this figure they are the panels '
        f'printed {PAIR[0]} (red box) and {PAIR[1]} (blue box).</p></div>\n')

def noise(rng, shape, sigma):
    n = cv2.GaussianBlur(rng.standard_normal(shape).astype(np.float32), (0, 0), sigma)
    return n / (n.std() + 1e-6)

def field(seed, H, W, spacing=96, photons=70):
    """One exposure of one field, RGB 0..255. Cells are the regions around jittered grid points, with wavy borders."""
    rng = np.random.default_rng(seed); P = 2 * spacing; HH, WW = H + 2 * P, W + 2 * P
    pts = []
    for r, y in enumerate(np.arange(spacing / 2, HH, spacing * 0.866)):
        for x in np.arange(spacing / 2, WW, spacing):
            if rng.random() < 0.06: continue
            pts.append((x + (spacing / 2 if r % 2 else 0) + rng.normal(0, spacing * 0.2), y + rng.normal(0, spacing * 0.2)))
    pts = np.clip(np.array(pts), 1, [WW - 2, HH - 2]).astype(int)
    seeds = np.full((HH, WW), 255, np.uint8); seeds[pts[:, 1], pts[:, 0]] = 0
    _, lab = cv2.distanceTransformWithLabels(seeds, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    yy, xx = np.mgrid[0:HH, 0:WW].astype(np.float32); a = spacing * 0.16
    mx, my = xx + a * noise(rng, (HH, WW), spacing * 0.33), yy + a * noise(rng, (HH, WW), spacing * 0.33)
    lab = cv2.remap(lab.astype(np.float32), mx, my, cv2.INTER_NEAREST, borderMode=cv2.BORDER_REFLECT).astype(np.int32)
    n = int(lab.max()) + 1
    edge = np.zeros((HH, WW), np.float32)
    edge[:, 1:] += lab[:, 1:] != lab[:, :-1]; edge[1:, :] += lab[1:, :] != lab[:-1, :]; edge = np.minimum(edge, 1)
    inside = cv2.distanceTransform((edge == 0).astype(np.uint8), cv2.DIST_L2, 3)
    gain = rng.uniform(0.6, 1.3, n).astype(np.float32); theta = rng.uniform(0, np.pi, n).astype(np.float32)
    cx = np.zeros(n, np.float32); cy = np.zeros(n, np.float32)
    for x, y in pts: cx[lab[y, x]] = x; cy[lab[y, x]] = y
    nuc = np.zeros((HH, WW), np.float32)                                    # nuclei: mottled ellipses
    for x, y in pts:
        if inside[y, x] < spacing * 0.13: continue
        ax = rng.uniform(0.17, 0.25) * spacing, rng.uniform(0.12, 0.17) * spacing
        cv2.ellipse(nuc, ((float(x), float(y)), (2 * ax[0], 2 * ax[1]), float(rng.uniform(0, 180))), float(rng.uniform(0.55, 1.0)), -1, cv2.LINE_AA)
    nmask = cv2.GaussianBlur(np.minimum(nuc * 3, 1), (0, 0), 2.0)
    nuc = cv2.GaussianBlur(nuc, (0, 0), 1.6) * (0.78 + 0.22 * noise(rng, (HH, WW), 2.2)) * (0.9 + 0.1 * noise(rng, (HH, WW), 6))
    t = theta[lab]; dx, dy = xx - cx[lab], yy - cy[lab]                     # actin: parallel fibres in each cell ...
    u = -dx * np.sin(t) + dy * np.cos(t) + 2.5 * np.sin((dx * np.cos(t) + dy * np.sin(t)) / (spacing * 0.3) + gain[lab] * 9)
    table = rng.random((n, 256)).astype(np.float32) ** 4
    k = u / 2.6; k0 = np.floor(k).astype(np.int32); f = (k - k0).astype(np.float32)
    fib = table[lab, k0 & 255] * (1 - f) + table[lab, (k0 + 1) & 255] * f
    fib *= np.clip(0.55 + 0.6 * noise(rng, (HH, WW), spacing * 0.2), 0, 1.6) * np.clip(inside / 5, 0, 1) * (1 - 0.75 * nmask)
    junction = cv2.GaussianBlur(edge, (0, 0), 1.3) * np.clip(1.0 + 0.45 * noise(rng, (HH, WW), spacing * 0.25), 0.25, 2)   # ... bright borders ...
    haze = 0.06 + 0.08 * np.clip(inside / (spacing * 0.3), 0, 1)                                                      # ... and a weak haze
    act = cv2.GaussianBlur((2.0 * junction + 1.35 * fib + haze) * gain[lab], (0, 0), 0.9)
    y0, x0 = yy[P:P + H, P:P + W] - P, xx[P:P + H, P:P + W] - P
    vig = 1 - 0.2 * (((x0 / W - 0.5) ** 2 + (y0 / H - 0.5) ** 2) / 0.5)   # uneven light, then photon noise
    shot = lambda c: rng.poisson(np.clip(c, 0, 4) * photons).astype(np.float32) / photons + rng.normal(0, 0.012, c.shape).astype(np.float32)
    act, nuc = shot(0.55 * act[P:P + H, P:P + W] * vig), shot(0.8 * nuc[P:P + H, P:P + W] * vig)
    rgb = np.dstack([0.20 * nuc + 0.95 * act, 0.42 * nuc + 0.97 * act, 1.0 * nuc + 0.93 * act])
    return (np.clip(rgb, 0, 1) ** (1 / 1.15) * 255 + 0.5).astype(np.uint8)

def panels():
    """Six panels, A to F. B and F come from one exposure, shifted sideways by (1 - SHARE) of a panel width."""
    shift = round(PW * (1 - SHARE)); shared = field(11, PH + 80, PW + shift + 80)
    out = {k: field(s, PH, PW) for k, s in zip('ACDE', (21, 22, 23, 24))}
    out[PAIR[0]] = shared[40:40 + PH, 40:40 + PW]; out[PAIR[1]] = shared[40:40 + PH, 40 + shift:40 + shift + PW]
    return dict(sorted(out.items())), shift

def sheet(P):
    """The six panels as one labelled figure on white. Returns the picture and each panel's box."""
    gap, left, top, pad = 26, 96, 74, 36
    W = left + 3 * PW + 2 * gap + pad; H = top + 2 * PH + gap + 34 + pad
    im = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(im); F = lambda s: ImageFont.load_default(size=s); boxes = {}
    for c, name in enumerate(COLS): d.text((left + c * (PW + gap) + PW / 2, 26), name, font=F(30), fill='black', anchor='ma')
    for i, k in enumerate(P):
        r, c = divmod(i, 3); x, y = left + c * (PW + gap), top + r * (PH + gap + 34)
        im.paste(Image.fromarray(P[k]), (x, y + 34)); boxes[k] = [x, y + 34, x + PW, y + 34 + PH]
        d.text((x, y - 4), k, font=F(32), fill='black')
        if c == 0: d.text((30, y + 34 + PH / 2), ROWS[r].replace(' ', '\n'), font=F(26), fill='black', anchor='mm', align='center')
    return im, boxes

def main():
    os.makedirs(IMG, exist_ok=True); P, shift = panels()
    for k, a in P.items(): Image.fromarray(a).save(os.path.join(IMG, f'hero-{k.lower()}.webp'), quality=82, method=6)
    im, boxes = sheet(P); fig = os.path.join(IMG, 'example-figure.jpg'); im.save(fig, quality=92, subsampling=0)
    with tempfile.TemporaryDirectory() as tmp:                               # the tool's own answer for this figure
        out = os.path.join(tmp, 'out'); t = time.time()
        r = subprocess.run(['sh', os.path.join(HERE, '..', 'scripts', 'run_local.sh'), fig, out], capture_output=True, text=True,
                           env={**os.environ, 'PYTHON': sys.executable})
        secs = time.time() - t
        if r.returncode: sys.exit(r.stdout + r.stderr)
        J = json.load(open(os.path.join(out, 'report.json')))
        assert J['pairs_total'] == 1, f"expected one pair, got {J['pairs_total']}"
        q = J['pairs'][0]; inside = lambda b, k: abs(b[0] - boxes[k][0]) < 12 and abs(b[1] - boxes[k][1]) < 12
        assert {k for k in boxes for b in (q['box_a'], q['box_b']) if inside(b, k)} == set(PAIR), 'the pair found is not B and F'
        html = open(os.path.join(out, 'report.html'), encoding='utf-8').read(); assert html.count('<body><main>\n') == 1
        open(os.path.join(HERE, 'example-report.html'), 'w', encoding='utf-8').write(html.replace('<body><main>\n', '<body><main>\n' + BACK))
        card = Image.open(os.path.join(out, q['card'])); w = card.width                 # the top half: both panels boxed in the figure
        card.crop((0, round(w * .0232), w, round(w * .311))).resize((1200, 345), Image.LANCZOS).save(os.path.join(IMG, 'report-card.jpg'), quality=82)
        shutil.copy(os.path.join(out, q['compare']), os.path.join(IMG, 'report-compare.jpg'))
    n = dict(panels=6, pairs_compared=15, pair=list(PAIR), shared_percent=round(SHARE * 100), shift_percent=round(100 * shift / PW),
             matched_points=q['inliers'], scale=q['scale'], angle=abs(q['angle']), correlation=round(q['zncc'], 2),
             matched_area_percent=round(q['overlap_share'] * 100), mean_difference=q['mean_difference'], other_matches=J['other_matches_sorted_away'])
    json.dump(n, open(os.path.join(IMG, 'example.json'), 'w'), indent=1)
    print(json.dumps(n, indent=1)); print(f'scan took {secs:.0f} s on this computer')

if __name__ == '__main__': main()
