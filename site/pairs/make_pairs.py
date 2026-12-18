"""Draw the practice pairs for the "check a pair" form (docs/HELP.md) from computer-generated pictures. No real paper is used.

Each pair gets two pictures:
- img/Pxx.jpg, the one the form shows: the left panel and the right panel, nothing else, so the answer has to come from
  looking at the panels.
- img/Pxx_fit.jpg, for after answering: the same two panels and the left one fitted onto the right with the same kind of
  fit the scripts use (SIFT points, RANSAC, rotation + one scale + shift, mirrored tried too), with the difference over the
  part where they overlap. It is linked from answers.json only, because the fit itself gives the answer away.
Some pairs are the same picture reused (shifted, cropped, mirrored, enlarged or made lighter) and some are two different
pictures made to look alike. Which is which is in answers.json, for scoring the answers.

usage: python site/pairs/make_pairs.py      (writes site/pairs/img/*.jpg, pairs.json and answers.json)
needs: numpy, Pillow, opencv-python-headless
"""
import io, json, os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'img')
UP = 3


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:                  # Pillow < 10.1
        return ImageFont.load_default()


def jpeg(im, q=80):
    buf = io.BytesIO(); im.save(buf, 'JPEG', quality=q)
    return Image.open(io.BytesIO(buf.getvalue())).convert('RGB')


def texture(seed, n=260):
    """Blurry coloured dots on grey: looks like a stained tissue section, carries no meaning."""
    r = np.random.default_rng(seed)
    im = Image.new('RGB', (n, n), (205, 205, 205)); d = ImageDraw.Draw(im)
    for _ in range(int(130 * (n / 200) ** 2)):
        c = tuple(int(v) for v in r.integers(40, 230, 3)); x, y = (int(v) for v in r.integers(0, n, 2)); s = int(r.integers(3, 13))
        d.ellipse((x - s, y - s, x + s, y + s), fill=c)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), float) + r.normal(0, 4, (n, n, 3))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def blot(seed, layout_seed=None, w=300, h=70, lanes=6):
    """A grey strip with dark bands, like one row of a western blot. Same layout_seed = same lane pattern, new band shapes."""
    lay = np.random.default_rng(seed if layout_seed is None else layout_seed)
    strengths = lay.uniform(0.3, 1.0, lanes)
    r = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    a = np.full((h, w), 225.0) + r.normal(0, 3, (h, w))
    pitch = w / lanes
    for i, s in enumerate(strengths):
        cx = pitch * (i + 0.5) + r.normal(0, 2); cy = h / 2 + r.normal(0, 2)
        sx = pitch * 0.33 * r.uniform(0.85, 1.15); sy = h * 0.12 * r.uniform(0.8, 1.2)
        band = np.exp(-(((xx - cx) / sx) ** 4 + ((yy - cy) / sy) ** 2))
        band *= 1 + 0.15 * np.sin(xx / r.uniform(3, 6) + r.uniform(0, 6))      # uneven edge
        a -= 170 * s * band
    a = cv2.GaussianBlur(a, (0, 0), 0.8) + r.normal(0, 2.5, (h, w))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert('RGB')


def gray(im):
    return cv2.cvtColor(np.asarray(im)[:, :, ::-1].copy(), cv2.COLOR_BGR2GRAY)


def fit(a, b):
    """Rotation + one scale + shift from left a onto right b, mirrored tried too. Returns (M, mirrored, inliers) or None."""
    sift = cv2.SIFT_create(nfeatures=6000, contrastThreshold=0.01, edgeThreshold=15)
    B = cv2.resize(gray(b), None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC); kb, db = sift.detectAndCompute(B, None)
    best = None
    for mirror in (False, True):
        A = gray(a)[:, ::-1].copy() if mirror else gray(a)
        A = cv2.resize(A, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC); ka, da = sift.detectAndCompute(A, None)
        if da is None or db is None or len(ka) < 8 or len(kb) < 8:
            continue
        m = [x[0] for x in cv2.BFMatcher().knnMatch(da, db, k=2) if len(x) == 2 and x[0].distance < 0.75 * x[1].distance]
        if len(m) < 8:
            continue
        pa = np.float32([ka[g.queryIdx].pt for g in m]) / UP; pb = np.float32([kb[g.trainIdx].pt for g in m]) / UP
        M, inl = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=1.5)
        if M is not None and (best is None or int(inl.sum()) > best[2]):
            best = (M, mirror, int(inl.sum()))
    return best if best and best[2] >= 10 else None


