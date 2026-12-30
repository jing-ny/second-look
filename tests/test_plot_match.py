"""plot_match.py on made-up flow plots (issue #77). No network, no real papers.
Random clouds of points, drawn with axes, numbers and titles. One plot shows the points of another reflected over the diagonal, with
other axis text, at another size and saved as JPEG: it is reported, with the right turn. Plots of other clouds are not, and neither is
a second sample of the same populations, whose outline is the same and whose points are not. The ordinary scan finds no such pair here.
The same for density plots: solid clouds from blue to red, a word inside, and a grey frame round each plot, which must not count twice.
run: python tests/test_plot_match.py"""
import os, sys, json, subprocess, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', 'scripts'); sys.path.insert(0, S)
import plot_match as pm

def populations(seed):
    r = np.random.default_rng(seed)
    return [(r.uniform(0.2, 0.8, 2), r.uniform(0.03, 0.1, 2), r.uniform(-0.7, 0.7), int(r.integers(500, 1800))) for _ in range(int(r.integers(2, 5)))]

def points(seed, sample=0):
    """A few clouds in the unit square; another sample draws other points from the same clouds."""
    r = np.random.default_rng((seed, sample)); out = []
    for c, s, t, n in populations(seed):
        p = r.normal(size=(n, 2)) * s; out.append(p @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]) + c)
    p = np.vstack(out); return p[((p > 0.01) & (p < 0.99)).all(1)]

def plot(p, titles=('CD4', 'CD8'), first=0, size=190, colour=(190, 70, 30), frame=True, quality=None):
    """The points on two axes with numbers and titles, drawn at twice the size and made small."""
    k = 2; m = 46; W = size + m + 14; im = np.full((W * k, W * k, 3), 255, np.uint8); s = size * k; x0, y0 = m * k, 12 * k; f = cv2.FONT_HERSHEY_SIMPLEX; ink = (0, 0, 0)
    for x, y in (p * (s - 1)).astype(int): cv2.circle(im, (x0 + int(x), y0 + s - 1 - int(y)), 1, colour, -1)
    if frame: cv2.rectangle(im, (x0, y0), (x0 + s, y0 + s), ink, k)
    else: cv2.line(im, (x0, y0), (x0, y0 + s), ink, k); cv2.line(im, (x0, y0 + s), (x0 + s, y0 + s), ink, k)
    for i in range(4):
        u = s * (2 * i + 1) // 8; t = f'10^{first + i}'
        cv2.putText(im, t, (x0 + u - 12 * k, y0 + s + 14 * k), f, 0.3 * k, ink, 1, cv2.LINE_AA); cv2.putText(im, t, (x0 - 27 * k, y0 + s - u), f, 0.3 * k, ink, 1, cv2.LINE_AA)
    cv2.putText(im, titles[0], (x0 + s // 2 - 20 * k, y0 + s + 28 * k), f, 0.45 * k, ink, 1, cv2.LINE_AA)
    side = np.full((18 * k, 90 * k, 3), 255, np.uint8); cv2.putText(side, titles[1], (10 * k, 13 * k), f, 0.45 * k, ink, 1, cv2.LINE_AA)
    im[y0 + s // 2 - 45 * k:y0 + s // 2 + 45 * k, 0:18 * k] = cv2.rotate(side, cv2.ROTATE_90_COUNTERCLOCKWISE)
    im = cv2.resize(im, (W, W), interpolation=cv2.INTER_AREA)
    return cv2.imdecode(cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, quality])[1], cv2.IMREAD_COLOR) if quality else im

def density(p, titles=('CD4', 'CD8'), first=0, size=150, quality=40, word='P3 41.5%', violet=False):
    """The same axes with a solid cloud coloured by density, a printed word inside, and a grey outer frame, as a small JPEG.
    violet: the colours run from violet to yellow, with only a thin line of blue between violet and green."""
    im = plot(np.zeros((0, 2)), titles, first, size); h = np.histogram2d(1 - p[:, 1], p[:, 0], bins=size, range=[[0, 1], [0, 1]])[0]
    h = cv2.GaussianBlur(h.astype(np.float32), (0, 0), size / 45); h = h / h.max(); c = cv2.applyColorMap((np.clip(0.12 + 0.88 * h ** 0.6, 0, 1) * 255).astype(np.uint8), cv2.COLORMAP_JET)
    if violet: c = cv2.cvtColor(np.dstack([np.interp(h, (0.02, 0.2, 0.201, 1), (148, 144, 80, 25)), np.full(h.shape, 200), np.full(h.shape, 225)]).astype(np.uint8), cv2.COLOR_HSV2BGR)
    y, x = 13, 47; area = im[y:y + size - 2, x:x + size - 2]; k = h[:size - 2, :size - 2] > 0.02; area[k] = c[:size - 2, :size - 2][k]
    cv2.putText(im, word, (x + 6, y + 16), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.rectangle(im, (1, 1), (im.shape[1] - 3, im.shape[0] - 3), (110, 110, 110), 1)
    return cv2.imdecode(cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, quality])[1], cv2.IMREAD_COLOR)

def figure(*rows):
    H = [max(p.shape[0] for p in r) + 20 for r in rows]; W = max(sum(p.shape[1] + 20 for p in r) for r in rows); im = np.full((sum(H), W, 3), 255, np.uint8); y = 0
    for r, h in zip(rows, H):
        x = 0
        for p in r: im[y:y + p.shape[0], x:x + p.shape[1]] = p; x += p.shape[1] + 20
        y += h
    return im

