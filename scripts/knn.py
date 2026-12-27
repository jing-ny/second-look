"""Ratio-test matches between two sets of SIFT descriptors, faster than OpenCV's matcher and with the same result.

good(a, b) gives the same matches, in the same order, with the same distances, as
    [m[0] for m in cv2.BFMatcher().knnMatch(a, b, k=2) if len(m) == 2 and m[0].distance < ratio * m[1].distance]
SIFT descriptors are whole numbers from 0 to 255, so their squared distances are whole numbers small enough to be exact in
float32, and one matrix product gives all of them at once. tests/test_knn.py compares the two."""
from collections import namedtuple
import numpy as np
Match = namedtuple('Match', 'queryIdx trainIdx distance')

def good(a, b, ratio=0.75):
    if len(b) < 2 or not len(a): return []
    a, b = np.asarray(a, np.float32), np.asarray(b, np.float32)
    d = a @ b.T; d *= -2; d += (a * a).sum(1)[:, None]; d += (b * b).sum(1)[None]          # squared distances
    r = np.arange(len(a)); i = d.argmin(1); d1 = np.sqrt(d[r, i]).astype(float)            # nearest
    d[r, i] = np.inf; d2 = np.sqrt(d.min(1)).astype(float)                                 # second nearest
    return [Match(int(q), int(i[q]), float(d1[q])) for q in np.flatnonzero(d1 < ratio * d2)]
