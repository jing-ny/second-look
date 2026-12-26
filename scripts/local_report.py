"""One HTML file with the result of run_local.sh. It holds its pictures itself, has no script, and loads nothing.
Beside it, report.json holds the same result for programs and agents, and <cards dir>/compare_NNN.jpg the comparison pictures.
usage: local_report.py <scan dir> <tiers json> <cards dir> <out.html>
The report describes what matches what, with numbers. It draws no conclusion."""
import sys, os, re, json, base64, html, datetime
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I does not add the script's folder
import triage, manifest
E = lambda s: html.escape(str(s))
CSS = """:root{--t:#1c1d1f;--m:#5b5f66;--l:#dcdfe3;--p:#f4f6f8;--a:#245cc8;color-scheme:light dark}
@media(prefers-color-scheme:dark){:root{--t:#e7e8ea;--m:#a6abb3;--l:#3a3e44;--p:#1f2227;--a:#8fb3ff}body{background:#15171a}}
body{margin:0;color:var(--t);font:17px/1.55 system-ui,sans-serif}main{max-width:64rem;margin:auto;padding:1.5rem 1.25rem 3rem}
h1{font-size:1.5rem}h2{font-size:1.2rem;margin-top:2.2rem}.m{color:var(--m)}li,p{overflow-wrap:anywhere;max-width:46rem}
.box{background:var(--p);border-left:4px solid var(--a);padding:.2rem 1.1rem;border-radius:0 6px 6px 0}
.pair{border-top:1px solid var(--l);margin-top:2.2rem}img{max-width:100%;height:auto;border:1px solid var(--l);background:#fff}"""

def jpg(im, q=88): return 'data:image/jpeg;base64,' + base64.b64encode(cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, q])[1]).decode()

def compare(a, b, flip):
    """The first panel laid onto the second, the second, and their difference, cut to the shared area.
    None when the fit cannot be repeated."""
    r = triage.fit(a, b, flip)
    if r is None: return None
    bb = cv2.flip(b, 1) if flip else b; h, w = bb.shape[:2]
    wa = cv2.warpAffine(a, r['M'], (w, h), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255))
    mask = cv2.erode(cv2.warpAffine(np.full(a.shape[:2], 255, np.uint8), r['M'], (w, h), flags=cv2.INTER_NEAREST), np.ones((3, 3), np.uint8)) > 0
    if mask.sum() < 100: return None
    ga, gb = [cv2.cvtColor(x, cv2.COLOR_BGR2GRAY).astype(np.float64) for x in (wa, bb)]
    ga = (ga - ga[mask].mean()) * (gb[mask].std() / max(ga[mask].std(), 1e-6)) + gb[mask].mean()   # same brightness and contrast
    d = np.abs(ga - gb); d[~mask] = 0; ys, xs = np.where(mask); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    diff = cv2.cvtColor((255 - (3 * d).clip(0, 255)).astype(np.uint8), cv2.COLOR_GRAY2BGR); wa[~mask] = 255
    s = min(320 / (x1 - x0), 420 / (y1 - y0), 4)
    parts = [cv2.resize(x[y0:y1, x0:x1], None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA) for x in (wa, bb, diff)]
    gap = np.full((parts[0].shape[0], 12, 3), 255, np.uint8)
    return np.hstack([parts[0], gap, parts[1], gap, parts[2]]), float(d[mask].mean())

def pair(n, t, S, src, cards):
    a, b = S[t['a']], S[t['b']]; how = []
    if abs(t['angle']) > 1: how.append(f"turned {abs(t['angle']):.0f} degrees")
    if t.get('flip'): how.append('mirrored')
    if not 0.98 <= t['scale'] <= 1.02: how.append(f"resized {t['scale']:.2f} times")
    crop = lambda name, x: cv2.imread(os.path.join(src, name))[x[1]:x[3], x[0]:x[2]]
    c = compare(crop(t['a'], t['box_a']), crop(t['b'], t['box_b']), t.get('flip', False))
    o = [f'<section class="pair"><h2>Pair {n + 1}</h2>',
         f"<p><b>First panel (red box):</b> {E(a['name'])}<br><b>Second panel (blue box):</b> {E(b['name'])}</p>",
         f"<p>To lay the first onto the second it is {E(' and '.join(how)) if how else 'only shifted, not turned, mirrored or resized'}. "
         f"{t['inliers']} matched points; the matched area covers about {t['overlap_share'] * 100:.0f}% of the smaller panel; correlation there {t['zncc']:.2f} (1 = same).</p>"]
    card = os.path.join(cards, f'card_{n:03d}.jpg')
    if os.path.exists(card):
        with open(card, 'rb') as f: o.append(f'<img alt="Both panels boxed in their figures" src="data:image/jpeg;base64,{base64.b64encode(f.read()).decode()}">')
    if c:
        cv2.imwrite(os.path.join(cards, f'compare_{n:03d}.jpg'), c[0], [cv2.IMWRITE_JPEG_QUALITY, 88]); t['mean_difference'] = round(c[1], 1)
        o.append(f'<p><b>Shared area:</b> the first laid onto the second; the second; their difference after matching brightness, times 3 (white = same). Mean difference {c[1]:.1f} on a 0 to 255 scale.</p><img alt="The first panel laid onto the second, the second, and their difference" src="{jpg(c[0])}">')
    return '\n'.join(o + ['</section>'])

