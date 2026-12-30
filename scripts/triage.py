"""Sort panelscan hits into types, so that a person looks first at "same picture" pairs.
usage: triage.py <dir of scanned png> <hits.json> <outdir>
Types (first rule that applies):
  flat      either panel is mostly a few flat grey levels (tables, icons, charts, label text)
  overlap   two boxes of one image that intersect (one panel cut twice)
  nofit     the fit could not be repeated
  channel   the picture matches but a colour channel present in one panel is missing or different in the other
            (single channel against merge, brightfield against overlay)
  different after fitting, the blurred grey correlation over the overlap is below 0.8
  The comparison is made inside the hull of the consistent match points, so a pair that shares only part of a panel is kept.
  The fit is first one scale (rotation, scale, shift); it is then refitted with separate x and y stretch, and the refit is
  used when it keeps clearly more points (AFFINE_MIN_GAIN) without shearing (fit = partial / affine). stretch_x, stretch_y and
  stretch_ratio are recorded for every measured hit; a ratio well away from 1 means one picture was resized unevenly.
  same      everything else: same picture content in both panels -> look at these
Writes triage.json and same_NN.jpg contact sheets. Thresholds are provisional and live in thresholds.py."""
import sys, os, json
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I does not add the script's folder
from thresholds import *
from enlarge import enlarge
import knn

def flatness(c):
    g = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY); h = np.bincount(g.ravel(), minlength=256)
    h[:FLAT_DARK] = 0               # a black fluorescence background is not "flat colour"
    return float(np.sort(h)[-FLAT_LEVELS:].sum() / g.size)

def sift(im, flip=False):
    """(points in the panel's own pixels, descriptors as bytes) of a panel, or of its mirror image."""
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    if flip: g = cv2.flip(g, 1)
    g, up = enlarge(g)
    k, d = cv2.SIFT_create(nfeatures=4000, contrastThreshold=0.01, edgeThreshold=15).detectAndCompute(g, None)
    return (np.float32([x.pt for x in k]) / up, d.astype(np.uint8)) if d is not None else (np.zeros((0, 2), np.float32), None)

def fit(a, b, flip, points=None):
    """points: the results of sift(a) and sift(b, flip), when the caller has them already."""
    (ka, da), (kb, db) = points or (sift(a), sift(b, flip))
    if da is None or db is None or len(ka) < 6 or len(kb) < 6: return None
    m = knn.good(da, db)
    if len(m) < 6: return None
    pa = ka[[g.queryIdx for g in m]]; pb = kb[[g.trainIdx for g in m]]
    M, inl = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=1.5, maxIters=5000)
    if M is None: return None
    r = dict(M=M, n=int(inl.sum()), pts=pb[inl.ravel() == 1], partial_inliers=int(inl.sum()), fit='partial')
    # refit with separate x and y stretch (issue #24). It only replaces the one-scale fit for a pair that already
    # fitted, when it keeps clearly more points (AFFINE_MIN_GAIN x) and does not shear the picture.
    F, finl = cv2.estimateAffine2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=1.5, maxIters=5000)
    if F is not None and finl.sum() >= AFFINE_MIN_GAIN * r['n']:
        sx, sy = float(np.hypot(F[0, 0], F[1, 0])), float(np.hypot(F[0, 1], F[1, 1]))
        skew = abs(F[0, 0] * F[0, 1] + F[1, 0] * F[1, 1]) / (sx * sy) if sx * sy > 0 else 1.0
        if skew < AFFINE_MAX_SKEW and 1 / AFFINE_MAX_RATIO < sx / sy < AFFINE_MAX_RATIO:
            r.update(M=F, n=int(finl.sum()), pts=pb[finl.ravel() == 1], fit='affine')
    return r

def stretch(M):
    sx, sy = float(np.hypot(M[0, 0], M[1, 0])), float(np.hypot(M[0, 1], M[1, 1]))
    return round(sx, 3), round(sy, 3), round(sx / sy, 3) if sy > 0 else 0.0

def zn(x, y):
    x = x - x.mean(); y = y - y.mean(); d = np.sqrt((x * x).sum() * (y * y).sum())
    return float((x * y).sum() / d) if d > 0 else 0.0

