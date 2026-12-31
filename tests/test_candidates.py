"""First stage of the panel pass keeps every planted copy. No network, no real papers, a few seconds.
40 textured panels, 10 of them planted copies (rotated, rescaled, mirrored, partly overlapping; see bench_candidates.py).
Then repeated pictures: one picture used 4 and 8 times (pixel-identical, and with light noise), alongside the planted
pairs. Before the gap rule, a picture used four or more times got no votes at all.
Last, papers with hardly any points (smooth panels, drawings): the search must end without an error, whatever their number.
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

    # few points in all: OpenCV's tree search stops with an error when it is asked for about as many neighbours as there are points
    def few(counts, seed):
        r = np.random.default_rng(seed); d = lambda n: r.integers(0, 120, (n, 128)).astype(np.uint8) if n else None
        return [dict(f=(np.zeros((n, 2), np.float32), d(n)), ff=(np.zeros((n, 2), np.float32), d(n))) for n in counts]
    for counts in ((0, 0), (1, 0), (1, 1), (2, 1), (5, 4), (0, 12), (7, 8), (8, 8), (9, 9), (6, 5, 4), (32, 32), (33, 32), (40, 60)):
        for seed in range(20):
            Q = few(counts, seed); T = candidates.tally(Q); same = [Q[0], dict(Q[0])]
            assert all(i < j < len(Q) for i, j in T), f'{counts} points: {T}'
            if counts[0] >= 5: assert (0, 1) in candidates.pairs(same + Q[1:], log=open(os.devnull, 'w')), f'the same {counts[0]} points in two panels are not proposed'
    print('ok: panels with few points in all are searched without an error, and the same few points in two panels are still proposed')

if __name__ == '__main__': main()
