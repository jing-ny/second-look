"""One large panel must not use up the memory (issue #46), and its copies must still be found. No network, no real papers.
A 2400 x 2200 px panel would be 47 megapixels after enlarging 3x, which needs about 11 GB. A piece of it, turned and made
smaller, sits in a second figure.
run: python tests/test_enlarge.py"""
import json, os, sys, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', 'scripts'); sys.path.insert(0, S)
from enlarge import enlarge, factor, UP, MAX_SIFT_MP
LIMIT_GB = 3.0

def texture(w, h, seed=0):
    r = np.random.default_rng(seed); g = np.zeros((h, w), np.float32)
    for s in (8, 20, 60): g += cv2.resize(r.normal(0, 1, (h // s + 2, w // s + 2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    return cv2.cvtColor(cv2.normalize(g, None, 10, 215, cv2.NORM_MINMAX).astype(np.uint8), cv2.COLOR_GRAY2BGR)

def page(*ims):
    H = max(i.shape[0] for i in ims) + 80; f = np.full((H, 40 + sum(i.shape[1] + 40 for i in ims), 3), 255, np.uint8); x = 40
    for i in ims: f[40:40 + i.shape[0], x:x + i.shape[1]] = i; x += i.shape[1] + 40
    return f

def peak(*cmd):
    """Run a script and return its peak memory in GB."""
    pid = os.spawnv(os.P_NOWAIT, sys.executable, [sys.executable, '-I', *cmd]); _, st, use = os.wait4(pid, 0)
    assert st == 0, (cmd[0], st)
    return use.ru_maxrss / (2 ** 30 if sys.platform == 'darwin' else 2 ** 20)

def main():
    small = np.arange(300 * 200, dtype=np.uint32).reshape(200, 300).astype(np.uint8); e, f = enlarge(small)
    assert f == UP == 3 and np.array_equal(e, cv2.resize(small, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC))   # as before
    for w, h in ((943, 943), (2400, 2200), (5000, 200), (4000, 3500)):
        e, f = enlarge(np.zeros((h, w), np.uint8)); assert f == factor(w, h) <= UP and e.size <= MAX_SIFT_MP * 1.002e6, (w, h, f, e.shape)
    with tempfile.TemporaryDirectory() as d:
        big = texture(2400, 2200); piece = cv2.rotate(cv2.resize(big[700:1500, 900:1700], None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA), cv2.ROTATE_90_CLOCKWISE)
        os.makedirs(d + '/in'); cv2.imwrite(d + '/in/fig1.png', page(big)); cv2.imwrite(d + '/in/fig2.png', page(piece, texture(400, 400, 5)))
        a = peak(S + '/panelscan.py', d + '/in', d + '/ps', '10'); b = peak(S + '/triage.py', d + '/in', d + '/ps/hits.json', d + '/tr')
        t = json.load(open(d + '/tr/triage.json')); hit = [h for h in t if h['a'] != h['b']]
        assert len(hit) == 1 and hit[0]['type'] == 'same' and abs(hit[0]['scale'] - 0.5) < 0.01 and abs(abs(hit[0]['angle']) - 90) < 0.5, t
        assert max(a, b) < LIMIT_GB, f'panelscan.py {a:.1f} GB, triage.py {b:.1f} GB'
    print(f'ok: small panels enlarged 3x as before; copy inside a 2400 x 2200 px panel found ({hit[0]["inliers"]} points), peak {a:.1f} and {b:.1f} GB')

if __name__ == '__main__': main()
