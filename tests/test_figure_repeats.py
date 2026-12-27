"""Pairs of a whole figure shown again in another PDF rank last in a batch. No network, no real papers, made-up boxes.
run: python tests/test_figure_repeats.py"""
import json, os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))
import figure_repeats as fr, run_batch as rb

def hit(a, box_a, b, box_b, inliers=500, scale=1.5, angle=0.0, flip=False, moved=True):
    return dict(a=a, box_a=list(box_a), b=b, box_b=list(box_b), inliers=inliers, scale=scale, angle=angle, flip=flip, moved=moved, paper='P1')

SMALL = [(x, y, x + 200, y + 150) for y in (100, 300, 500) for x in (100, 320, 540, 760)]                  # 12 panels on a supplement page
def big(b): return tuple(round(1.5 * v - 90) for v in b)                                                 # the same panels in the article's figure
AGAIN = [hit('S1-04.png', s, 'p0-002.png', big(s), 900 - n) for n, s in enumerate(SMALL)]                  # each panel matches itself

def n(hits): return len(fr.repeats(hits))

def main():
    assert n(AGAIN) == 12
    other = hit('S1-04.png', SMALL[0], 'p0-002.png', big(SMALL[1]), 300)                                   # two different places of that figure
    inside = hit('p0-002.png', big(SMALL[0]), 'p0-002.png', big(SMALL[1]), 368, 1.0, moved=False)            # the same, inside the article's figure
    assert fr.repeats(AGAIN + [other, inside]) == {fr.key(h) for h in AGAIN}
    assert n(AGAIN[:2]) == 0, 'two panels are too few to call it the whole figure'
    assert n(AGAIN[:3]) == 3
    assert n([dict(h, a='p0-001.png') for h in AGAIN]) == 0, 'both pictures in one PDF'
    assert n([dict(h, angle=90.0) for h in AGAIN]) == 0 and n([dict(h, flip=True) for h in AGAIN]) == 0
    assert n([dict(h, a='fig1.png', b='fig2.png') for h in AGAIN]) == 0, 'files that do not come from a PDF'
    assert n([hit('S1-04.png', SMALL[0], 'p0-002.png', big(s)) for s in SMALL]) == 0, 'one panel shown many times is not a figure shown twice'

    with tempfile.TemporaryDirectory() as d:                      # run_batch: the 8 cards start with the pairs that are not repeats
        pairs = AGAIN + [other, inside]
        def step(what, cmd, limit, **kw):
            if what == 'run_paper.sh': os.makedirs(d + '/work/P1/triage'); json.dump(pairs, open(d + '/work/P1/triage/triage.json', 'w'))
            if what == 'tiers.py': os.makedirs(d + '/tiers'); json.dump(dict(per_paper={'P1': dict(tier1=len(pairs))}, tier1=pairs), open(d + '/tiers/P1.json', 'w'))
        real = rb.step; rb.step = step
        try: assert rb.scan('P1', d, 8) == 14
        finally: rb.step = real
        top = json.load(open(d + '/tiers/P1.top.json'))
        assert [t['inliers'] for t in top['tier1']] == [300, 368, 900, 899, 898, 897, 896, 895], top
        assert top['ranked_last'] == rb.ranked_last(d, 'P1') == 12 and rb.ranked_last(d, 'P2') == 0
    print('ok: a figure shown again in another PDF is found by its layout, its pairs rank last, and other pairs of that figure do not')

if __name__ == '__main__': main()
