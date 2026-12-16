"""Synthetic check for the x/y stretch refit in triage.py (issue #24). No network, no real papers.
Builds one "figure" with a textured panel, a copy of it stretched 1.07 in x and 1.18 in y, and two unrelated panels.
Expects: the copy pair is found and refitted with separate stretch over at least 90% of the panel, with the
x/y ratio within 0.01 of 1.07/1.18; no pair of unrelated panels is sorted as "same".
run: python tests/test_affine_refit.py"""
import os, sys, json, subprocess, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', 'scripts')
sys.path.insert(0, HERE); from test_synthetic import texture

SX, SY = 1.07, 1.18

def main():
    d = tempfile.mkdtemp(); src = os.path.join(d, 'in'); os.makedirs(src)
    fig = np.full((640, 640, 3), 255, np.uint8)
    p1 = texture(11); w, h = round(220 * SX), round(220 * SY)
    copy = cv2.resize(p1, (w, h), interpolation=cv2.INTER_CUBIC)
    fig[30:250, 30:250] = p1; fig[330:330 + h, 330:330 + w] = copy
    fig[30:250, 340:560] = texture(12); fig[350:570, 30:250] = texture(13)
    cv2.imwrite(os.path.join(src, 'fig1.png'), fig)
    run = lambda *a: subprocess.run([sys.executable, *a], check=True, capture_output=True, text=True)
    run(os.path.join(S, 'panelscan.py'), src, os.path.join(d, 'ps'), '10', '--exhaustive')
    run(os.path.join(S, 'triage.py'), src, os.path.join(d, 'ps', 'hits.json'), os.path.join(d, 'tr'))
    res = json.load(open(os.path.join(d, 'tr', 'triage.json')))
    near = lambda b, x, y: abs(b[0] - x) < 8 and abs(b[1] - y) < 8
    is_pair = lambda t: (any(near(t[k], 30, 30) for k in ('box_a', 'box_b'))
                         and any(near(t[k], 330, 330) for k in ('box_a', 'box_b')))
    pair = [t for t in res if is_pair(t)]
    assert pair, f'copy pair not found: {[(t["box_a"], t["box_b"], t["type"]) for t in res]}'
    t = max(pair, key=lambda t: t.get('refit_inliers', 0))
    assert t.get('fit') == 'affine', t
    want = SX / SY if near(t['box_a'], 30, 30) else SY / SX   # direction depends on which panel is a
    assert abs(t['stretch_ratio'] - want) < 0.01, (t['stretch_ratio'], want, t)
    assert t['overlap_share'] >= 0.9, t
    assert t['refit_inliers'] >= t['partial_inliers'], t
    assert t['type'] == 'same', t
    others = [x for x in res if not is_pair(x) and x['type'] == 'same']
    assert not others, f'unrelated panels sorted as same: {others}'
    print('ok: stretched copy refitted, ratio', t['stretch_ratio'], 'overlap', t['overlap_share'],
          'points', t['partial_inliers'], '->', t['refit_inliers'])

if __name__ == '__main__': main()
