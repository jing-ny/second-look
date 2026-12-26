"""Fit the first panel onto the second (SIFT + RANSAC similarity), then measure and draw the overlap.

usage: overlay.py <panels.json> <first name> <second name> <out.png> [red|blue|orange|purple]
The matching region has the same colour in both panels (default red). When one
report shows several pairs, give each pair its own colour.
Prints: transform, overlap as a share of each panel, ZNCC and mean absolute
difference over the overlap, and the correlation in each colour channel.
The picture and the printed lines say "first" and "second", not A and B, which figures print on their own panels.
"""
import sys, json
import numpy as np, cv2
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from panel_match import load, gray, UP

COLOURS = {"red": (0, 0, 255), "blue": (255, 0, 0), "orange": (0, 140, 255), "purple": (160, 0, 160)}  # BGR
colour = sys.argv[5] if len(sys.argv) > 5 else "red"
if colour not in COLOURS: sys.exit(f"unknown colour {colour!r}; choose from: {', '.join(COLOURS)}")
spec = json.load(open(sys.argv[1])); na, nb, out = sys.argv[2:5]
a, b = load(spec[na]), load(spec[nb])
sift = cv2.SIFT_create(nfeatures=6000, contrastThreshold=0.01, edgeThreshold=15)
A = cv2.resize(gray(a), None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
B = cv2.resize(gray(b), None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC)
ka, da = sift.detectAndCompute(A, None); kb, db = sift.detectAndCompute(B, None)
m = [x[0] for x in cv2.BFMatcher().knnMatch(da, db, k=2) if x[0].distance < 0.75 * x[1].distance]
pa = np.float32([ka[g.queryIdx].pt for g in m]) / UP; pb = np.float32([kb[g.trainIdx].pt for g in m]) / UP
M, inl = cv2.estimateAffinePartial2D(pa, pb, method=cv2.RANSAC, ransacReprojThreshold=1.5)
sc = np.hypot(M[0, 0], M[1, 0]); ang = np.degrees(np.arctan2(M[1, 0], M[0, 0]))
print(f"matches {len(m)}, inliers {int(inl.sum())}, scale first to second {sc:.3f}, rotation {ang:.1f} deg")

h, w = b.shape[:2]
warped = cv2.warpAffine(a, M, (w, h), flags=cv2.INTER_CUBIC)
mask = cv2.warpAffine(np.full(a.shape[:2], 255, np.uint8), M, (w, h), flags=cv2.INTER_NEAREST) > 0
mask = cv2.erode(mask.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
ga, gb = gray(warped).astype(float), gray(b).astype(float)
x, y = ga[mask], gb[mask]
z = float(((x - x.mean()) * (y - y.mean())).mean() / (x.std() * y.std()))
print(f"overlap: {mask.mean()*100:.0f}% of the second panel, {mask.sum()/(sc*sc)/(a.shape[0]*a.shape[1])*100:.0f}% of the first")
print(f"ZNCC over the whole overlap {z:.3f}; mean abs grey difference {np.abs(x-y).mean():.1f} (0-255)")
# per-channel colour correlation
for i, c in enumerate("BGR"):
    u, v = warped[..., i][mask].astype(float), b[..., i][mask].astype(float)
    print(f"  channel {c}: r = {np.corrcoef(u, v)[0,1]:.3f}")

# figure: first panel with overlap outline | first warped (overlap only) | second with outline | abs difference
S = 5
def big(im): return cv2.resize(im, None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC)
cnt, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
Mi = cv2.invertAffineTransform(M)
pa_out = big(a.copy()); pb_out = big(b.copy())
cb = (cnt[0].astype(np.float32).reshape(-1, 2))
ca = (cb @ Mi[:, :2].T + Mi[:, 2])
cv2.polylines(pb_out, [(cb * S).astype(np.int32)], True, COLOURS[colour], 2)
cv2.polylines(pa_out, [(ca * S).astype(np.int32)], True, COLOURS[colour], 2)
wv = warped.copy(); wv[~mask] = 255
diff = np.full_like(b, 255); d = np.abs(ga - gb).clip(0, 255).astype(np.uint8)
diff[mask] = cv2.cvtColor(255 - d, cv2.COLOR_GRAY2BGR)[mask]
H = max(pa_out.shape[0], pb_out.shape[0]) + 60
def pad(im, title):
    c = np.full((H, im.shape[1] + 30, 3), 255, np.uint8); c[50:50 + im.shape[0], 15:15 + im.shape[1]] = im
    cv2.putText(c, title, (15, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1, cv2.LINE_AA); return c
cv2.imwrite(out, np.hstack([pad(pa_out, "first: " + na), pad(big(wv), "first fitted onto second"),
                            pad(pb_out, "second: " + nb), pad(big(diff), "difference (white = same)")]))
