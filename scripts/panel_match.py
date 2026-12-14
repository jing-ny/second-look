"""Compare small figure panels for reuse of one image region.

Two independent tests per pair (A, B):
 1. SIFT + RANSAC similarity fit (rotation, scale, shift; A also mirrored).
 2. Exhaustive template search: a window of B is searched in A at
    0/90/180/270 degrees, mirrored or not, over a range of scales.
    Score = ZNCC (zero-normalised cross-correlation), 1.0 = identical.

usage: panel_match.py <panels.json> <outdir>
panels.json: {"name": ["image path", x0, y0, x1, y1], ...}
"""
import sys, json, itertools, os
import numpy as np, cv2

UP = 3  # upsampling for SIFT only

def load(spec):
    p, x0, y0, x1, y1 = spec
    return cv2.imread(p)[y0:y1, x0:x1]

def gray(im):
    return cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)

def sift_fit(a, b):
    """Best similarity fit A->B. Returns dict or None."""
    sift = cv2.SIFT_create(nfeatures=6000, contrastThreshold=0.01, edgeThreshold=15)
    best = None
    B = cv2.resize(gray(b), None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
    kb, db = sift.detectAndCompute(B, None)
    for flip in (False, True):
        A = gray(a)
        if flip:
            A = cv2.flip(A, 1)
        A = cv2.resize(A, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
        ka, da = sift.detectAndCompute(A, None)
        if da is None or db is None or len(ka) < 8 or len(kb) < 8:
            continue
        m = cv2.BFMatcher().knnMatch(da, db, k=2)
        good, used = [], set()
        for x in sorted((x for x in m if len(x) == 2 and x[0].distance < 0.75 * x[1].distance),
                        key=lambda x: x[0].distance):
            if x[0].trainIdx in used:
                continue
            used.add(x[0].trainIdx); good.append(x[0])
        if len(good) < 4:
            continue
        pa = np.float32([ka[g.queryIdx].pt for g in good])
        pb = np.float32([kb[g.trainIdx].pt for g in good])
        M, inl = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=4.0 * UP / 2)
        if M is None:
            continue
        n = int(inl.sum())
        if best is None or n > best["inliers"]:
            sc = float(np.hypot(M[0, 0], M[1, 0])); ang = float(np.degrees(np.arctan2(M[1, 0], M[0, 0])))
            best = dict(inliers=n, matches=len(good), scale=sc, angle=ang, flip=flip,
                        pts_b=(pb[inl.ravel() == 1] / UP).tolist())
    return best

def variants(a):
    g = gray(a)
    for flip in (False, True):
        f = cv2.flip(g, 1) if flip else g
        for k in range(4):
            yield flip, k * 90, np.rot90(f, k).copy()

def template_search(a, b, box, scales=np.arange(0.70, 1.61, 0.05)):
    """Search window `box` of B (x0,y0,x1,y1) in A. Returns best ZNCC and settings."""
    x0, y0, x1, y1 = box
    t = gray(b)[y0:y1, x0:x1]
    best = dict(zncc=-1)
    for flip, rot, A in variants(a):
        for s in scales:
            # B window resized so that A stays untouched: s = size(B feature)/size(A feature)
            tt = cv2.resize(t, None, fx=1 / s, fy=1 / s, interpolation=cv2.INTER_AREA if s > 1 else cv2.INTER_CUBIC)
            if tt.shape[0] > A.shape[0] or tt.shape[1] > A.shape[1] or min(tt.shape) < 12:
                continue
            r = cv2.matchTemplate(A, tt, cv2.TM_CCOEFF_NORMED)
            _, v, _, loc = cv2.minMaxLoc(r)
            if v > best["zncc"]:
                best = dict(zncc=float(v), flip=flip, rot=rot, scale=float(s), loc=loc, tshape=tt.shape, A=A, tt=tt)
    return best

if __name__ == "__main__":
    spec = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    P = {k: load(v) for k, v in spec.items()}
    rows = []
    for na, nb in itertools.permutations(P, 2):
        a, b = P[na], P[nb]
        h, w = b.shape[:2]
        # central window of B: half the width, a third of the height
        box = (w // 4, h // 3, w - w // 4, h - h // 3)
        ts = template_search(a, b, box)
        sf = sift_fit(a, b) if na < nb else None
        rows.append(dict(a=na, b=nb, zncc_centre=round(ts["zncc"], 3), rot=ts.get("rot"), flip=ts.get("flip"),
                         scale=ts.get("scale"),
                         sift_inliers=sf["inliers"] if sf else None,
                         sift_scale=round(sf["scale"], 2) if sf else None,
                         sift_angle=round(sf["angle"], 1) if sf else None,
                         sift_flip=sf["flip"] if sf else None))
    rows.sort(key=lambda r: -r["zncc_centre"])
    json.dump(rows, open(os.path.join(out, "pairs.json"), "w"), indent=1)
    print(f"{'A (searched in)':28}{'B (centre window)':28} ZNCC  rot flip scale | SIFT inl scale angle flip")
    for r in rows:
        print(f"{r['a']:28}{r['b']:28} {r['zncc_centre']:.3f} {r['rot']:>4} {str(r['flip'])[0]:>3} {r['scale']:.2f}  | "
              f"{r['sift_inliers']} {r['sift_scale']} {r['sift_angle']} {r['sift_flip']}")
