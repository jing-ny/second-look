"""Synthetic benchmark for the first stage of the panel pass (candidates.py). No network, no real papers.
Builds N textured panels, 20 of them planted copies of others (rotated, rescaled, mirrored, partly overlapping),
lays them out on figure pages, and reports for panelscan.py with the first stage and with --exhaustive:
time, peak memory, pairs fitted, and planted pairs kept. Exhaustive runs on a subset (every planted panel
plus unrelated ones) when N is too large to fit every pair here.
run: python3 -I tests/bench_candidates.py [panels=1000] [exhaustive subset=300] [workdir]"""
import os, sys, json, time, subprocess, tempfile, resource
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', 'scripts')
sys.path.insert(0, S)

def texture(r, h, w):
    im = np.full((h, w, 3), int(r.integers(150, 215)), np.uint8)
    for _ in range(int(h * w / 340)):
        c = tuple(int(v) for v in r.integers(40, 230, 3)); p = (int(r.integers(0, w)), int(r.integers(0, h)))
        if r.random() < 0.8: cv2.circle(im, p, int(r.integers(3, 14)), c, -1)
        else: cv2.line(im, p, (p[0] + int(r.integers(-30, 30)), p[1] + int(r.integers(-30, 30))), c, int(r.integers(1, 4)))
    im = cv2.GaussianBlur(im, (0, 0), float(r.uniform(0.8, 1.6)))
    return np.clip(im + r.normal(0, 4, im.shape), 0, 255).astype(np.uint8)

KINDS = ['rotate', 'rescale', 'mirror', 'overlap', 'all']

