"""Compare two runs of the panel pass on the same paper, by sorting tier: what the default run (first stage on)
loses against `panelscan.py --exhaustive`. Run triage.py on both hit lists first.
usage: python3 -I tests/compare_hits.py <triage.json, default run> <triage.json, --exhaustive run> [more pairs ...]
Prints, per paper and in total, the hits only one run has, by tier (tiers.py's rule), and lists any tier-1 hit lost.
Exit code 1 when a tier-1 hit is lost."""
import os, sys, ast, json, collections
HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, '..', 'scripts', 'tiers.py')).read()  # take tier() itself, without running tiers.py
ns = {}; exec(compile(ast.Module([n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == 'tier'], []), 'tiers.py', 'exec'), ns)
tier = ns['tier']

def key(t):
    a, b = (t['a'], tuple(t['box_a'])), (t['b'], tuple(t['box_b']))
    return min(a, b), max(a, b)

def compare(fa, fb):
    A = {key(t): t for t in json.load(open(fa))}; B = {key(t): t for t in json.load(open(fb))}
    lost = collections.Counter(tier(B[k]) for k in B.keys() - A.keys())
    extra = collections.Counter(tier(A[k]) for k in A.keys() - B.keys())
    t1 = [B[k] for k in B.keys() - A.keys() if tier(B[k]) == 'tier1']
    return len(A), len(B), lost, extra, t1

if __name__ == '__main__':
    a = sys.argv[1:]
    if not a or len(a) % 2: sys.exit(__doc__)
    tl, te, bad = collections.Counter(), collections.Counter(), 0
    for fa, fb in zip(a[::2], a[1::2]):
        na, nb, lost, extra, t1 = compare(fa, fb); tl += lost; te += extra; bad += len(t1)
        print(f'{fa}: {na} hits default, {nb} exhaustive; lost by tier {dict(lost)}' + (f'; only in default {dict(extra)}' if extra else ''))
        for t in t1: print(f"   LOST tier1: {t['a']} {t['box_a']} ~ {t['b']} {t['box_b']}, {t['inliers']} points, scale {t['scale']}")
    if len(a) > 2: print(f'total lost by tier {dict(tl)}' + (f'; only in default {dict(te)}' if te else ''))
    print('tier-1 hits lost:', bad); sys.exit(1 if bad else 0)
