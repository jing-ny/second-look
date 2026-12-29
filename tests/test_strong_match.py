"""The "strong" exception in tiers.py (#75). No network, no real papers.
Rule on made-up numbers: very many points on one placement with a grey correlation a little under the "similar" limit is
left for a person; a channel beside its merge, a thin match, a small overlap and a low correlation are not.
End to end on a made-up figure, as a check that nothing else broke: two windows that share half of one field, saved as a
heavy JPEG, still reach tier 1. (The made-up texture survives JPEG too well to need the exception; the rule itself is
tested on the numbers above.)
run: python tests/test_strong_match.py"""
import os, sys, json, subprocess, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', 'scripts'); sys.path.insert(0, HERE); sys.path.insert(0, S)
from test_synthetic import texture
import tiers

def pair(**k):
    t = dict(type='same', inliers=600, overlap_share=0.53, zncc=0.92, min_channel=0.92, zncc_whole=0.9, angle=0.0, scale=1.0, flip=False)
    t.update(k); return t

def main():
    assert tiers.tier(pair()) == 'tier1', 'many points, half the panel, grey 0.92: should be left for a person'
    assert tiers.tier(pair(inliers=60)) == 'similar', 'few points keep the old rule'
    assert tiers.tier(pair(overlap_share=0.2)) == 'similar', 'a small shared region keeps the old rule'
    assert tiers.tier(pair(zncc=0.88, min_channel=0.88)) == 'similar', 'grey under 0.90 keeps the old rule'
    assert tiers.tier(pair(zncc=0.99, min_channel=0.73)) == 'similar', 'one channel beside its merge stays "similar"'
    assert tiers.tier(pair(zncc=0.93, min_channel=0.875)) == 'similar', 'a channel 0.055 under the grey stays "similar"'
    assert tiers.tier(pair(overlap_share=0.1)) == 'label', 'the label rule still comes first'
    assert tiers.tier(pair(zncc=0.97, min_channel=0.97, inliers=20)) == 'tier1', 'the ordinary tier 1 is unchanged'

    d = tempfile.mkdtemp(); src = os.path.join(d, 'P', 'in'); os.makedirs(src)
    f = cv2.resize(texture(3), (440, 440), interpolation=cv2.INTER_CUBIC)[:300, :]            # one field, 440 wide
    fig = np.full((380, 700, 3), 255, np.uint8); fig[40:340, 40:340] = f[:, :300]; fig[40:340, 360:660] = f[:, 140:440]   # share 160 of 300
    jpg = cv2.imdecode(cv2.imencode('.jpg', fig, [cv2.IMWRITE_JPEG_QUALITY, 25])[1], cv2.IMREAD_COLOR)
    cv2.imwrite(os.path.join(src, 'fig.png'), jpg)
    for step in (('panelscan.py', src, os.path.join(d, 'P', 'panelscan'), '10'),
                 ('triage.py', src, os.path.join(d, 'P', 'panelscan', 'hits.json'), os.path.join(d, 'P', 'triage')),
                 ('tiers.py', d, os.path.join(d, 't'), 'P')):
        r = subprocess.run([sys.executable, os.path.join(S, step[0]), *step[1:]], capture_output=True, text=True)
        assert r.returncode == 0, (step[0], r.stderr[-300:])
    t1 = json.load(open(os.path.join(d, 't.json')))['tier1']
    assert len(t1) == 1, [(t['inliers'], t['zncc']) for t in t1]
    print(f"ok: the rule on 8 made-up pairs; two half-shared windows in a JPEG of quality 25 reach tier 1 "
          f"({t1[0]['inliers']} points, grey {t1[0]['zncc']:.2f})")

if __name__ == '__main__': main()
