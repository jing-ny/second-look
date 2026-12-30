"""One small synthetic case per sorting type of triage.py / tiers.py. No network, no real papers.
Each case is one "paper" with one figure of two panels; the scripts run as run_paper.sh runs them (panelscan, triage),
then tiers.py over all cases. A case passes when its strongest hit (most consistent points, i.e. the pair the case is
about) is sorted into the expected type. Weaker incidental hits (e.g. a mirrored match of one round blob) are printed, not judged.
run: python tests/test_triage.py"""
import os, sys, json, subprocess, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', 'scripts')
sys.path.insert(0, S); from tiers import tier   # the second-pass rule itself, applied to each triage hit

def texture(seed, n=220, bg=205):
    r = np.random.default_rng(seed); im = np.full((n, n, 3), bg, np.uint8)
    for _ in range(140):
        c = tuple(int(v) for v in r.integers(40, 230, 3)); p = tuple(int(v) for v in r.integers(0, n, 2))
        cv2.circle(im, p, int(r.integers(3, 14)), c, -1)
    im = cv2.GaussianBlur(im, (0, 0), 1.2)
    return np.clip(im + r.normal(0, 4, im.shape), 0, 255).astype(np.uint8)

def figure(*panels, gap=40):
    """Panels side by side on a white page, gap pixels apart."""
    h = max(p.shape[0] for p in panels) + 2 * gap; w = sum(p.shape[1] for p in panels) + gap * (len(panels) + 1)
    fig = np.full((h, w, 3), 255, np.uint8); x = gap
    for p in panels: fig[gap:gap + p.shape[0], x:x + p.shape[1]] = p; x += p.shape[1] + gap
    return fig

def icon():
    """A small table: black text on one flat grey."""
    im = np.full((160, 220, 3), 200, np.uint8)
    for k, w in enumerate(['Group', 'n', 'Mean', 'SD']): cv2.putText(im, w, (8 + 52 * k, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    for r in range(4):
        for k in range(4): cv2.putText(im, f'{(r * 7 + k * 13) % 97}.{r + k}', (8 + 52 * k, 56 + 30 * r), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1)
    cv2.line(im, (4, 34), (216, 34), (0, 0, 0), 1)
    return im

def labelled(seed):
    """A texture with a black label box in one corner: panel letter, scale bar and its text."""
    im = texture(seed); im[180:212, 140:214] = 0
    cv2.putText(im, 'B', (146, 206), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    cv2.rectangle(im, (172, 200), (208, 204), (255, 255, 255), -1); cv2.putText(im, '50um', (170, 194), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 255, 255), 1)
    return im

def strip(seed):
    """A different texture above the same strip with four screw heads (an imaging stage or holder), its own sensor noise."""
    st = np.full((90, 220, 3), 90, np.uint8)
    for x, y, r in ((14, 14, 6), (200, 22, 8), (40, 76, 7), (172, 72, 10)): cv2.circle(st, (x, y), r, (230, 230, 230), -1)
    st = np.clip(st + np.random.default_rng(seed).normal(0, 4, st.shape), 0, 255).astype(np.uint8)
    return np.vstack([texture(seed, bg=150)[:130], st])

def cloud(other):
    """The same point cloud (an embedding plot) coloured by one value, or by another value that follows it loosely."""
    r = np.random.default_rng(5); pts = r.normal(110, 40, (250, 2)).clip(5, 215).astype(int)
    v = np.random.default_rng(1).random(250)
    if other: v = 0.3 * v + 0.7 * np.random.default_rng(2).random(250)
    im = np.zeros((220, 220, 3), np.uint8)
    cm = cv2.applyColorMap(np.uint8(v * 255)[:, None], cv2.COLORMAP_VIRIDIS)[:, 0]
    for p, c in zip(pts, cm): cv2.circle(im, tuple(int(x) for x in p), 3, tuple(int(x) for x in c), -1)
    return im

def jpeg(im, q=60): return cv2.imdecode(cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, q])[1], cv2.IMREAD_COLOR)

def overlap():
    """One textured panel shaped like an L, and a copy of a part of it placed in the notch: the two boxes intersect.
    (panelscan cuts rectangles out of connected regions, so two boxes of one image only intersect around such a notch.)"""
    p = texture(7); fig = np.full((300, 300, 3), 255, np.uint8); fig[40:260, 40:260] = p
    fig[40:150, 150:260] = 255; fig[50:120, 170:240] = p[120:190, 20:90]
    return fig

def nochannel(im, c=0):   # c=0 is blue in OpenCV's BGR order
    im = im.copy(); im[..., c] = 0; return im

