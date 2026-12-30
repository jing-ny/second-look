"""Which figure of the article is each scanned picture? Label and caption from the article's XML.
usage: figure_names.py <article dir with the XML and the figure files> <dir of scanned pictures> <out json>
The XML ties each figure file to its <fig>: a label ("Figure 4") and a caption. The pictures that are scanned come out of
the PDF and carry no figure number, so each is compared with the figure files as a small grey thumbnail and takes the label
of the one it matches: correlation at least MIN_R and nearly the same shape. A picture that matches no figure file this way
is looked for inside each of them, for the PDF often holds a figure in pieces, or with other margins (#91): matched points,
one upright placement, and the two pictures compared there. Such an entry has `points`, and `inside`, the share of the picture
that lies on the figure file. A picture that is on no figure file gets no entry (a supplementary page, a logo, a repeated
page ornament). Nothing is guessed from the order of pages.
When a second figure file with another label matches within TIE of the best, the label names both ("Figure 3 or Figure 8")
and `also` holds the other entries: two figure files that are the same picture cannot be told apart here.
Writes {picture file: {label, caption, figure_file, r[, points, inside][, also]}}; an empty object when there is no XML or no figure file.
The idea of keeping label and caption beside each picture is from fetchpdf (MIT) by The Metascience Observatory."""
import sys, os, re, glob, json, html
import numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
MIN_R, SHAPE, T, TIE = 0.9, 0.08, 48, 0.01   # thumbnail correlation; allowed difference in width/height ratio; thumbnail side; two files this close are both named
PIECE_R, PIECE_POINTS, PIECE_COVER = 0.85, 30, 0.8   # a piece: blurred grey correlation where it lies, matched points, and the share of the picture or of the figure file that is covered
PIECE_GAP, PIECE_SIDE, PIECE_TURN = 0.05, 1200, 3    # another figure file is as good unless its correlation is this much lower or it has under half of the points; longest side compared; degrees off upright
IMG = ('.jpg', '.jpeg', '.png', '.gif', '.tif', '.tiff', '.bmp')

def text(x): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x))).strip()

def figures(xml):
    """[(label, caption, [href, ...])] for every <fig> of the XML, in order."""
    out = []
    for f in re.findall(r'(?s)<fig[\s>].*?</fig>', xml):
        lab = re.search(r'(?s)<label>(.*?)</label>', f); cap = re.search(r'(?s)<caption>(.*?)</caption>', f)
        out.append((text(lab.group(1)) if lab else '', text(cap.group(1)) if cap else '', [os.path.basename(h) for h in re.findall(r'xlink:href="([^"]+)"', f)]))
    return out

def thumb(path):
    im = Image.open(path).convert('L'); v = np.asarray(im.resize((T, T), Image.BILINEAR), np.float32).ravel()
    return im.width / im.height, v - v.mean()

def points(path):
    """The grey picture, at most PIECE_SIDE long, and its SIFT points."""
    im = Image.open(path).convert('L'); im.thumbnail((PIECE_SIDE, PIECE_SIDE), Image.BOX); g = np.array(im)
    return (g,) + cv2.SIFT_create(4000, contrastThreshold=0.02).detectAndCompute(g, None)

