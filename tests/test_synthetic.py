"""End-to-end check on synthetic pictures. No network, no real papers.
Builds one "figure" with four textured panels: P1, a rotated and rescaled copy of P1, and two unrelated panels.
Expects the scan to report the copy pair in tier 1 and nothing else there.
run: python tests/test_synthetic.py"""
import os, sys, json, subprocess, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', 'scripts')

def texture(seed, n=220):
    r = np.random.default_rng(seed); im = np.full((n, n, 3), 205, np.uint8)
    for _ in range(140):
        c = tuple(int(v) for v in r.integers(40, 230, 3)); p = tuple(int(v) for v in r.integers(0, n, 2))
        cv2.circle(im, p, int(r.integers(3, 14)), c, -1)
    im = cv2.GaussianBlur(im, (0, 0), 1.2)
    return np.clip(im + r.normal(0, 4, im.shape), 0, 255).astype(np.uint8)

def main():
    d = tempfile.mkdtemp(); paper = os.path.join(d, 'work', 'SYNTH'); src = os.path.join(paper, 'in'); os.makedirs(src)
    fig = np.full((620, 620, 3), 255, np.uint8)
    p1 = texture(1); copy = cv2.resize(cv2.rotate(p1, cv2.ROTATE_90_CLOCKWISE), (260, 260), interpolation=cv2.INTER_CUBIC)
    fig[40:260, 40:260] = p1; fig[320:580, 320:580] = copy
    fig[40:260, 340:560] = texture(2); fig[340:560, 40:260] = texture(3)
    cv2.imwrite(os.path.join(src, 'fig1.png'), fig)
    run = lambda *a: subprocess.run([sys.executable, *a], check=True, capture_output=True, text=True)
    run(os.path.join(S, 'panelscan.py'), src, os.path.join(paper, 'panelscan'), '10')
    run(os.path.join(S, 'triage.py'), src, os.path.join(paper, 'panelscan', 'hits.json'), os.path.join(paper, 'triage'))
    run(os.path.join(S, 'tiers.py'), os.path.join(d, 'work'), os.path.join(d, 't'), 'SYNTH')
    t1 = json.load(open(os.path.join(d, 't.json')))['tier1']
    assert len(t1) == 1, f'expected 1 tier-1 pair, got {len(t1)}'
    t = t1[0]; boxes = sorted([tuple(t['box_a'][:2]), tuple(t['box_b'][:2])])
    assert abs(boxes[0][0] - 40) < 8 and abs(boxes[1][0] - 320) < 8, boxes
    assert t['moved'] and abs(abs(t['angle']) - 90) < 2 and abs(max(t['scale'], 1 / t['scale']) - 260 / 220) < 0.05, t
    print('ok: copy pair found, rotation', t['angle'], 'scale', t['scale'], 'points', t['inliers'])

if __name__ == '__main__': main()