def graphic(im, mask):
    """Whether the matched region looks like sharp printed strokes on a smooth ground (#76)."""
    mask = np.asarray(mask, dtype=bool)
    if im.size == 0 or not mask.any(): return dict(smooth=0.0, sharp=0.0, edge_p95=0.0, ortho=0.0)
    if im.ndim == 3 and im.shape[2] == 1: g = im[:, :, 0].astype(np.float32)
    elif im.ndim == 3: g = cv2.cvtColor(im if im.dtype in (np.uint8, np.uint16, np.float32) else im.astype(np.float32), cv2.COLOR_BGR2GRAY).astype(np.float32)
    else: g = im.astype(np.float32)
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) / 4, cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3) / 4
    gm, lap = np.hypot(gx, gy), np.abs(g - cv2.blur(g, (3, 3)))
    gm_m, lap_m, g_m = gm[mask], lap[mask], g[mask]
    ne, nz, st = (gm_m < 25) & (g_m >= FLAT_DARK), gm_m >= 4, mask & (gm >= 15)
    smooth = float((lap_m[ne] < 1.2).mean()) if ne.sum() >= 30 else 0.0
    sharp = float((gm_m[nz] >= 35).mean()) if nz.sum() >= 20 else 0.0
    if st.sum() >= 20:
        w = gm[st]; u2 = ((gx[st] + 1j * gy[st]) / w) ** 2; ws = float(w.sum(dtype=np.float64))
        # 4-fold * (1 - 2-fold): high for orthogonal strokes (letters, boxes, grids), near 0 for 1-way parallel bands/fibers
        ortho = float(abs((w * (u2 * u2)).sum()) / ws * max(0.0, 1.0 - abs((w * u2).sum()) / ws))
    else: ortho = 0.0
    return dict(smooth=round(smooth, 3), sharp=round(sharp, 3), edge_p95=round(float(np.percentile(gm_m, 95)), 1), ortho=round(ortho, 3))

