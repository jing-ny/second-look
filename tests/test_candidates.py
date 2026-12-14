"""First stage of the panel pass keeps every planted copy. No network, no real papers, a few seconds.
40 textured panels, 10 of them planted copies (rotated, rescaled, mirrored, partly overlapping; see bench_candidates.py).
run: python3 -I tests/test_candidates.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'scripts')]
a = sys.argv; sys.argv = a[:1]; import panelscan, candidates; sys.argv = a  # panelscan reads argv on import
from bench_candidates import make

def main():
    ims, info = make(40, seed=3, copies=10)
    P = [dict(f=panelscan.feats(c, False), ff=panelscan.feats(c, True)) for c in ims]
    C = set(candidates.pairs(P, log=open(os.devnull, 'w')))
    lost = [info[c] for c in range(10) if (2 * c, 2 * c + 1) not in C]
    assert not lost, f'planted pairs lost in the first stage: {lost}'
    assert len(C) <= 20, f'{len(C)} of 780 pairs kept; the first stage should drop most unrelated pairs'
    print(f'ok: 10/10 planted pairs kept, {len(C)} of 780 pairs go to the fit')

if __name__ == '__main__': main()
