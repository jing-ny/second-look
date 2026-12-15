"""tests/compare_hits.py on made-up hit lists: lost hits are counted by tier, a lost tier-1 hit is listed and gives exit 1,
and the same pair written in the other order counts as the same hit. No network.
run: python3 -I tests/test_compare_hits.py"""
import os
import json, subprocess, sys, tempfile, os
d = tempfile.mkdtemp()
def h(a, ba, b, bb, typ='same', inl=40, share=0.6, z=0.99, ch=0.99, sc=1.0, ang=0.0):
    return dict(a=a, box_a=ba, b=b, box_b=bb, type=typ, inliers=inl, overlap_share=share, zncc=z, zncc_whole=0.9, min_channel=ch, scale=sc, angle=ang)
X = h('p1.png', [0,0,10,10], 'p2.png', [5,5,20,20])            # tier1, in both
Y = h('p3.png', [0,0,10,10], 'p3.png', [50,50,60,60], share=0.1) # label, lost
Z = h('p4.png', [0,0,10,10], 'p5.png', [0,0,10,10], typ='flat')  # flat, lost
W = h('p6.png', [1,1,9,9], 'p7.png', [2,2,8,8])                  # tier1, lost
R = dict(X); R['a'], R['box_a'], R['b'], R['box_b'] = X['b'], X['box_b'], X['a'], X['box_a']  # same pair, other order
json.dump([R], open(f'{d}/a.json', 'w')); json.dump([X, Y, Z, W], open(f'{d}/b.json', 'w'))
r = subprocess.run([sys.executable, '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'compare_hits.py'), f'{d}/a.json', f'{d}/b.json'], capture_output=True, text=True)
print(r.stdout, 'exit', r.returncode)
assert r.returncode == 1 and "'label': 1" in r.stdout and "'flat': 1" in r.stdout and "'tier1': 1" in r.stdout and 'p6.png' in r.stdout
json.dump([X], open(f'{d}/b.json', 'w'))
assert subprocess.run([sys.executable, '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'compare_hits.py'), f'{d}/a.json', f'{d}/b.json'], capture_output=True).returncode == 0
print('compare_hits ok')
