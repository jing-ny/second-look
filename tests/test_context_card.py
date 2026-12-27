"""The card limits of context_card.py. No network, no real papers, made-up figures.
One paper with many pairs must not use up the cards of the others, and every pair without a card is reported.
run: python tests/test_context_card.py"""
import json, os, subprocess, sys, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); CARD = os.path.join(HERE, '..', 'scripts', 'context_card.py')

def pair(paper, inliers, moved=False, b='fig2.png'):
    return dict(paper=paper, a='fig1.png', box_a=[10, 10, 90, 90], b=b, box_b=[100, 10, 180, 90], inliers=inliers, scale=1.0,
                angle=0.0, zncc=0.99, overlap_share=1.0, moved=moved)

def run(d, pairs, *options, mx=()):
    """([(paper, inliers) of each card, in order], the output lines)"""
    json.dump(dict(tier1=pairs), open(d + '/t.json', 'w')); out = tempfile.mkdtemp(dir=d)
    r = subprocess.run([sys.executable, '-I', CARD, *options, d + '/t.json', d, out, *mx], capture_output=True, text=True, cwd=d)
    assert r.returncode == 0, r.stderr
    c = json.load(open(out + '/cards.json')); jpg = [f for f in os.listdir(out) if f.endswith('.jpg')]
    lines = r.stdout.strip().split('\n')
    assert len(jpg) == len(c) and lines[0] == f'{len(c)} cards in {out}', (jpg, lines)
    return [(x['paper'], x['inliers']) for x in c], lines[1:]

def main():
    with tempfile.TemporaryDirectory() as d:
        im = np.random.default_rng(0).integers(0, 255, (100, 200, 3), np.uint8)
        for p in 'ABC':
            os.makedirs(f'{d}/{p}/in')
            for f in ('fig1.png', 'fig2.png'): cv2.imwrite(f'{d}/{p}/in/{f}', im)
        A = [pair('A', 20 + n) for n in range(12)]; rest = [pair('B', 50), pair('B', 51), pair('C', 60)]

        got, said = run(d, A + rest)                       # the default: 8 for A, the ones with most points, in the file's order
        assert got == [('A', n) for n in range(24, 32)] + [('B', 50), ('B', 51), ('C', 60)], got
        assert len(said) == 1 and said[0].startswith('4 pairs left without a card, in 1 papers: A 4 '), said

        got, said = run(d, A + rest, mx=['10'])            # the overall limit still holds, and what it cuts is reported too
        assert len(got) == 10 and [p for p, _ in got].count('A') == 8 and said[0].startswith('5 pairs left without a card, in 2 papers: A 4, C 1 '), (got, said)

        for opt in (['--per-paper', '1'], ['--per-paper=1']):
            got, said = run(d, A + rest, *opt)
            assert got == [('A', 31), ('B', 51), ('C', 60)] and said[0].startswith('12 pairs left without a card, in 2 papers: A 11, B 1 '), (got, said)
        got, _ = run(d, [pair('A', 99, b='fig1.png'), pair('A', 90), pair('A', 12, moved=True)] + rest, '--per-paper', '2', '--layout', 'crop')
        assert got[:2] == [('A', 90), ('A', 12)], got      # moved first, then across two images, as in the sheets of tiers.py

        got, said = run(d, A + rest, '--per-paper', '0')   # no limit per paper
        assert len(got) == 15 and not said, (got, said)
        got, said = run(d, A)                              # one paper crowds nobody out: run_local.sh and run_batch.py --top 12
        assert len(got) == 12 and not said, (got, said)
        got, said = run(d, A, '--per-paper', '3')          # unless the limit is asked for
        assert len(got) == 3 and said[0].startswith('9 pairs left without a card, in 1 papers: A 9 '), (got, said)
        got, said = run(d, [])
        assert got == [] and not said, (got, said)
    print('ok: 8 cards per paper by default when there are several papers, --per-paper, the overall limit, and what each leaves out is reported')

if __name__ == '__main__': main()
