"""First stage of the panel pass keeps every planted copy. No network, no real papers, a few seconds.
40 textured panels, 10 of them planted copies (rotated, rescaled, mirrored, partly overlapping; see bench_candidates.py).
Then repeated pictures: one picture used 4 and 8 times (pixel-identical, and with light noise), alongside the planted
pairs. Before the gap rule, a picture used four or more times got no votes at all.
run: python3 -I tests/test_candidates.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'scripts')]
a = sys.argv; sys.argv = a[:1]; import panelscan, candidates; sys.argv = a  # panelscan reads argv on import
from bench_candidates import make, texture
import itertools
import numpy as np

def main():
    ims, info = make(40, seed=3, copies=10)
    P = [dict(f=panelscan.feats(c, False), ff=panelscan.feats(c, True)) for c in ims]
    C = set(candidates.pairs(P, log=open(os.devnull, 'w')))
    lost = [info[c] for c in range(10) if (2 * c, 2 * c + 1) not in C]
    assert not lost, f'planted pairs lost in the first stage: {lost}'
    assert len(C) <= 20, f'{len(C)} of 780 pairs kept; the first stage should drop most unrelated pairs'
    print(f'ok: 10/10 planted pairs kept, {len(C)} of 780 pairs go to the fit')
    r = np.random.default_rng(7)
    for copies, noise in ((4, 0), (8, 0), (8, 3)):
        rep = texture(r, 120, 160); extra = [np.clip(rep + r.normal(0, noise, rep.shape), 0, 255).astype(np.uint8) if noise else rep.copy()
                                             for _ in range(copies)]
        Q = P + [dict(f=panelscan.feats(c, False), ff=panelscan.feats(c, True)) for c in extra]
        C2 = set(candidates.pairs(Q, log=open(os.devnull, 'w')))
        grp = list(itertools.combinations(range(40, 40 + copies), 2)); kept = sum(p in C2 for p in grp)
        assert kept == len(grp), f'picture used {copies} times (noise {noise}): {kept} of {len(grp)} pairs kept'
        assert all((2 * c, 2 * c + 1) in C2 for c in range(10)), 'planted pair lost next to the repeated picture'
        assert len(C2 - set(grp)) <= len(C) + 2, f'{len(C2 - set(grp))} other pairs kept, was {len(C)}'
        print(f'ok: picture used {copies} times (noise {noise}): all {len(grp)} pairs kept, planted pairs still kept')

if __name__ == '__main__': main()
