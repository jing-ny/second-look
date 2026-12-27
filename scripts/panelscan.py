"""Second, more sensitive pass: cut each figure into its picture panels, then
compare every panel with every other panel (rotation, scale, shift, mirror).

Panels are found automatically as connected textured, non-white areas.
Each panel is enlarged 3x before SIFT, so panels under 100 px still give
hundreds of keypoints; a large panel is enlarged less, to bound the memory
(enlarge.py). Charts and text mostly drop out because they are
mostly white.

usage: panelscan.py <dir with png> <outdir> [min_inliers=10] [--exhaustive]
--exhaustive fits every panel pair; by default only pairs proposed by candidates.py are fitted.
"""
import sys, os, json, glob, itertools
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from split_panels import split  # SECOND_LOOK_SPLIT=0: off

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import candidates
from enlarge import enlarge
EXH = "--exhaustive" in sys.argv; sys.argv = [a for a in sys.argv if a != "--exhaustive"]
MIN = int(sys.argv[3]) if len(sys.argv) > 3 else 10

def panels(im):
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    nonwhite = cv2.boxFilter((g < 240).astype(np.float32), -1, (9, 9)) > 0.75
    m = cv2.morphologyEx(nonwhite.astype(np.uint8), cv2.MORPH_OPEN, np.ones((15, 15), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    out = []
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if w >= 40 and h >= 40 and a > 0.6 * w * h:
            out += split(g, (int(x), int(y), int(x + w), int(y + h)))   # touching panels cut apart (split_panels.py)
    return out

def feats(c, flip):
    g = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY)
    if flip: g = cv2.flip(g, 1)
    g, up = enlarge(g)
    k, d = cv2.SIFT_create(nfeatures=4000, contrastThreshold=0.01, edgeThreshold=15).detectAndCompute(g, None)
    return (np.float32([x.pt for x in k]) / up if k else np.zeros((0, 2), np.float32)), d if d is None else d.astype(np.uint8)  # whole numbers 0-255, kept as bytes

if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
    P = []
    for f in sorted(glob.glob(os.path.join(src, "*.png"))):
        im = cv2.imread(f)
        for b in panels(im):
            c = im[b[1]:b[3], b[0]:b[2]]
            P.append(dict(fig=os.path.basename(f), box=b, im=c, f=feats(c, False), ff=feats(c, True)))
        print(os.path.basename(f), sum(p["fig"] == os.path.basename(f) for p in P), "panels", flush=True)
    bf = cv2.BFMatcher(); hits = []
    for i, j in itertools.combinations(range(len(P)), 2) if EXH else candidates.pairs(P):
        a, b = P[i], P[j]
        (pa, da) = a["f"]
        if da is not None: da = da.astype(np.float32)          # the matcher is several times slower on bytes
        for flip in (False, True):
            pb, db = b["ff"] if flip else b["f"]
            if da is None or db is None or len(pa) < MIN or len(pb) < MIN: continue
            good = {}; db = db.astype(np.float32)
            for m in bf.knnMatch(da, db, k=2):
                if len(m) == 2 and m[0].distance < 0.75 * m[1].distance:
                    if m[0].trainIdx not in good or m[0].distance < good[m[0].trainIdx].distance: good[m[0].trainIdx] = m[0]
            if len(good) < MIN: continue
            A = np.float32([pa[m.queryIdx] for m in good.values()]); B = np.float32([pb[m.trainIdx] for m in good.values()])
            M, inl = cv2.estimateAffinePartial2D(A, B, method=cv2.RANSAC, ransacReprojThreshold=1.5, maxIters=5000)
            if M is None or inl.sum() < MIN: continue
            inl = inl.ravel() == 1; sc = float(np.hypot(M[0, 0], M[1, 0]))
            ext = min(np.ptp(A[inl], 0).min(), np.ptp(B[inl], 0).min())
            if not 0.3 < sc < 3.3 or ext < 12: continue
            hits.append(dict(a=a["fig"], box_a=a["box"], b=b["fig"], box_b=b["box"], inliers=int(inl.sum()), scale=round(sc, 3),
                             angle=round(float(np.degrees(np.arctan2(M[1, 0], M[0, 0]))), 1), flip=flip, i=i, j=j))
    hits.sort(key=lambda h: -h["inliers"])
    for n, h in enumerate(hits):
        a, b = P[h["i"]]["im"], P[h["j"]]["im"]
        s = 300 / max(a.shape[0], b.shape[0]); s = min(s, 4)
        a2, b2 = [cv2.resize(x, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC) for x in (a, b)]
        H = max(a2.shape[0], b2.shape[0])
        pad = lambda c: cv2.copyMakeBorder(c, 0, H - c.shape[0], 0, 10, cv2.BORDER_CONSTANT, value=(255, 255, 255))
        h["pic"] = f"p{n:03d}.png"; cv2.imwrite(os.path.join(out, h["pic"]), np.hstack([pad(a2), pad(b2)]))
        print(f"{n:03d} {h['a']:9}{h['box_a']} {h['b']:9}{h['box_b']} inl {h['inliers']:4} sc {h['scale']:.2f} ang {h['angle']:7.1f} flip {str(h['flip'])[0]}")
        del h["i"], h["j"]
    json.dump(hits, open(os.path.join(out, "hits.json"), "w"), indent=1)
    print(len(P), "panels,", len(hits), "hits")