def scan(*figs):
    d = tempfile.mkdtemp(); src = os.path.join(d, 'P', 'in'); os.makedirs(src)
    for n, f in enumerate(figs): cv2.imwrite(os.path.join(src, f'f{n}.png'), f)
    out = os.path.join(d, 'plots'); r = subprocess.run([sys.executable, '-I', os.path.join(S, 'plot_match.py'), src, out], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-500:]
    return json.load(open(os.path.join(out, 'plots.json'))), out, src, d

def main():
    diagonal = lambda p: p[:, ::-1]
    for seed in range(1, 7):
        a = points(seed); others = [plot(points(seed + 20 * k), titles=(f'FL{k}', 'SSC')) for k in (1, 2, 3)]
        j, out, src, d = scan(figure([plot(a), others[0]], [others[1], plot(diagonal(a), ('FSC-A', 'CD19'), 1, 150, quality=40)], [others[2]]))
        assert j['plots'] == 5, f'cloud {seed}: 5 plots drawn, {j["plots"]} found'
        assert len(j['turned']) == 1 and not j['as_printed'], f'cloud {seed}: expected the one reflected pair, got {j["turned"]} and {j["as_printed"]}'
        q = j['turned'][0]
        assert (q['turn'], q['mirrored']) in ((270, True), (90, True)) and {q['box_a'][0] // 100, q['box_b'][0] // 100} == {0, 3}, q
        assert os.path.getsize(os.path.join(out, q['card'])) > 0
    subprocess.run([sys.executable, os.path.join(S, 'panelscan.py'), src, os.path.join(d, 'ps')], check=True, capture_output=True)
    ordinary = len(json.load(open(os.path.join(d, 'ps', 'hits.json'))))
    # every orientation is named rightly, and a plot without a frame works too
    a = points(3); m = pm.area(plot(a), pm.plots(plot(a))[0])
    for (turn, mirror), p in (((90, False), np.c_[1 - a[:, 1], a[:, 0]]), ((180, False), 1 - a), ((270, False), np.c_[a[:, 1], 1 - a[:, 0]]), ((0, True), np.c_[1 - a[:, 0], a[:, 1]]), ((270, True), diagonal(a))):
        b = plot(p, frame=False, colour=(30, 30, 30)); r = pm.compare(m, pm.area(b, pm.plots(b)[0]))
        assert r[0][1] == (turn, mirror) and r[0][0] - r[1][0] > 0.2, (turn, mirror, r[:2])
    # other samples of the same populations: the same outline, other points. Not reported, reflected or not.
    for seed in range(1, 7):
        j = scan(figure([plot(points(seed)), plot(points(seed, 1))], [plot(diagonal(points(seed, 2)))]))[0]
        assert j['plots'] == 3 and not j['turned'] and not j['as_printed'], f'cloud {seed}: another sample was reported: {j["turned"]} {j["as_printed"]}'
    j = scan(figure([plot(points(9)), plot(points(9), ('FL1', 'FL2'), 2)]))[0]
    assert len(j['as_printed']) == 1 and not j['turned'], 'one plot shown twice as it is belongs in "as_printed"'
    for seed in range(1, 7):
        a = points(seed); others = [density(points(seed + 20 * k), (f'FL{k}', 'SSC')) for k in (1, 2, 3)]
        j, out, src, d = scan(figure([density(a), others[0]], [others[1], density(diagonal(a), ('FSC-A', 'CD19'), 1, 120, word='P7 8.2%')], [others[2]]))
        assert j['plots'] == 5, f'density plots {seed}: 5 plots drawn in grey frames, {j["plots"]} found'
        assert len(j['turned']) == 1 and not j['as_printed'], f'density plots {seed}: expected the one reflected pair, got {j["turned"]} and {j["as_printed"]}'
        q = j['turned'][0]; assert (q['turn'], q['mirrored']) in ((270, True), (90, True)) and q['by'] == 'colours', q
        j = scan(figure([density(a), density(a, ('FL1', 'FL2'), 2)]))[0]; assert not j['turned'], f'density plots {seed}: a plot shown twice as it is was called turned'
    a = points(1); x, y = density(a, violet=True, quality=90), density(diagonal(a), ('FSC-A', 'CD19'), 1, 120, word='P7 8.2%', violet=True, quality=90)
    j = scan(figure([x, density(points(21), violet=True)], [y, density(points(41), violet=True)]))[0]
    assert len(j['turned']) == 1 and j['turned'][0]['by'] == 'colours', f'clouds from violet to yellow: {j["turned"]}'
    teal = x.copy(); k = teal.max(2).astype(int) - teal.min(2) > 40; teal[k] = (150, 140, 20); assert pm.blob(teal, pm.plots(teal)[-1]) is None, 'a cloud in one colour is no density plot'
    im = np.full((400, 400, 3), 255, np.uint8); cv2.line(im, (50, 30), (50, 350), (0, 0, 0), 2); cv2.line(im, (50, 350), (370, 350), (0, 0, 0), 2)
    for i, c in enumerate(((200, 60, 30), (40, 40, 210), (60, 170, 60))): cv2.rectangle(im, (80 + 90 * i, 150 + 40 * i), (140 + 90 * i, 335), c, -1)
    assert pm.blob(im, pm.plots(im)[0]) is None, 'coloured bars are no density plot'
    print(f'ok: 6 reflected plots reported among 30 made-up plots and no other pair; the ordinary scan lists {ordinary} pair(s) in the last figure; '
          'all orientations named rightly; other samples of the same clouds not reported; 6 reflected density plots reported among 30, each counted once, and 1 from violet to yellow')

if __name__ == '__main__': main()