def measure(a, b, flip, points=None):
    r = fit(a, b, flip, points)
    if r is None: return None
    M, n, pts = r['M'], r['n'], r['pts']; bb = cv2.flip(b, 1) if flip else b; h, w = bb.shape[:2]
    wa = cv2.warpAffine(a, M, (w, h), flags=cv2.INTER_CUBIC)
    mask = cv2.warpAffine(np.full(a.shape[:2], 255, np.uint8), M, (w, h), flags=cv2.INTER_NEAREST) > 0
    mask = cv2.erode(mask.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    # compare only where the matched points are: the hull of the consistent points, grown a little
    hull = np.zeros((h, w), np.uint8)
    if len(pts) >= 3: cv2.fillConvexPoly(hull, cv2.convexHull(pts.astype(np.int32)), 1)
    hull = cv2.dilate(hull, np.ones((9, 9), np.uint8)) > 0
    whole = mask.copy(); mask = mask & hull
    if mask.sum() < MIN_COMPARE_PX: return None
    bl = lambda im: cv2.GaussianBlur(im.astype(np.float32), (0, 0), 1.0)
    gray_b = cv2.cvtColor(bb, cv2.COLOR_BGR2GRAY)
    ga, gb = bl(cv2.cvtColor(wa, cv2.COLOR_BGR2GRAY)), bl(gray_b)
    z = zn(ga[mask], gb[mask]); zw = zn(ga[whole], gb[whole]); ch = []; each = {}
    uv = [(bl(wa[..., i])[mask], bl(bb[..., i])[mask]) for i in range(3)]
    top = max(max(float(u.std()), float(v.std())) for u, v in uv)          # the spread of the strongest colour channel
    for u, v in uv:
        su, sv = float(u.std()), float(v.std())
        if su < CH_EMPTY_STD and sv < CH_EMPTY_STD: continue    # channel empty in both
        if max(su, sv) < CH_MINOR_RATIO * top: continue         # a faint channel in both: JPEG saving scrambles it and says nothing about the picture
        ch.append(0.0 if min(su, sv) < CH_WEAK_RATIO * max(su, sv) else zn(u, v))
    # each channel again without the near-white parts (labels, scale bars, their boxes, blank margins), for tiers.py and for a
    # person. White print is in every channel, so a channel with nothing else in it would agree perfectly between any two panels.
    # A pixel is left out when it is near-white in either panel, so a merge bright enough to turn white loses that part as well.
    # min_channel, above, is measured with the white parts in.
    white = ((wa.min(2) > PRINT_WHITE) | (bb.min(2) > PRINT_WHITE)).astype(np.uint8)
    pic = mask & (cv2.dilate(white, np.ones((PRINT_EDGE, PRINT_EDGE), np.uint8)) == 0)
    if pic.sum() >= MIN_COMPARE_PX:
        uv = [(bl(wa[..., i])[pic], bl(bb[..., i])[pic]) for i in range(3)]; top = max(max(float(u.std()), float(v.std())) for u, v in uv)
        for i, (u, v) in enumerate(uv):
            su, sv = float(u.std()), float(v.std())
            each['bgr'[i]] = dict(spread_a=round(su, 1), spread_b=round(sv, 1), r=round(zn(u, v), 3), minor=bool(max(su, sv) < CH_MINOR_RATIO * top))
    sx, sy, ratio = stretch(M); area = abs(float(np.linalg.det(M[:, :2])))   # area factor of the fit (sc*sc for one scale)
    share = float(mask.sum() / min(w * h, a.shape[0] * a.shape[1] * area))   # matched region as a share of the smaller panel
    return dict(refit_inliers=n, partial_inliers=r['partial_inliers'], fit=r['fit'], stretch_x=sx, stretch_y=sy, stretch_ratio=ratio,
                zncc=round(z, 3), zncc_whole=round(zw, 3), min_channel=round(min(ch), 3) if ch else 1.0, channels=each,
                graphic=graphic(gray_b, mask), overlap_share=round(min(share, 1.0), 2))

if __name__ == '__main__':
    src, hj, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
    hits = json.load(open(hj)); cache = {}
    def crop(name, box):
        if name not in cache: cache[name] = cv2.imread(os.path.join(src, name))
        return cache[name][box[1]:box[3], box[0]:box[2]]
    known = {}
    def points(name, box, flip):
        """SIFT once per panel: a panel that is in many hits is not measured again for each of them."""
        k = (name, tuple(box), flip)
        if k not in known: known[k] = sift(crop(name, box), flip)
        return known[k]
    res = []
    for h in hits:
        a, b = crop(h['a'], h['box_a']), crop(h['b'], h['box_b']); t = dict(h)
        ba, bb = h['box_a'], h['box_b']
        inter = h['a'] == h['b'] and not (ba[2] <= bb[0] or bb[2] <= ba[0] or ba[3] <= bb[1] or bb[3] <= ba[1])
        if max(flatness(a), flatness(b)) > FLAT_SHARE: t['type'] = 'flat'
        elif inter: t['type'] = 'overlap'
        else:
            fl = bool(h.get('flip', False)); m = measure(a, b, fl, (points(h['a'], ba, False), points(h['b'], bb, fl)))
            if m is None: t['type'] = 'nofit'
            else:
                t.update(m)
                t['type'] = 'different' if m['zncc'] < DIFFERENT_ZNCC else ('channel' if m['min_channel'] < CHANNEL_MIN else 'same')
        res.append(t)
    json.dump(res, open(os.path.join(out, 'triage.json'), 'w'), indent=1)
    from collections import Counter
    print(os.path.basename(os.path.normpath(src)) or src, len(res), 'hits:', dict(Counter(t['type'] for t in res)))
    same = [t for t in res if t['type'] == 'same']
    for k in range(0, len(same), 12):
        rows = []
        for t in same[k:k+12]:
            a, b = crop(t['a'], t['box_a']), crop(t['b'], t['box_b'])
            s = min(4, 260 / max(a.shape[0], b.shape[0]))
            a2, b2 = [cv2.resize(x, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC) for x in (a, b)]
            row = np.full((282, 960, 3), 255, np.uint8)
            row[20:20+a2.shape[0], :min(470, a2.shape[1])] = a2[:262, :470]; row[20:20+b2.shape[0], 480:480+min(470, b2.shape[1])] = b2[:262, :470]
            cv2.putText(row, f"{t['pic']} {t['a']}{t['box_a'][:2]} | {t['b']}{t['box_b'][:2]} inl {t['inliers']} sc {t['scale']} rot {t['angle']} z {t['zncc']} ch {t['min_channel']} ov {t['overlap_share']}", (3, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
            rows.append(row)
        while len(rows) % 2: rows.append(np.full((282, 960, 3), 255, np.uint8))
        sheet = np.vstack([np.hstack(rows[i:i+2]) for i in range(0, len(rows), 2)])
        cv2.imwrite(os.path.join(out, f'same_{k//12:02d}.jpg'), sheet)
    for t in same: print(f"  same: {t['pic']} {t['a']}{t['box_a']} | {t['b']}{t['box_b']} inl {t['inliers']} z {t['zncc']} ch {t['min_channel']} sc {t['scale']} rot {t['angle']}")