def composite(green, blue_seed, blue=1.0, red_seed=None, red=1.0):
    """A two- or three-colour picture: one textured layer in green, round spots in blue and, if asked, in red."""
    g = cv2.cvtColor(texture(green), cv2.COLOR_BGR2GRAY); im = np.zeros(g.shape + (3,), np.uint8); im[..., 1] = g
    def spots(seed, gain):
        r = np.random.default_rng(seed); layer = np.zeros(g.shape, np.float32)
        for _ in range(60): cv2.circle(layer, (int(r.integers(0, g.shape[1])), int(r.integers(0, g.shape[0]))), int(r.integers(4, 9)), 255, -1)
        return np.uint8(cv2.GaussianBlur(layer, (0, 0), 1.5) * gain)
    im[..., 0] = spots(blue_seed, blue)
    if red_seed is not None: im[..., 2] = spots(red_seed, red)
    return im

def printed(seed):
    """Other spots in blue and red, nothing in green, under the same printed labels: white boxes and white letters."""
    im = composite(1, seed, blue=1.0, red_seed=seed + 50, red=0.45); im[..., 1] = 0; h, w = im.shape[:2]
    for x, y, text in ((0, h - 30, 'DAPI'), (w - 74, h - 30, '200x'), (w - 74, 0, 'd 14')):
        im[y:y + 30, x:x + 74] = 255; cv2.putText(im, text, (x + 4, y + 22), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 0), 2)
    cv2.putText(im, 'Merge', (6, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
    return im

def dark(seed):
    """A micrograph on a dark ground: nothing in it is near white, so white print on it stands apart."""
    return np.uint8(texture(seed, bg=40) * 0.7)

def few(seed, n):
    """A blue picture on black with n bright cells of another colour on top: a channel, or its merge with a sparse second one."""
    im = np.zeros((220, 220, 3), np.uint8); im[..., 0] = cv2.cvtColor(dark(seed), cv2.COLOR_BGR2GRAY) * 2; r = np.random.default_rng(seed + 1)
    for _ in range(n): cv2.circle(im, (int(r.integers(15, 205)), int(r.integers(15, 205))), 5, (0, 150, 0), -1)   # faint beside the blue: a minor channel
    return im

def pieces(*groups):
    """Dark textured pieces on a light, uneven ground; each group is (seed, how many)."""
    r = np.random.default_rng(5); g = cv2.GaussianBlur(r.normal(0, 1, (220, 220)).astype(np.float32), (0, 0), 25)
    g = 225 + 25 * (g - g.min()) / (g.max() - g.min()) + r.normal(0, 3, (220, 220))
    for seed, n in groups:
        r = np.random.default_rng(seed)
        for _ in range(n):
            m = np.zeros((220, 220), np.uint8); cv2.ellipse(m, (int(r.integers(25, 195)), int(r.integers(25, 195))), (int(r.integers(12, 20)), int(r.integers(12, 20))), 0, 0, 360, 1, -1)
            t = cv2.GaussianBlur(r.normal(0, 1, (220, 220)).astype(np.float32), (0, 0), 2); g = np.where(m > 0, np.clip(90 + 45 * t / t.std(), 20, 170), g)
    return cv2.cvtColor(np.uint8(np.clip(g, 0, 255)), cv2.COLOR_GRAY2BGR)

def middle(seed, other):
    """A picture whose middle is another picture."""
    im = dark(seed); im[60:160, 60:160] = dark(other)[60:160, 60:160]; return im

def bar(im):
    """The same picture with a white scale bar, its text and a white label printed on it (#92)."""
    im = im.copy(); cv2.rectangle(im, (118, 186), (206, 198), (255, 255, 255), -1)
    cv2.putText(im, '100 um', (112, 176), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    cv2.putText(im, 'Control', (8, 34), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 3)
    return im

def arrows(im):
    """The same picture with a white time label and white arrowheads printed on it (#92)."""
    im = im.copy(); cv2.putText(im, '24 h', (120, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (255, 255, 255), 3)
    for x, y in ((40, 70), (150, 120), (70, 170), (180, 190), (110, 90)):
        cv2.fillConvexPoly(im, np.array([(x, y), (x - 22, y - 9), (x - 22, y + 9)], np.int32), (255, 255, 255))
    return im

CASES = [  # (paper id, expected type of the strongest hit, figure)
    ('FLAT', 'flat', lambda: figure(icon(), icon())),
    ('CHANNEL', 'channel', lambda: figure(texture(11), nochannel(texture(11)))),
    ('LAYER', 'tier1', lambda: figure(composite(51, 1), composite(51, 2))),                          # the same green layer under other blue spots (#78)
    ('LAYERRED', 'tier1', lambda: figure(composite(55, 1, blue=0, red_seed=2), composite(55, 1, blue=0, red_seed=3))),         # the same with other red spots: typed "different", red weighs more in grey
    ('MERGE', 'channel', lambda: figure(composite(52, 3), composite(52, 3, red_seed=4, red=0.45))),             # a picture beside its merge: red only on one side
    ('STRONGER', 'channel', lambda: figure(composite(53, 5, red_seed=6, red=0.12), composite(53, 5, red_seed=7, red=0.45))),   # red differs, and is far stronger on one side
    ('FAINT', 'tier1', lambda: figure(composite(54, 8, blue=0.12), jpeg(composite(54, 8, blue=0.12), 40))),        # a faint channel, saved hard as JPEG (#78)
    ('PRINT', 'channel', lambda: figure(printed(61), printed(62))),                                  # green agrees only through the white print on both
    ('WHITEBAR', 'tier1', lambda: figure(dark(71), bar(dark(71)))),                                   # one picture, a white scale bar and labels on one copy (#92)
    ('ARROWS', 'tier1', lambda: figure(bar(dark(72)), arrows(dark(72)))),                             # one picture under two different sets of white print (#92)
    ('FEWCELLS', 'different', lambda: figure(bar(few(75, 0)), few(75, 5))),                          # a picture beside its merge with a few cells in another colour stays set aside
    ('LIGHT', 'different', lambda: figure(pieces((127, 3), (1127, 8)), pieces((127, 3), (2127, 8)))),   # a light ground: three pieces shared, eight more in each panel only
    ('MIDDLE', 'different', lambda: figure(dark(76), middle(76, 77))),                               # one picture with another in its middle: the channels do not agree
    ('BARONLY', 'different', lambda: figure(bar(dark(73)), bar(dark(74)))),                           # two pictures under the same white print stay set aside
    ('LABEL', 'label', lambda: figure(labelled(21), labelled(22))),
    ('PARTIAL', 'partial', lambda: figure(strip(31), strip(32))),
    ('SIMILAR', 'similar', lambda: figure(cloud(False), cloud(True))),
    ('OVERLAP', 'overlap', overlap),
    ('T1EXACT', 'tier1', lambda: figure(texture(41), texture(41))),
    ('T1JPEG', 'tier1', lambda: figure(texture(42), jpeg(texture(42)))),
    ('T1MIRROR', 'tier1 mirrored', lambda: figure(texture(43), cv2.flip(texture(43), 1))),
]

KEYS = ('inliers', 'scale', 'angle', 'flip', 'zncc', 'zncc_whole', 'min_channel', 'overlap_share')
def desc(t): return f"{t['type']}/{tier(t)} " + ' '.join(f'{k} {t[k]}' for k in KEYS if k in t)

def main():
    d = tempfile.mkdtemp(); work = os.path.join(d, 'work')
    run = lambda *a: subprocess.run([sys.executable, '-I', *a], check=True, capture_output=True, text=True)
    for pid, want, make in CASES:
        src = os.path.join(work, pid, 'in'); os.makedirs(src); cv2.imwrite(os.path.join(src, 'fig1.png'), make())
        ps = os.path.join(work, pid, 'panelscan')
        run(os.path.join(S, 'panelscan.py'), src, ps, '10')
        run(os.path.join(S, 'triage.py'), src, os.path.join(ps, 'hits.json'), os.path.join(work, pid, 'triage'))
    bad = 0
    for pid, want, _ in CASES:
        hits = sorted(json.load(open(os.path.join(work, pid, 'triage', 'triage.json'))), key=lambda t: -t['inliers'])
        got = tier(hits[0]) + (' mirrored' if hits[0]['flip'] else '') if hits else 'no hit'; ok = got == want; bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} {pid:9} expected {want:14} got {got}" + (f"  [{desc(hits[0])}]" if hits and not ok else ''))
        for t in hits[1:]: print(f'     {pid:9} other hit, not judged: {desc(t)}')
    # tiers.py end to end, with one tier-1 hit picture removed: it must warn and go on, not stop
    ids = [c[0] for c in CASES]; gone = os.path.join(work, 'T1EXACT', 'panelscan', 'p000.png'); os.remove(gone)
    r = run(os.path.join(S, 'tiers.py'), work, os.path.join(d, 't'), *ids)
    per = json.load(open(os.path.join(d, 't.json')))['per_paper']
    if 'missing hit picture' not in r.stderr: bad += 1; print('FAIL tiers.py gave no warning for a missing hit picture')
    else: print('ok   tiers.py warns about a missing hit picture and finishes')
    if sorted(per) != sorted(ids): bad += 1; print('FAIL tiers.py did not report every case:', sorted(per))
    if bad: sys.exit(f'{bad} check(s) failed')

if __name__ == '__main__': main()
