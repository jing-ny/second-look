"""One small synthetic case per sorting type of triage.py / tiers.py. No network, no real papers.
Each case is one "paper" with one figure of two panels; the scripts run as run_paper.sh runs them (panelscan, triage),
then tiers.py over all cases. A case passes when its strongest hit (most consistent points, i.e. the pair the case is
about) is sorted into the expected type. Weaker incidental hits (e.g. a mirrored match of one round blob) are printed, not judged.
run: python tests/test_triage.py"""
import os, sys, json, subprocess, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', 'scripts')
sys.path.insert(0, S); from tiers import graphic_region, tier   # the second-pass rule itself, applied to each triage hit
import triage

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

def word_box(text, dark=False, h=54, w=120):
    """A printed word on a shaded drawing box or a dark plot background, saved as JPEG (#76)."""
    if dark: im = np.full((h, w, 3), (10, 10, 12), np.uint8); fg = (240, 240, 230)
    else:
        y = np.linspace(165, 230, h, dtype=np.float32)[:, None]
        im = np.repeat(np.repeat(y[:, :, None], w, axis=1), 3, axis=2).astype(np.uint8)
        cv2.rectangle(im, (1, 1), (w - 2, h - 2), (70, 80, 90), 2); fg = (15, 15, 15)
    cv2.putText(im, text, (8, h - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.75, fg, 2, cv2.LINE_AA)
    return jpeg(im, 55)

def small_photo(seed, h=54, w=120):
    """A textured photograph of the same size as word_box(), saved as JPEG (#76)."""
    return jpeg(texture(seed, max(h, w))[:h, :w], 55)

def fibers(seed, n=180):
    """Bright parallel fluorescence filaments on a dark background: 1-directional edges must stay tier1 (#76)."""
    r = np.random.default_rng(seed); im = np.full((n, n, 3), 5, np.uint8)
    for y in range(12, n - 10, 14):
        cv2.line(im, (8, y), (n - 8, y + int(r.integers(-3, 4))), (0, int(r.integers(180, 255)), 0), 2, cv2.LINE_AA)
    return np.clip(cv2.GaussianBlur(im, (0, 0), 0.7) + r.normal(0, 2, im.shape), 0, 255).astype(np.uint8)

def blot_gaps(seed, rows=3, h=180, w=220):
    """Western blot rows separated by white gaps inside a thin frame: must stay tier1 (#76)."""
    r = np.random.default_rng(seed); im = np.full((h, w, 3), 245, np.uint8)
    rh = (h - 24 - (rows - 1) * 8) // rows
    for k in range(rows):
        y0 = 12 + k * (rh + 8); s = np.clip(215 + r.normal(0, 5, (rh, w - 24)), 170, 245)
        for x in range(22, w - 42, 36):
            cv2.ellipse(s, (x, int(r.integers(rh // 3, 2 * rh // 3))), (int(r.integers(7, 13)), int(r.integers(3, 6))), 0, 0, 360, float(r.integers(35, 110)), -1)
        s = np.clip(cv2.GaussianBlur(s.astype(np.float32), (0, 0), 2.0) + r.normal(0, 4, s.shape), 0, 255).astype(np.uint8)
        im[y0:y0 + rh, 12:w - 12] = s[:, :, None]; cv2.rectangle(im, (12, y0), (w - 13, y0 + rh - 1), (40, 40, 40), 2)
    cv2.rectangle(im, (2, 2), (w - 3, h - 3), (60, 60, 60), 2)
    return jpeg(im, 65)

def fluor_named(seed, n=180):
    """Sparse blue DAPI + red fluorescence picture with a white scale bar and printed name: must stay tier1 (#76)."""
    r = np.random.default_rng(seed); im = np.full((n, n, 3), 4, np.uint8)
    b, red = np.zeros((n, n), np.float32), np.zeros((n, n), np.float32)
    for _ in range(12):
        cx, cy = int(r.integers(32, n - 32)), int(r.integers(45, n - 45))
        cv2.circle(b, (cx, cy), int(r.integers(5, 9)), 245, -1)
        cv2.circle(red, (cx + int(r.integers(-5, 6)), cy + int(r.integers(-5, 6))), int(r.integers(2, 5)), 180, -1)
    im[..., 0] = np.uint8(cv2.GaussianBlur(b, (0, 0), 1.3)); im[..., 2] = np.uint8(cv2.GaussianBlur(red, (0, 0), 1.1))
    cv2.putText(im, 'DAPI', (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.rectangle(im, (n - 66, n - 18), (n - 12, n - 12), (255, 255, 255), -1)
    cv2.putText(im, '100 um', (n - 72, n - 24), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255, 255, 255), 1, cv2.LINE_AA)
    return jpeg(im, 75)

def framed_plot(seed, h=220, w=240):
    """Repeated framed plot (coloured bars + error bars + axes + tick labels on a shaded canvas): must stay tier1 (#76)."""
    r = np.random.default_rng(seed)
    bg = np.clip(np.linspace(215, 248, h, dtype=np.float32)[:, None] + r.normal(0, 3, (h, w)), 190, 255).astype(np.uint8)
    im = np.repeat(bg[:, :, None], 3, axis=2)
    cv2.rectangle(im, (36, 16), (w - 14, h - 34), (25, 25, 25), 2)
    cols = ((195, 95, 65), (65, 160, 95), (75, 95, 205), (190, 145, 55))
    for i, (c, v, nm) in enumerate(zip(cols, (85, 130, 58, 112), ('Ctrl', 'Low', 'Med', 'High'))):
        x0, y0 = 50 + i * 44, h - 35 - v
        cv2.rectangle(im, (x0, y0), (x0 + 26, h - 35), c, -1); cv2.rectangle(im, (x0, y0), (x0 + 26, h - 35), (25, 25, 25), 1)
        cv2.line(im, (x0 + 13, y0 - 12), (x0 + 13, y0 + 12), (20, 20, 20), 1)
        cv2.line(im, (x0 + 8, y0 - 12), (x0 + 18, y0 - 12), (20, 20, 20), 1)
        cv2.putText(im, nm, (x0 - 2, h - 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (20, 20, 20), 1, cv2.LINE_AA)
    for val, y in (('0', h - 31), ('50', h - 95), ('100', h - 159)):
        cv2.putText(im, val, (6, y), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (20, 20, 20), 1, cv2.LINE_AA)
    return jpeg(im, 65)

def box_plot(seed, h=220, w=260):
    """Repeated filled box plot with whiskers and tick labels: must stay tier1 (#76)."""
    r = np.random.default_rng(seed)
    bg = np.clip(np.linspace(225, 250, h, dtype=np.float32)[:, None] + r.normal(0, 2.5, (h, w)), 200, 255).astype(np.uint8)
    im = np.repeat(bg[:, :, None], 3, axis=2)
    cv2.line(im, (40, 16), (40, h - 36), (25, 25, 25), 2); cv2.line(im, (40, h - 36), (w - 14, h - 36), (25, 25, 25), 2)
    cols = ((180, 110, 70), (80, 155, 95), (90, 95, 195), (185, 140, 70))
    for i, ((cx, y1, y2, ym), c) in enumerate(zip(((72, 68, 128, 98), (122, 58, 118, 88), (172, 74, 134, 104), (222, 62, 122, 92)), cols)):
        cv2.rectangle(im, (cx - 14, y1), (cx + 14, y2), c, -1); cv2.rectangle(im, (cx - 14, y1), (cx + 14, y2), (25, 25, 25), 1)
        cv2.line(im, (cx - 14, ym), (cx + 14, ym), (15, 15, 15), 2)
        cv2.line(im, (cx, y1 - 24), (cx, y1), (25, 25, 25), 1); cv2.line(im, (cx, y2), (cx, y2 + 24), (25, 25, 25), 1)
        cv2.line(im, (cx - 7, y1 - 24), (cx + 7, y1 - 24), (25, 25, 25), 1); cv2.line(im, (cx - 7, y2 + 24), (cx + 7, y2 + 24), (25, 25, 25), 1)
        cv2.putText(im, f'G{i + 1}', (cx - 9, h - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (20, 20, 20), 1, cv2.LINE_AA)
    return jpeg(im, 75)

def violin_plot(seed, wide=False, h=220, w=280):
    """Repeated filled violin plot (bimodal or wide Gaussian with median white dots): must stay tier1 (#76)."""
    r = np.random.default_rng(seed)
    bg = np.clip(np.linspace(225, 250, h, dtype=np.float32)[:, None] + r.normal(0, 2.5, (h, w)), 200, 255).astype(np.uint8)
    im = np.repeat(bg[:, :, None], 3, axis=2)
    cv2.line(im, (34, 16), (34, h - 36), (25, 25, 25), 2); cv2.line(im, (34, h - 36), (w - 10, h - 36), (25, 25, 25), 2)
    cols = ((185, 115, 75), (85, 155, 100), (95, 100, 195), (185, 145, 75)); ys = np.arange(34, 168)
    prof = (22 * np.exp(-0.5 * ((ys - 101) / 26.0) ** 2) if wide
            else 12 * (0.85 * np.exp(-0.5 * ((ys - 76) / 14.0) ** 2) + 0.95 * np.exp(-0.5 * ((ys - 126) / 16.0) ** 2)))
    for i, (cx, c) in enumerate(zip((64, 124, 184, 244), cols)):
        pts = np.vstack([np.column_stack([np.round(cx - prof), ys]), np.column_stack([np.round(cx + prof), ys])[::-1]]).astype(np.int32)
        cv2.fillPoly(im, [pts], c); cv2.polylines(im, [pts], True, (25, 25, 25), 1, cv2.LINE_AA)
        cv2.line(im, (cx, 66), (cx, 138), (20, 20, 20), 2); cv2.circle(im, (cx, 101), 3, (255, 255, 255), -1)
        cv2.putText(im, f'V{i + 1}', (cx - 9, h - 16), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (20, 20, 20), 1, cv2.LINE_AA)
    return jpeg(im, 75)

def dim_named(seed, h=180, w=230):
    """A dim, soft fluorescence picture with a name and a scale printed large on it: nearly all the contrast is in the print (#76)."""
    r = np.random.default_rng(seed); g = np.zeros((h, w), np.float32); yy, xx = np.mgrid[:h, :w]
    for _ in range(16):
        x, y, s = r.integers(0, w), r.integers(0, h), r.uniform(7, 15); g += r.uniform(0.4, 1) * np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * s * s))
    im = np.full((h, w, 3), 5, np.uint8)
    im[..., 1] = np.clip(5 + 34 * g + r.normal(0, 1, g.shape), 0, 120); im[..., 0] = np.clip(5 + 14 * g, 0, 120)
    cv2.putText(im, 'Tubulin', (6, 34), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.putText(im, '20 um', (120, 168), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255, 255, 255), 2, cv2.LINE_AA)
    return jpeg(im, 85)

def point_box(seed, h=72, w=80):
    """The inside of a small box plot with its data points drawn on it; many touch and form dark knots (#76)."""
    r = np.random.default_rng(seed); im = np.full((h, w, 3), 255, np.uint8)
    cv2.rectangle(im, (3, 10), (w - 4, h - 8), (190, 190, 190), -1); cv2.rectangle(im, (3, 10), (w - 4, h - 8), (0, 0, 0), 2)
    cv2.line(im, (3, h // 2 + 4), (w - 4, h // 2 + 4), (0, 0, 0), 3)
    for _ in range(26): cv2.circle(im, (int(w / 2 + r.normal(0, 20)), int(r.integers(2, h - 2))), 4, (0, 0, 0), -1, cv2.LINE_AA)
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
    ('WORD', 'label', lambda: figure(word_box('ARG 128'), word_box('ARG 128'))),                        # printed word in a shaded drawing box (#76)
    ('SHORTWORD', 'label', lambda: figure(word_box('AR2', w=74), word_box('AR3', w=74))),               # 2-letter shared prefix across two gene boxes (#76)
    ('DARKWORD', 'label', lambda: figure(word_box('LEU 245', dark=True), word_box('LEU 245', dark=True))),  # residue label on a dark plot background (#76)
    ('SMALLPIC', 'tier1', lambda: figure(small_photo(61), small_photo(61))),                            # repeated photograph of the same size stays tier1 (#76)
    ('FIBERS', 'tier1', lambda: figure(fibers(62), fibers(62))),                                        # parallel bright fluorescence filaments stay tier1 (#76)
    ('BLOTGAPS', 'tier1', lambda: figure(blot_gaps(63), blot_gaps(63))),                                # blot with white gaps between rows stays tier1 (#76)
    ('FLUORNAME', 'tier1', lambda: figure(fluor_named(64), fluor_named(64))),                           # fluorescence with scale bar and printed name stays tier1 (#76)
    ('DIMNAME', 'tier1', lambda: figure(dim_named(1), dim_named(1))),                                   # dim fluorescence under large printed names stays tier1 (#76)
    ('DIMOTHER', 'label', lambda: figure(dim_named(1), dim_named(2))),                                  # two dim pictures under the same printed names stay set aside
    ('FRAMEDPLT', 'tier1', lambda: figure(framed_plot(65), framed_plot(65))),                           # repeated framed bar chart stays tier1 (#76)
    ('BOXPLOT', 'tier1', lambda: figure(box_plot(66), box_plot(66))),                                   # repeated filled box plot with whiskers stays tier1 (#76)
    ('VIOLIN', 'tier1', lambda: figure(violin_plot(67), violin_plot(67))),                              # repeated bimodal violin plot with median dots stays tier1 (#76)
    ('WVIOLIN', 'tier1', lambda: figure(violin_plot(68, wide=True), violin_plot(68, wide=True))),       # repeated wide Gaussian violin plot with median dots stays tier1 (#76)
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
    # direct unit checks for triage.graphic(): bool vs uint8 masks, channel/dtype handling, empty inputs, symmetry in both orders, and tier() without 'graphic'
    wb = word_box('ARG 128'); m = np.zeros(wb.shape[:2], bool); m[6:-6, 6:-6] = True
    gb = triage.graphic(wb, m); g1 = cv2.cvtColor(wb, cv2.COLOR_BGR2GRAY)
    for u in (m.astype(np.uint8), m.astype(np.uint8) * 255):
        assert triage.graphic(wb, u) == gb, (u.max(), triage.graphic(wb, u), gb)
    assert triage.graphic(g1[:, :, None], m) == triage.graphic(g1, m)
    assert triage.graphic(wb.astype(np.int32), m) == triage.graphic(wb.astype(np.float64), m)
    z0 = dict(smooth=0.0, sharp=0.0, edge_p95=0.0, ortho=0.0, glyph=0.0, ground=0.0)
    assert triage.graphic(wb, np.zeros(wb.shape[:2], bool)) == z0
    assert triage.graphic(np.zeros((0, 0, 3), np.uint8), np.zeros((0, 0), bool)) == z0
    # touching data points form two knots on one line: not a word, whatever the seed; two thin letters still are (#76)
    inner = np.zeros((72, 80), bool); inner[3:-3, 3:-3] = True
    for seed in (0, 2, 3, 5, 6, 7): assert not graphic_region(triage.graphic(point_box(seed), inner)), seed
    # both orders: swapping panel A and panel B must give the same tier (including flip=True), and only a pair where BOTH panels look printed is set aside (#76)
    wb_big = cv2.resize(wb, (150, 68), interpolation=cv2.INTER_CUBIC)
    for fl in (False, True):
        b_im = cv2.flip(wb_big, 1) if fl else wb_big
        m_ab, m_ba = triage.measure(wb, b_im, fl), triage.measure(b_im, wb, fl)
        assert m_ab is not None and m_ba is not None
        assert tier(dict(type='same', inliers=m_ab['refit_inliers'], angle=0.0, scale=m_ab['stretch_x'], flip=fl, **m_ab)) == 'label'
        assert tier(dict(type='same', inliers=m_ba['refit_inliers'], angle=0.0, scale=m_ba['stretch_x'], flip=fl, **m_ba)) == 'label'
    # asymmetric pair: one side printed word, the other side textured picture -> both orders stay tier1
    base_hit = dict(type='same', inliers=40, overlap_share=0.6, zncc=0.99, zncc_whole=0.95, min_channel=0.99, angle=0.0, scale=1.0, flip=False)
    yes_g = dict(smooth=0.7, sharp=0.5, edge_p95=180.0, ortho=0.4, glyph=0.85)
    no_g = dict(smooth=0.6, sharp=0.2, edge_p95=90.0, ortho=0.3, glyph=0.1)
    assert tier({**base_hit, 'graphic_a': yes_g, 'graphic_b': no_g}) == 'tier1'
    assert tier({**base_hit, 'graphic_a': no_g, 'graphic_b': yes_g}) == 'tier1'
    assert tier({**base_hit, 'graphic_a': yes_g, 'graphic_b': yes_g}) == 'label'
    assert tier(base_hit) == 'tier1' and tier({**base_hit, 'graphic': {'smooth': 0.9}}) == 'tier1' and tier({**base_hit, 'graphic': {'ortho': None}}) == 'tier1'
    # real picture pair in both orders (fluorescence with scale bar & name at two scales -> both orders stay tier1)
    fn_a = fluor_named(64); fn_b = cv2.resize(fn_a, (160, 160), interpolation=cv2.INTER_AREA)
    f_ab, f_ba = triage.measure(fn_a, fn_b, False), triage.measure(fn_b, fn_a, False)
    assert f_ab is not None and f_ba is not None
    assert tier(dict(type='same', inliers=f_ab['refit_inliers'], angle=0.0, scale=f_ab['stretch_x'], flip=False, **f_ab)) == 'tier1'
    assert tier(dict(type='same', inliers=f_ba['refit_inliers'], angle=0.0, scale=f_ba['stretch_x'], flip=False, **f_ba)) == 'tier1'
    print('ok   triage.graphic handles bool, uint8, dtype/channel, empty masks and both panel orders cleanly')
    if bad: sys.exit(f'{bad} check(s) failed')

if __name__ == '__main__': main()
