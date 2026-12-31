"""Synthetic check for the strip pass. No network, no real papers.
Draws a blot with five band rows on a speckled background. Row 4 is row 2 rescaled by 1.10.
Expects the copy pair to be the top pair and the only one that stands out, at about scale 1.10.
run: python tests/test_strips.py"""
import os, sys, json, subprocess, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', 'scripts')

def band_row(r, n_lanes=6, w=300, h=44):
    row = np.full((h, w), 225, np.float32)
    lane = w // n_lanes
    for k in range(n_lanes):
        cx = k * lane + lane // 2; bw = int(r.integers(26, 38)); bh = int(r.integers(14, 20)); dark = float(r.uniform(130, 190))
        yy, xx = np.mgrid[0:h, 0:w]
        blob = np.exp(-(((xx - cx) / (bw / 2)) ** 4 + ((yy - h / 2 - r.normal(0, 1)) / (bh / 2)) ** 2))
        row -= dark * blob
    row += cv2.GaussianBlur(r.normal(0, 10, (h, w)).astype(np.float32), (0, 0), 1.0)
    return np.clip(row, 0, 255).astype(np.uint8)

def run(fig):
    d = tempfile.mkdtemp(); cv2.imwrite(os.path.join(d, 'fig1.png'), fig)
    out = os.path.join(d, 'strips.json')
    subprocess.run([sys.executable, os.path.join(S, 'stripscan.py'), d, out], check=True, capture_output=True, text=True)
    return json.load(open(out))

def draw(rows):
    fig = np.full((420, 420), 255, np.uint8); y = 20
    for im in rows:
        fig[y:y + im.shape[0], 40:40 + im.shape[1]] = im; y += im.shape[0] + 30
    return fig

def text_page():
    """A rendered page: the same label row, lane bars and a rule printed three times. Nothing here is a band."""
    pg = np.full((520, 900), 255, np.uint8)
    for i in range(3):
        y = 40 + i * 150
        cv2.putText(pg, 'pERK GAPDH WWMM', (20, y), cv2.FONT_HERSHEY_SIMPLEX, 1.1, 0, 5, cv2.LINE_AA)
        for k in range(6): cv2.rectangle(pg, (30 + k * 60, y + 30), (62 + k * 60, y + 38), 0, -1)
        cv2.line(pg, (30, y + 60), (400, y + 60), 0, 7)
    return pg

def main():
    txt = run(text_page())
    assert not any(p['stands_out'] for p in txt['pairs']), f"rendered text flagged: {[p for p in txt['pairs'] if p['stands_out']][:2]}"
    r = np.random.default_rng(11)
    clean = run(draw([band_row(r) for _ in range(5)]))
    assert not any(p['stands_out'] for p in clean['pairs']), 'a blot with no copy should flag nothing'
    r = np.random.default_rng(7)
    rows = [band_row(r) for _ in range(5)]
    copy = cv2.resize(rows[1], None, fx=1.10, fy=1.10, interpolation=cv2.INTER_CUBIC)
    res = run(draw([copy if i == 3 else row for i, row in enumerate(rows)]))
    assert len(res['strips']) == 5, f"expected 5 strips, got {len(res['strips'])}"
    top = res['pairs'][0]; ys = sorted([top['box_a'][1], top['box_b'][1]])
    assert 80 < ys[0] < 130 and 230 < ys[1] < 280, f'top pair is not rows 2 and 4: {top}'
    flagged = [p for p in res['pairs'] if p['stands_out']]
    assert len(flagged) >= 1 and all(sorted([p['box_a'][1], p['box_b'][1]]) == ys for p in flagged), flagged
    assert abs(top['scale'] - 1.10) < 0.05 or abs(top['scale'] - 1 / 1.10) < 0.05, top
    print('ok: rendered labels flag nothing (%d strips); clean blot flags nothing;' % len(txt['strips']), 'copied strip found, hp', top['hp'], 'scale', top['scale'], 'baseline', top['baseline'])

if __name__ == '__main__': main()
