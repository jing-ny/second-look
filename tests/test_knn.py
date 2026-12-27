"""knn.good gives exactly the matches of OpenCV's brute-force matcher with the ratio test. No network, no real papers.
run: python tests/test_knn.py"""
import os, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'scripts')]
import knn, triage
from test_synthetic import texture

def reference(a, b, ratio):
    ms = cv2.BFMatcher().knnMatch(a.astype(np.float32), b.astype(np.float32), k=2)
    return [(m[0].queryIdx, m[0].trainIdx, m[0].distance) for m in ms if len(m) == 2 and m[0].distance < ratio * m[1].distance]

def same(a, b, ratio=0.75):
    want = reference(a, b, ratio); got = [tuple(m) for m in knn.good(a, b, ratio)]
    assert got == want, (len(got), len(want), [x for x in zip(got, want) if x[0] != x[1]][:3])
    return len(want)

def main():
    r = np.random.default_rng(0); n = 0
    a = r.integers(0, 256, (400, 128)).astype(np.uint8)                                   # the largest distances there can be
    b = np.clip(a[::-1] + r.normal(0, 25, a.shape), 0, 255).astype(np.uint8)
    n += same(a, b); n += same(a, np.vstack([b, b[:50]]))                                   # equal distances: never a match
    same(a, a); same(a[:1], b); same(a, b[:2]); same(a, np.where(r.random(a.shape) < .5, 0, 255).astype(np.uint8), 1.0)
    assert knn.good(a, b[:1]) == [] and knn.good(a[:0], b) == []
    im = texture(1); (_, da), (_, dm) = triage.sift(im), triage.sift(cv2.resize(im, None, fx=0.8, fy=0.8), True)
    (_, dt) = triage.sift(cv2.rotate(im, cv2.ROTATE_90_CLOCKWISE))
    k = same(da, dt); same(da, dm); assert k > 50, k
    one, two = triage.fit(im, cv2.rotate(im, cv2.ROTATE_90_CLOCKWISE), False), None
    two = triage.fit(im, cv2.rotate(im, cv2.ROTATE_90_CLOCKWISE), False, (triage.sift(im), triage.sift(cv2.rotate(im, cv2.ROTATE_90_CLOCKWISE))))
    assert one['n'] == two['n'] and np.array_equal(one['M'], two['M']), 'points found beforehand change nothing'
    print(f'ok: the same matches, order and distances as OpenCV on made-up descriptors ({n} matches) and on a turned picture ({k})')

if __name__ == '__main__': main()
