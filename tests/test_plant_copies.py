"""plant_copies.py on a made-up figure. No network, no real papers.
One textured panel and a white chart-like box: the panel is drawn, the box is not; an untouched copy and a copy turned
90 degrees are both found; a wrong kind and a folder with no photograph are refused with a plain message.
run: python tests/test_plant_copies.py"""
import os, sys, json, subprocess, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', 'scripts'); sys.path.insert(0, HERE)
from test_synthetic import texture

def run(*a): return subprocess.run([sys.executable, os.path.join(S, 'plant_copies.py'), *a], capture_output=True, text=True)

def main():
    d = tempfile.mkdtemp(); src = os.path.join(d, 'figs'); os.makedirs(src)
    fig = np.full((620, 620, 3), 255, np.uint8); fig[40:260, 40:260] = texture(1)
    fig[340:560, 340:560] = 230; cv2.rectangle(fig, (340, 340), (559, 559), (0, 0, 0), 2)        # a bar of a chart: flat
    cv2.imwrite(os.path.join(src, 'fig1.png'), fig)
    r = run(src, os.path.join(d, 'out'), '--panels', '5', '--kinds', 'copy,rot90', '--jobs', '2')
    assert r.returncode == 0, r.stderr[-400:]
    p = json.load(open(os.path.join(d, 'out', 'planted.json')))
    assert p['panels'] == 1 and p['by_type'] == {'photo': 1}, p['by_type']
    for k in ('copy', 'rot90'):
        assert p['table']['photo'][k] == dict(planted=1, found=1, lost={}), (k, p['table'])
    assert not any('fig1' in json.dumps(row) for row in p['rows']), 'a file name is in the rows'
    assert not os.path.exists(os.path.join(d, 'out', 'cases')), 'the pictures of the cases were kept without --keep'
    r = run(src, os.path.join(d, 'out2'), '--kinds', 'copy,upside')
    assert r.returncode != 0 and 'unknown kind: upside' in r.stderr, r.stderr[-200:]
    empty = os.path.join(d, 'empty'); os.makedirs(empty); cv2.imwrite(os.path.join(empty, 'chart.png'), np.full((300, 300, 3), 255, np.uint8))
    r = run(empty, os.path.join(d, 'out3'))
    assert r.returncode != 0 and 'no panel that looks like a photograph' in r.stderr, r.stderr[-200:]
    print('ok: 1 panel drawn, the flat box left out; copy and rot90 found; wrong kind and empty folder refused')

if __name__ == '__main__': main()
