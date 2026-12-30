"""Plant a known copy of a panel beside a real figure, scan, and count what is found, per kind of change (issue #43).
usage: plant_copies.py <dir of figure png> <outdir> [--panels 40] [--seed 1] [--jobs 2] [--kinds copy,rot90,...]

The figures are yours: any folder of figure images, such as work/local/<name>/scan/in after run_local.sh. Nothing is
fetched. For each panel drawn, and for each kind of change, one small scan is run on two pictures: the figure as it is,
and a new picture that holds only the changed copy on white. One change per scan, so that the copies do not compete
with each other for the candidate pairs. A copy counts as found when tiers.py puts a pair between the source panel and
the planted picture in tier 1, the list a person reads. Otherwise the stage that lost it is recorded.

Kinds of change (each applied to the panel as it is in the figure):
  copy      none                        rot90     turned 90 degrees        rot180   turned 180 degrees
  turn5     turned 5 degrees, cropped   mirror    mirrored left to right   small    resized to 0.6
  big       resized to 1.5              jpeg      saved as JPEG, quality 40
  part      the middle half of the area (0.7 of each side)
  contrast  gamma 0.7 and contrast 1.2
  mixed     turned 5 degrees, resized to 0.7, JPEG quality 60

Panels are drawn from those that look like photographs: at least 120 px on each side, under 10% white, grey spread of
20 levels or more, and not flat by triage.py's measure (a bar of a chart is flat). A panel at least 2.5 times as wide
as high with little colour is counted apart as a "strip": most of those are blot or gel strips. Writes <outdir>/planted.json (counts, and one row per case with no file names) and
prints a table. The pictures it makes stay in <outdir>/cases and are not for the repository."""
import os, sys, json, argparse, random, subprocess, shutil, collections, concurrent.futures as cf
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from triage import flatness
from thresholds import FLAT_SHARE

def jpeg(im, q): return cv2.imdecode(cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, q])[1], cv2.IMREAD_COLOR)
def size(im, s): return cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
def turn(im, deg):
    """Turned about the middle, then cut to the largest upright rectangle that holds no empty corner."""
    h, w = im.shape[:2]; M = cv2.getRotationMatrix2D((w / 2, h / 2), deg, 1)
    r = cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    a = np.radians(abs(deg)); s, c = np.sin(a), np.cos(a); long, short = max(w, h), min(w, h)
    if short <= 2 * s * c * long: x = 0.5 * short; ww, hh = (x / s, x / c) if w >= h else (x / c, x / s)
    else: d = c * c - s * s; ww, hh = (w * c - h * s) / d, (h * c - w * s) / d
    ww, hh = int(ww) - 2, int(hh) - 2; x0, y0 = (w - ww) // 2, (h - hh) // 2
    return r[y0:y0 + hh, x0:x0 + ww]
def part(im):
    h, w = im.shape[:2]; dx, dy = int(w * 0.15), int(h * 0.15); return im[dy:h - dy, dx:w - dx]
def contrast(im):
    x = (im / 255.0) ** 0.7; return np.clip(((x - 0.5) * 1.2 + 0.5) * 255, 0, 255).astype(np.uint8)
KINDS = dict(copy=lambda p: p.copy(), rot90=lambda p: cv2.rotate(p, cv2.ROTATE_90_CLOCKWISE), rot180=lambda p: cv2.rotate(p, cv2.ROTATE_180),
             turn5=lambda p: turn(p, 5), mirror=lambda p: cv2.flip(p, 1), small=lambda p: size(p, 0.6), big=lambda p: size(p, 1.5),
             jpeg=lambda p: jpeg(p, 40), part=part, contrast=contrast, mixed=lambda p: jpeg(size(turn(p, 5), 0.7), 60))

def photo_like(c):
    """None, 'photo' or 'strip' for a cut-out panel."""
    h, w = c.shape[:2]
    if min(h, w) < 120: return None
    g = cv2.cvtColor(c, cv2.COLOR_BGR2GRAY)
    if (g >= 240).mean() > 0.10 or g.std() < 20 or flatness(c) > FLAT_SHARE: return None   # a bar of a chart is flat, not a photograph
    colour = float(np.abs(c.astype(np.int16) - g[..., None]).mean())
    return 'strip' if w >= 2.5 * h and colour < 6 else 'photo'

def candidates_in(src):
    argv, sys.argv = sys.argv, sys.argv[:1]             # panelscan.py reads its own arguments when it is loaded
    try: from panelscan import panels
    finally: sys.argv = argv
    out = []
    for f in sorted(os.listdir(src)):
        if not f.lower().endswith('.png'): continue
        im = cv2.imread(os.path.join(src, f))
        if im is None: continue
        for b in panels(im):
            k = photo_like(im[b[1]:b[3], b[0]:b[2]])
            if k: out.append((f, [int(v) for v in b], k))
    return out

