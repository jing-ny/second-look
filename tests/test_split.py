"""Cutting touching panels (scripts/split_panels.py). No network, no real papers.
1. A 2x3 grid of textured panels with 0, 1 and 3 px separators (dark and light) is cut into its 6 panels.
2. Single textured panels are left whole.
3. A rotated copy of one grid panel, placed elsewhere in the figure, is reported by panelscan with the
   sub-panel box; with SECOND_LOOK_SPLIT=0 the same hit names the whole block, as before.
run: python tests/test_split.py"""
import os, sys, json, subprocess, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', 'scripts'); sys.path.insert(0, S)
from split_panels import split
N = 200

def texture(seed, n=N):
    """Blobs on a grey background of random level, filling the panel up to its edges."""
    r = np.random.default_rng(seed); im = np.full((n, n, 3), int(r.integers(120, 210)), np.uint8)
    for _ in range(n * n // 160):
        c = tuple(int(v) for v in r.integers(30, 235, 3)); p = tuple(int(v) for v in r.integers(-12, n + 12, 2))
        cv2.circle(im, p, int(r.integers(3, 14)), c, -1)
    return np.clip(cv2.GaussianBlur(im, (0, 0), 1.2) + r.normal(0, 4, im.shape), 0, 255).astype(np.uint8)

def grid(sep, val, seed=20):
    """2 rows x 3 columns, `sep` px separators of grey level `val`. Returns image and true panel boxes."""
    im = np.full((2 * N + sep, 3 * N + 2 * sep, 3), val, np.uint8); boxes = []
    for i in range(6):
        y, x = (i // 3) * (N + sep), (i % 3) * (N + sep)
        im[y:y + N, x:x + N] = texture(seed + i); boxes.append((x, y, x + N, y + N))
    return im, boxes

def near(a, b, tol=3): return all(abs(u - v) <= tol for u, v in zip(a, b))

def main():
    for sep, val in [(0, 0), (1, 255), (1, 0), (3, 255), (3, 0)]:
        im, truth = grid(sep, val); g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
        got = split(g, (0, 0, g.shape[1], g.shape[0]))
        assert len(got) == 6 and all(any(near(b, t) for b in got) for t in truth), (sep, val, got)
        print(f'ok: {sep} px separator (grey {val}) -> 6 panels')
    for seed in range(100, 110):
        g = cv2.cvtColor(texture(seed, 300), cv2.COLOR_BGR2GRAY)
        assert split(g, (0, 0, 300, 300)) == [(0, 0, 300, 300)], seed
    print('ok: 10 single panels left whole')

    d = tempfile.mkdtemp(); src = os.path.join(d, 'in'); os.makedirs(src)
    gr, truth = grid(0, 0); fig = np.full((560, 980, 3), 255, np.uint8)
    fig[40:40 + gr.shape[0], 40:40 + gr.shape[1]] = gr
    fig[140:140 + N, 720:720 + N] = cv2.rotate(gr[N:2 * N, N:2 * N], cv2.ROTATE_90_CLOCKWISE)  # copy of row 2, column 2
    cv2.imwrite(os.path.join(src, 'fig1.png'), fig)
    want = (40 + N, 40 + N, 40 + 2 * N, 40 + 2 * N)
    for on in ('1', '0'):
        out = os.path.join(d, 'scan' + on)
        subprocess.run([sys.executable, os.path.join(S, 'panelscan.py'), src, out, '10'], check=True, capture_output=True, text=True,
                       env=dict(os.environ, SECOND_LOOK_SPLIT=on))
        hits = [h for h in json.load(open(os.path.join(out, 'hits.json'))) if 700 <= max(h['box_a'][0], h['box_b'][0]) < 730]
        assert hits, f'copy not found (split {on})'
        h = hits[0]; box = min((h['box_a'], h['box_b']), key=lambda b: b[0])
        if on == '1':
            assert len(hits) == 1 and near(box, want), (box, want)
            print(f'ok: copy reported with sub-panel box {box}, {h["inliers"]} points, rotation {h["angle"]}')
        else:
            assert near(box, (40, 40, 40 + 3 * N, 40 + 2 * N)), box
            print(f'ok: SECOND_LOOK_SPLIT=0 reports the whole block {box}, as before')

if __name__ == '__main__': main()