def wrap(text, f, width):
    """Split a title into lines that fit width, so a long title is never cut off."""
    d = ImageDraw.Draw(Image.new('RGB', (1, 1))); lines, cur = [], ''
    for word in text.split():
        nxt = f'{cur} {word}'.strip()
        if cur and d.textlength(nxt, font=f) > width:
            lines.append(cur); cur = word
        else:
            cur = nxt
    return lines + [cur] if cur else lines


def tile(im, title, w, h, lines=None):
    f = font(17); ls = wrap(title, f, w - 12); n = max(len(ls), lines or 1); top = 8 + 21 * n
    t = Image.new('RGB', (w, h + top + 4), 'white'); t.paste(im, ((w - im.size[0]) // 2, top))
    d = ImageDraw.Draw(t)
    for i, line in enumerate(ls):
        d.text((6, 4 + 21 * i), line, fill='black', font=f)
    return t


def row_image(panels, w, h, foot=None):
    """Tiles side by side, with titles wrapped to the same number of lines so the panels line up."""
    f = font(17); n = max(len(wrap(title, f, w - 12)) for _, title in panels)
    tiles = [tile(im, title, w, h, n) for im, title in panels]
    th = tiles[0].size[1]
    im = Image.new('RGB', (len(tiles) * (w + 10) + 10, th + (30 if foot else 0)), 'white'); x = 0
    for t in tiles:
        im.paste(t, (x, 0)); x += w + 10
    if foot:
        ImageDraw.Draw(im).text((6, th + 6), foot, fill=(60, 60, 60), font=font(15))
    return im


def pair_image(left, right):
    f = fit(left, right)
    w, h = right.size
    if f is None:
        diff = Image.new('RGB', right.size, (235, 235, 235))
        ImageDraw.Draw(diff).text((8, h // 2 - 10), 'no fit found', fill='black', font=font(17))
        note = 'no fit found'
    else:
        M, mirror, n = f
        a = np.asarray(left)[:, ::-1] if mirror else np.asarray(left)
        warped = cv2.warpAffine(np.ascontiguousarray(a), M, (w, h), flags=cv2.INTER_CUBIC)
        mask = cv2.warpAffine(np.full(a.shape[:2], 255, np.uint8), M, (w, h), flags=cv2.INTER_NEAREST) > 0
        mask = cv2.erode(mask.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        d = np.abs(warped.astype(float).mean(2) - np.asarray(right, float).mean(2))
        out = np.full((h, w), 200, np.uint8)                                       # grey = outside the overlap
        out[mask] = np.clip(255 - 4 * d[mask], 0, 255).astype(np.uint8)            # darkened 4x so small differences show
        diff = Image.fromarray(out).convert('RGB')
        sc = float(np.hypot(M[0, 0], M[1, 0])); rot = float(np.degrees(np.arctan2(M[1, 0], M[0, 0])))
        note = f"{n} points agree; scale {sc:.2f}, turned {rot:.0f} deg{', mirrored' if mirror else ''}; " \
               f"overlap {mask.mean():.0%} of the right panel"
    tw = max(left.size[0], w) + 16; th = max(left.size[1], h)
    question = row_image([(left, 'Left'), (right, 'Right')], tw, th)
    answer = row_image([(left, 'Left'), (right, 'Right'), (diff, 'Left fitted onto right: difference')], tw, th,
                       'White = same grey level; dark = different; grey = outside the overlap')
    return question, answer, note


def neighbours(seed, gap=15, n=200):
    """Two fields side by side on one slide that do not overlap, each with three large dark cells drawn separately
    at about the same places, so the pair looks alike at a glance but shares no pixels."""
    big = texture(seed, n=2 * n + gap + 20)
    r = np.random.default_rng(seed + 1000); halves = []
    for x0 in (10, 10 + n + gap):
        f = big.crop((x0, 10, x0 + n, 10 + n)); d = ImageDraw.Draw(f)
        for cx, cy in ((50, 60), (140, 80), (95, 150)):
            cx += int(r.integers(-6, 7)); cy += int(r.integers(-6, 7)); s = int(r.integers(14, 19))
            d.ellipse((cx - s, cy - s, cx + s, cy + s), fill=tuple(int(v) for v in r.integers(50, 80, 3)))
        a = np.asarray(f.filter(ImageFilter.GaussianBlur(1.0)), float) + r.normal(0, 3, (n, n, 3))
        halves.append(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))
    return halves


def build():
    t1, t2, t3, t4 = texture(21), texture(22), texture(23), texture(24)
    n1, n2 = neighbours(61)
    pairs = [   # (id, kind, left, right, truth, how it was made)
        ('P01', 'microscopy', t1.crop((0, 0, 200, 200)), t1.crop((50, 40, 250, 240)), 'same',
         'two crops of one picture, shifted'),
        ('P02', 'microscopy', t2.crop((0, 0, 200, 200)), t3.crop((0, 0, 200, 200)), 'different',
         'two pictures drawn the same way from different random seeds'),
        ('P03', 'microscopy', t4.crop((20, 20, 220, 220)),
         Image.fromarray(np.clip(np.asarray(t4.crop((20, 20, 220, 220)).transpose(Image.Transpose.FLIP_LEFT_RIGHT), float) * 0.8 + 30, 0, 255).astype(np.uint8)),
         'same', 'one picture mirrored and made lighter with less contrast'),
        ('P04', 'blot', blot(31), blot(31).resize((330, 77), Image.Resampling.BICUBIC), 'same',
         'one strip enlarged 1.1x'),
        ('P05', 'blot', blot(41, layout_seed=40), blot(42, layout_seed=40), 'different',
         'two strips with the same band strengths but separately drawn bands and noise'),
        ('P06', 'microscopy', t1.crop((10, 10, 210, 210)),
         jpeg(t1.crop((10, 10, 210, 210)).resize((70, 70), Image.Resampling.BILINEAR), 35).resize((200, 200), Image.Resampling.BICUBIC),
         'same', 'one picture shrunk to 70 px, saved as a poor JPEG and blown up again'),
        ('P07', 'blot', blot(51), blot(52), 'different', 'two separately drawn strips'),
        ('P08', 'microscopy', t2.crop((0, 0, 260, 130)), t2.crop((0, 90, 260, 220)), 'same',
         'two neighbouring parts of one picture that share a 40 px strip'),
        ('P09', 'microscopy', n1, n2, 'different',
         'two neighbouring fields of one picture that do not overlap (15 px apart), each with three large dark cells '
         'drawn separately at about the same places'),
    ]
    os.makedirs(OUT, exist_ok=True)
    listing, answers = [], {}
    for pid, kind, left, right, truth, how in pairs:
        left, right = jpeg(left), jpeg(right)                                       # as published
        question, answer, note = pair_image(left, right)
        question.save(os.path.join(OUT, f'{pid}.jpg'), quality=85, optimize=True)
        answer.save(os.path.join(OUT, f'{pid}_fit.jpg'), quality=85, optimize=True)
        listing.append({'id': pid, 'source': 'synthetic', 'kind': kind, 'image': f'img/{pid}.jpg'})
        answers[pid] = {'answer': truth, 'how': how, 'fit': note, 'fit_image': f'img/{pid}_fit.jpg'}
        print(f'{pid} {kind:10s} {truth:9s} {note}')
    head = {'note': 'Pairs for the check-a-pair form. Only pairs listed here may be asked about. '
                    'source is synthetic (drawn by make_pairs.py) or public-notice (from a paper whose published '
                    'correction or retraction notice names the repeat; then notice_doi is required).'}
    json.dump({**head, 'pairs': listing}, open(os.path.join(HERE, 'pairs.json'), 'w'), indent=1)
    json.dump(answers, open(os.path.join(HERE, 'answers.json'), 'w'), indent=1)


if __name__ == '__main__':
    build()