def one(args):
    """One case: (case folder, figure path, box, kind). Returns the stage that the planted copy reached."""
    d, fig, box, kind = args; src = os.path.join(d, 'P', 'in'); os.makedirs(src, exist_ok=True)
    im = cv2.imread(fig); c = KINDS[kind](im[box[1]:box[3], box[0]:box[2]])
    plant = np.full((c.shape[0] + 80, c.shape[1] + 80, 3), 255, np.uint8); plant[40:40 + c.shape[0], 40:40 + c.shape[1]] = c
    cv2.imwrite(os.path.join(src, 'a_figure.png'), im); cv2.imwrite(os.path.join(src, 'b_planted.png'), plant)
    run = lambda *a: subprocess.run([sys.executable, *a], capture_output=True, text=True)
    P = os.path.join(d, 'P')
    for step in ((os.path.join(HERE, 'panelscan.py'), src, os.path.join(P, 'panelscan'), '10'),
                 (os.path.join(HERE, 'triage.py'), src, os.path.join(P, 'panelscan', 'hits.json'), os.path.join(P, 'triage')),
                 (os.path.join(HERE, 'tiers.py'), d, os.path.join(d, 't'), 'P')):
        r = run(*step)
        if r.returncode: return 'error: ' + (r.stderr.strip().splitlines() or ['?'])[-1][:120]
    def ours(t):
        """A pair between the planted picture and a box of the figure that covers the source panel."""
        if {t['a'], t['b']} != {'a_figure.png', 'b_planted.png'}: return False
        b = t['box_a'] if t['a'] == 'a_figure.png' else t['box_b']
        iw = min(b[2], box[2]) - max(b[0], box[0]); ih = min(b[3], box[3]) - max(b[1], box[1])
        return iw > 0 and ih > 0 and iw * ih > 0.3 * (box[2] - box[0]) * (box[3] - box[1])
    if any(ours(t) for t in json.load(open(os.path.join(d, 't.json')))['tier1']): return 'tier1'
    sys.path.insert(0, HERE); import tiers
    tri = [t for t in json.load(open(os.path.join(P, 'triage', 'triage.json'))) if ours(t)]
    if not tri: return 'no match'                       # panelscan.py proposed or kept no pair
    kinds = [tiers.tier(t) for t in tri]
    for k in ('similar', 'partial', 'label', 'channel', 'different', 'flat', 'nofit', 'overlap'):
        if k in kinds: return k
    return kinds[0]

def main():
    a = argparse.ArgumentParser(); a.add_argument('src'); a.add_argument('out')
    a.add_argument('--panels', type=int, default=40); a.add_argument('--seed', type=int, default=1); a.add_argument('--jobs', type=int, default=2)
    a.add_argument('--kinds', default=','.join(KINDS)); a.add_argument('--keep', action='store_true', help='keep the pictures of every case')
    o = a.parse_args(); kinds = [k for k in o.kinds.split(',') if k]
    bad = [k for k in kinds if k not in KINDS]
    if bad: sys.exit(f'unknown kind: {", ".join(bad)}. Kinds: {", ".join(KINDS)}')
    if not os.path.isdir(o.src): sys.exit(f'{o.src}: not a folder of figure pictures')
    found = candidates_in(o.src)
    if not found: sys.exit(f'{o.src}: no panel that looks like a photograph (see the top of this file for what counts)')
    random.Random(o.seed).shuffle(found); found = found[:o.panels]; os.makedirs(o.out, exist_ok=True)
    jobs = [(os.path.join(o.out, 'cases', f'{n:03d}_{k}'), os.path.join(o.src, f), b, k) for n, (f, b, _) in enumerate(found) for k in kinds]
    with cf.ThreadPoolExecutor(max(1, o.jobs)) as ex: res = list(ex.map(one, jobs))
    rows = [dict(panel=n, type=found[n][2], kind=k, width=found[n][1][2] - found[n][1][0], height=found[n][1][3] - found[n][1][1], result=r)
            for (n, k), r in zip(((n, k) for n in range(len(found)) for k in kinds), res)]
    table = {}
    for t in ('photo', 'strip'):
        for k in kinds:
            rr = [r['result'] for r in rows if r['type'] == t and r['kind'] == k]
            if rr: table.setdefault(t, {})[k] = dict(planted=len(rr), found=rr.count('tier1'), lost=dict(collections.Counter(x.split(':')[0] for x in rr if x != 'tier1')))
    json.dump(dict(seed=o.seed, panels=len(found), by_type=dict(collections.Counter(f[2] for f in found)), kinds=kinds, table=table, rows=rows),
              open(os.path.join(o.out, 'planted.json'), 'w'), indent=1)
    if not o.keep: shutil.rmtree(os.path.join(o.out, 'cases'), ignore_errors=True)
    for t, tk in table.items():
        print(f'{t}: {sum(1 for f in found if f[2] == t)} panels')
        for k, v in tk.items():
            lost = ', '.join(f'{n} {w}' for w, n in sorted(v['lost'].items(), key=lambda x: -x[1]))
            print(f'  {k:9}{v["found"]:4} of {v["planted"]:<4} found' + (f'   lost: {lost}' if lost else ''))
    print('written:', os.path.join(o.out, 'planted.json'))

if __name__ == '__main__': main()