def planted(r, kind):
    """Panel A cut from a source picture, panel B cut from a transformed copy of it. Returns A, B, settings."""
    a = int(r.integers(90, 190)); L = 480; src = texture(r, L, L)
    ang = float(r.uniform(10, 350)) if kind in ('rotate', 'all') else float(r.choice([0, 90, 180, 270]))
    s = float(r.choice([r.uniform(0.6, 0.85), r.uniform(1.2, 1.6)])) if kind in ('rescale', 'all') else float(r.uniform(0.95, 1.05))
    mir = kind in ('mirror', 'all') or (kind == 'overlap' and r.random() < 0.5)
    off = float(r.uniform(0.3, 0.4)) if kind in ('overlap', 'all') else 0.0
    A = src[L // 2 - a // 2:L // 2 - a // 2 + a, L // 2 - a // 2:L // 2 - a // 2 + a]
    s2 = src[:, ::-1].copy() if mir else src
    Lo = int(L * s) + 2; M = cv2.getRotationMatrix2D((L / 2, L / 2), ang, s); M[:, 2] += Lo / 2 - L / 2
    W = cv2.warpAffine(s2, M, (Lo, Lo), flags=cv2.INTER_CUBIC, borderValue=(255, 255, 255))
    t = r.uniform(0, 2 * np.pi); cx, cy = Lo / 2 + off * a * s * np.cos(t), Lo / 2 + off * a * s * np.sin(t)
    bw, bh = int(a * s * r.uniform(0.75, 1.0)), int(a * s * r.uniform(0.75, 1.0))
    B = W[int(cy - bh / 2):int(cy - bh / 2) + bh, int(cx - bw / 2):int(cx - bw / 2) + bw]
    return A, B, dict(kind=kind, angle=round(ang, 1), scale=round(s, 2), mirror=mir, offset=round(off, 2))

def make(n, seed=0, copies=20, size=(70, 230)):
    """n panels; the first 2*copies are the planted pairs (2t, 2t+1). Returns list of images and list of settings."""
    r = np.random.default_rng(seed); ims, info = [], []
    for t in range(copies):
        A, B, s = planted(r, KINDS[t % len(KINDS)]); ims += [A, B]; info.append(s)
    while len(ims) < n:
        ims.append(texture(r, int(r.integers(*size)), int(r.integers(*size))))
    return ims, info

def pages(ims, idx, out, per=9, gap=40):
    """Lay panels idx out on pages of 3x3 cells; returns {panel: (page, x, y)}."""
    os.makedirs(out, exist_ok=True); where = {}; c = max(max(ims[i].shape[:2]) for i in idx) + gap
    for p in range(0, len(idx), per):
        pg = np.full((3 * c + gap, 3 * c + gap, 3), 255, np.uint8); name = f'fig{p // per:04d}.png'
        for q, i in enumerate(idx[p:p + per]):
            y, x = gap + q // 3 * c, gap + q % 3 * c; h, w = ims[i].shape[:2]; pg[y:y + h, x:x + w] = ims[i]; where[i] = (name, x, y)
        cv2.imwrite(os.path.join(out, name), pg)
    return where

def scan(src, out, *extra):
    """Run panelscan.py; returns seconds, peak RSS in MB, hits, first-stage line, last line."""
    os.makedirs(out, exist_ok=True); t = time.time()
    with open(os.path.join(out, 'log'), 'w') as f:
        p = subprocess.Popen([sys.executable, '-I', os.path.join(S, 'panelscan.py'), src, out, '10', *extra], stdout=f, stderr=subprocess.STDOUT)
        hwm = 0  # VmHWM, the child's own peak; ru_maxrss would include this process's size at fork
        while p.poll() is None:
            try: hwm = max(hwm, int(open(f'/proc/{p.pid}/status').read().split('VmHWM:')[1].split()[0]))
            except (OSError, IndexError): pass
            time.sleep(0.2)
    log = open(os.path.join(out, 'log')).read().splitlines(); assert p.returncode == 0, log[-5:]
    first = [l for l in log if l.startswith('first stage')]
    return time.time() - t, hwm / 1024, json.load(open(os.path.join(out, 'hits.json'))), (first[0] if first else 'every pair fitted'), log[-1]

def found(hits, where, copies):
    at = {v: k for k, v in where.items()}; got = set()
    for h in hits:
        ij = []
        for f, b in ((h['a'], h['box_a']), (h['b'], h['box_b'])):
            m = [i for (g, x, y), i in at.items() if g == f and abs(x - b[0]) < 8 and abs(y - b[1]) < 8]; ij += m[:1]
        if len(ij) == 2 and ij[0] // 2 == ij[1] // 2 and ij[0] // 2 < copies and ij[0] != ij[1]: got.add(ij[0] // 2)
    return got

def first_stage(ims, copies):
    """First stage alone, in process: votes per planted pair and the largest vote among unrelated pairs."""
    a = sys.argv; sys.argv = a[:1]; import panelscan, candidates; sys.argv = a  # panelscan reads argv on import
    P = [dict(f=panelscan.feats(c, False), ff=panelscan.feats(c, True)) for c in ims]
    m0 = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss; t = time.time(); T = candidates.tally(P); dt = time.time() - t
    dm = (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - m0) / 1024
    pv = [T.get((2 * c, 2 * c + 1), 0) for c in range(copies)]
    other = sorted((v for (i, j), v in T.items() if not (i // 2 == j // 2 and i < 2 * copies)), reverse=True)
    return pv, other, dt, dm, sum(len(p['f'][0]) for p in P)

def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1000; sub = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    d = sys.argv[3] if len(sys.argv) > 3 else tempfile.mkdtemp(); copies = 20
    ims, info = make(n, copies=copies); print(f'{n} panels, {copies} planted pairs, work dir {d}', flush=True)
    pv, other, dt, dm, npts = first_stage(ims, copies)
    print(f'first stage in process: {npts} points, {dt:.1f} s, peak memory +{dm:.0f} MB over the panel list; planted votes min {min(pv)} median {int(np.median(pv))};'
          f' unrelated pairs with any vote {len(other)}, top votes {other[:5]}', flush=True)
    for c, s in enumerate(info): print(f'  pair {c:2} votes {pv[c]:4}  {s}')
    rng = np.random.default_rng(1); rest = list(range(2 * copies, n)); rng.shuffle(rest)
    for label, idx, modes in (('all', list(range(n)), [[]] + ([['--exhaustive']] if sub >= n else [])),
                              ('subset', sorted(list(range(2 * copies)) + rest[:max(0, sub - 2 * copies)]), [[], ['--exhaustive']])):
        if label == 'subset' and sub >= n: continue
        idx = list(np.random.default_rng(2).permutation(idx)); where = pages(ims, idx, os.path.join(d, label, 'in'))
        res = {}
        for m in modes:
            dt, mem, hits, first, last = scan(os.path.join(d, label, 'in'), os.path.join(d, label, 'out' + ''.join(m)), *m)
            g = found(hits, where, copies); res[bool(m)] = {(h['a'], tuple(h['box_a']), h['b'], tuple(h['box_b'])) for h in hits}
            print(f'{label:6} {len(idx):5} panels {"exhaustive" if m else "default   "}: {dt:7.1f} s, peak RSS {mem:.0f} MB;'
                  f' {last}; planted pairs hit {len(g)}/{copies}; {first}', flush=True)
            if len(g) < copies: print('   missed:', [info[c] for c in range(copies) if c not in g])
        if len(res) == 2: print(f'       hits found only by exhaustive: {len(res[True] - res[False])}, only by default: {len(res[False] - res[True])}')

if __name__ == '__main__': main()