def place(pic, fig):
    """Where the picture lies on the figure file: (correlation there, matched points, share of the picture on the figure file), or None."""
    (g, k, d), (f, kf, df) = pic, fig
    if d is None or df is None or min(len(d), len(df)) < 2: return None
    good = [m for m, n in cv2.BFMatcher().knnMatch(d, df, 2) if m.distance < 0.8 * n.distance]
    if len(good) < PIECE_POINTS: return None
    a, b = np.float32([k[m.queryIdx].pt for m in good]), np.float32([kf[m.trainIdx].pt for m in good]); cv2.setRNGSeed(1)
    M, ok = cv2.estimateAffinePartial2D(a, b, ransacReprojThreshold=3, maxIters=5000)
    if M is None: return None
    n = len({tuple(p) for p in b[ok.ravel() > 0].round()}); scale = float(np.hypot(M[0, 0], M[1, 0]))   # many points on one spot count once
    if n < PIECE_POINTS or abs(np.degrees(np.arctan2(M[1, 0], M[0, 0]))) > PIECE_TURN: return None
    h, w = f.shape; on = cv2.warpAffine(np.full_like(g, 255), M, (w, h), flags=cv2.INTER_NEAREST) > 0
    inside = float(on.sum() / (g.size * scale * scale))
    if max(inside, on.mean()) < PIECE_COVER: return None
    small = cv2.GaussianBlur(g, (0, 0), max(0.01, 0.5 / scale - 0.5)) if scale < 0.7 else g
    u, v = (cv2.GaussianBlur(x.astype(np.float32), (0, 0), 1.5)[on] for x in (cv2.warpAffine(small, M, (w, h)), f)); u = u - u.mean(); v = v - v.mean()
    r = float(u @ v) / (float(np.linalg.norm(u) * np.linalg.norm(v)) or 1.0)
    return (r, n, min(inside, 1.0)) if r >= PIECE_R else None

def main(src, pics, out):
    xml = ' '.join(open(x, encoding='utf-8', errors='replace').read() for x in sorted(glob.glob(os.path.join(src, '*.xml'))))
    files = {os.path.splitext(n)[0]: n for n in sorted(os.listdir(src)) if n.lower().endswith(IMG)} if os.path.isdir(src) else {}
    known = []
    for label, caption, hrefs in figures(xml):
        for h in hrefs:
            n = h if os.path.isfile(os.path.join(src, h)) else files.get(os.path.splitext(h)[0]) or files.get(h)   # the XML often leaves the extension out
            if not n: continue
            try: known.append((label, caption, n) + thumb(os.path.join(src, n)))
            except Exception: pass
    names = {}; seen = {}
    for p in sorted(glob.glob(os.path.join(pics, '*.png'))):
        try: shape, v = thumb(p)
        except Exception: continue
        fits = []
        for label, caption, n, s, w in known:
            if abs(shape / s - 1) > SHAPE: continue
            d = float(np.linalg.norm(v) * np.linalg.norm(w)); r = float(v @ w) / d if d else 0.0
            if r >= MIN_R: fits.append(dict(label=label, caption=caption, figure_file=n, r=round(r, 3)))
        fits.sort(key=lambda f: -f['r'])                       # sorted() keeps the XML's order among equals
        tied = [f for f in fits if fits[0]['r'] - f['r'] <= TIE]
        if not fits:                                           # not the whole of a figure file: a piece of one, or one with other margins (#91)
            if not known: continue
            me = points(p)
            for label, caption, n, s, w in known:
                if n not in seen: seen[n] = points(os.path.join(src, n))
                at = place(me, seen[n])
                if at: fits.append(dict(label=label, caption=caption, figure_file=n, r=round(at[0], 3), points=at[1], inside=round(at[2], 2)))
            if not fits: continue
            fits.sort(key=lambda f: -f['r'] * f['points'])      # many points on a true place, few on a look-alike
            tied = [f for f in fits if fits[0]['r'] - f['r'] < PIECE_GAP and 2 * f['points'] >= fits[0]['points']]
        best = next((f for f in tied if f['label']), fits[0])  # a figure file without a label (a graphical abstract) gives way
        near = [f for f in tied if f['label'] and f['label'] != best['label']]
        if near:                                               # two figure files are the same picture: say both, choose neither
            best = dict(best, label=' or '.join([best['label']] + [f['label'] for f in near]), also=[dict(f) for f in near])
        names[os.path.basename(p)] = best
    json.dump(names, open(out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(f'{len(names)} of {len(glob.glob(os.path.join(pics, "*.png")))} pictures named, from {len(known)} figure files')

if __name__ == '__main__':
    if len(sys.argv) != 4: sys.exit(__doc__.split('\n')[1])
    main(*sys.argv[1:])