def main():
    scan, tj, cards, out = sys.argv[1:5]; src = os.path.join(scan, 'in')
    I = json.load(open(os.path.join(scan, 'sources.json'))); R = json.load(open(tj)); T = json.load(open(os.path.join(cards, 'cards.json')))
    flips = {(t['a'], str(t['box_a']), t['b'], str(t['box_b'])): t.get('flip', False) for t in R['tier1']}
    for t in T: t['flip'] = flips[(t['a'], str(t['box_a']), t['b'], str(t['box_b']))]
    S = {p['png']: p for p in I['pictures']}; total = len(R['tier1']); rest = sum(R['total'].values()) - total; same = I['same']
    with open(os.path.join(os.path.dirname(scan), 'log.txt'), encoding='utf-8', errors='replace') as f:
        bare = [S[k]['name'] for k in re.findall(r'^(\S+\.png) 0 panels$', f.read(), re.M) if k in S]
    m = manifest.build(scan, sorted({p['path'] for p in I['pictures']}), None, dict(min_points=10), 'run_local.sh ' + I['input'])
    json.dump(m, open(os.path.join(scan, 'manifest.json'), 'w'), indent=1)
    o = ['<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">',
         '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; img-src data:; style-src \'unsafe-inline\'">',
         f'<title>second-look: {E(I["input"])}</title><style>{CSS}</style></head><body><main>',
         f'<h1>{total} {"pair" if total == 1 else "pairs"} to look at in {E(I["input"])}</h1>',
         f'<p class="m">{len(S)} {'picture or page' if len(S) == 1 else 'pictures or pages'} scanned on this computer, {datetime.date.today()}. {rest} other matches (label text, charts, one panel cut twice and the like) were sorted away. Version {E((m["commit"] or "unknown")[:10])}.</p>',
         '<div class="box"><p><b>A match says two areas look alike. It does not say why.</b> Most repeats are ordinary: a shared control, an inset, one sample shown twice. Look at the full-size figure before you believe any pair.</p>',
         '<p><b>An empty list does not mean the figures are fine.</b> The scan misses repeats, above all in gels and blots, very small panels and low-resolution pictures.</p></div>']
    if I['problems']: o.append('<h2>Not scanned</h2><ul>' + ''.join(f"<li>{E(p['file'])}: {E(p['why'])}</li>" for p in I['problems']) + '</ul>')
    if same: o.append('<h2>Same picture, pixel for pixel</h2><p>Scanned once. Check that each copy is meant to be there.</p><ul>' + ''.join(f'<li>{E(a)} and {E(b)}</li>' for a, b in same) + '</ul>')
    if bare: o.append(f'<h2>No picture panels found</h2><p>Nothing in these was compared. That is normal for charts and text; if one holds photographs, check it by eye.</p><ul>' + ''.join(f'<li>{E(x)}</li>' for x in bare) + '</ul>')
    if total: o.append('<h2>For each pair</h2><ol><li>Read the two printed labels. Are they the same sample and condition?</li><li>If so, or if the legend or methods explain the repeat, it is ordinary.</li><li>If not, open the original image files (your own work) or the full-size figure (someone else\'s) and compare by eye.</li></ol>')
    if total > len(T): o.append(f'<p><b>Only the first {len(T)} of {total} pairs are shown.</b></p>')
    o += [pair(n, t, S, src, cards) for n, t in enumerate(T)] + ['</main></body></html>']
    with open(out, 'w', encoding='utf-8') as f: f.write('\n'.join(o))
    here = os.path.dirname(os.path.abspath(out)); rel = lambda kind, n: os.path.relpath(p, here) if os.path.exists(p := os.path.join(os.path.abspath(cards), f'{kind}_{n:03d}.jpg')) else None
    keep = ('box_a', 'box_b', 'inliers', 'scale', 'angle', 'flip', 'zncc', 'overlap_share', 'mean_difference')
    json.dump(dict(note='Leads for a person to check, not conclusions. The scan misses repeats: an empty list does not mean the figures are fine. '
                        'If the paper is unpublished or confidential, do not open its pictures with an online model. '
                        'In each pair, a and box_a are the first panel (red box in the pictures), b and box_b the second (blue box).',
                   input=I['input'], pictures_scanned=len(S), pairs_total=total, other_matches_sorted_away=rest,
                   pairs=[dict(pair=n + 1, a=S[t['a']]['name'], b=S[t['b']]['name'], **{k: t[k] for k in keep if k in t},
                               card=rel('card', n), compare=rel('compare', n)) for n, t in enumerate(T)],
                   not_scanned=I['problems'], no_panels_found=bare, identical_files=same),
              open(os.path.join(here, 'report.json'), 'w'), indent=1)
    print(f'{total} {"pair" if total == 1 else "pairs"} to look at')

if __name__ == '__main__': main()
