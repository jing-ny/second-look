"""The layer rule in tiers.py (#78): one colour channel the same, another, about as strong in both panels, not the same.
Numbers just inside and just outside each limit. No pictures, no network.   Run: python tests/test_layer.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import tiers

def pair(same=0.95, other=0.59, spread=(40, 40), faint=False, **k):
    ch = lambda r, a, b, minor=False: dict(r=r, spread_a=a, spread_b=b, minor=minor)
    t = dict(type='channel', inliers=30, overlap_share=0.15, zncc=0.9, min_channel=0.0, zncc_whole=0.9, angle=0.0, scale=1.0, flip=False,
             channels=dict(g=ch(same, 50, 50), b=ch(other, *spread, faint), r=ch(0.0, 0, 0, True)))
    t.update(k); return tiers.tier(t)

CASES = [('exactly at the limits', {}, 'tier1'), ('a pair typed "different"', dict(type='different', zncc=0.5), 'tier1'),
         ('the same channel at 0.94', dict(same=0.94), 'channel'), ('the other channel at 0.60', dict(other=0.60), 'channel'),
         ('the other channel 0.70 as strong', dict(spread=(28, 40)), 'tier1'), ('the other channel 0.68 as strong', dict(spread=(40, 27)), 'channel'),
         ('the other channel faint in both', dict(faint=True), 'channel'), ('29 points', dict(inliers=29), 'channel'),
         ('14% of the panel', dict(overlap_share=0.14), 'channel'), ('no channel numbers (an older triage.json)', dict(channels={}), 'channel')]

def main():
    for what, k, want in CASES: assert pair(**k) == want, f'{what}: expected {want}, got {pair(**k)}'
    print(f'ok: {len(CASES)} cases just inside or outside the limits of the layer rule')

if __name__ == '__main__': main()
