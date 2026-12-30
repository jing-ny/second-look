"""Context cards for the label-reading step: each card shows the two matched panels inside their figures,
top: the whole figure or page with the panel boxed; below: a closer view around the panel.
usage: context_card.py [--layout crop|page+crop|page+crop+legend] [--per-paper N] <tiers json from tiers.py> <work root> <outdir> [max=60]
       (image dir for a paper is <work root>/<paper>/in ; override with <work root>/<paper>/src.txt holding a path)
  --layout  crop: closer view only; page+crop (default): whole page above, closer view below;
            page+crop+legend: as page+crop, plus the figure legend typed out from the PDF text layer of the same page
            (pdftotext; falls back to plain text when the positioned call fails; images not taken from a PDF,
             or pages without a text layer, get a note instead)
  --per-paper  at most N cards for one paper, 0 for no limit. Without it: 8 when the tiers json holds pairs of more than one
            paper, so that one paper cannot use up the max; no limit when it holds one paper, which crowds nobody out.
            A paper over its limit keeps the pairs that tiers.py's sheets show first: moved, then across two images, then most points.
Pairs left without a card, by either limit, are counted per paper on the last line of the output.
Writes card_NNN.jpg and cards.json (one entry per card: paper, files, boxes, measurements). No verdict is written here.
When <work root>/<paper>/figures.json is there (figure_names.py, written by run_paper.sh), the card's first line and cards.json
(figure_a, caption_a, figure_b, caption_b) also give the article's own label and caption of each figure."""
import sys, json, os, re, glob, subprocess, unicodedata
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pdf_legend import legend as page_legend
args = sys.argv[1:]; PER_PAPER = 8                                     # the same as run_batch.py --top
def option(name, default):
    """Take --name value or --name=value out of args."""
    for i, x in enumerate(args):
        if x == name or x.startswith(name + '='):
            v = x.split('=', 1)[1] if '=' in x else args[i + 1]; del args[i:i + (1 if '=' in x else 2)]; return v
    return default
LAYOUT = option('--layout', 'page+crop'); LIMIT = option('--per-paper', None)
if LAYOUT not in ('crop', 'page+crop', 'page+crop+legend'): sys.exit(f'unknown layout {LAYOUT}')
tj, root, out = args[:3]; mx = int(args[3]) if len(args) > 3 else 60
os.makedirs(out, exist_ok=True)
DATA = os.environ.get('DATA_ROOT', 'data')
def pdf_page(paper, name):
    """(pdf, page number, k) for an image taken out of PDF k (pNNN-MMM.png) or a rendered supplement page (SNNN-MMM.png)."""
    m = re.match(r'([pS])(\d+)-(\d+)\.png$', name)
    if not m: return None
    pdfs = sorted(glob.glob(f'{DATA}/{paper}/oa/*.pdf'))
    if int(m.group(2)) >= len(pdfs): return None
    pdf = pdfs[int(m.group(2))]
    if m.group(1) == 'S': return pdf, int(m.group(3)), m.group(2)
    rows = subprocess.run(['pdfimages', '-list', pdf], capture_output=True, text=True).stdout.splitlines()[2:]
    rows = [r.split() for r in rows]; hit = [r for r in rows if r[1] == str(int(m.group(3)))]
    return (pdf, int(hit[0][0]), m.group(2)) if hit else None
def on_page(paper, name, path, box):
    """Images taken out of a PDF carry no text. Find the PDF page they sit on, render it, and map the box onto it."""
    m = re.match(r'p(\d+)-(\d+)\.png$', name)
    if not m: return None
    r = pdf_page(paper, name)
    if not r: return None
    pdf, pg = r[:2]; cache = f'{root}/{paper}/pages'; os.makedirs(cache, exist_ok=True)
    pp = glob.glob(f'{cache}/k{m.group(1)}-{pg:0>1}.png') or glob.glob(f'{cache}/k{m.group(1)}-*{pg}.png')
    if not pp:
        subprocess.run(['pdftoppm', '-r', '150', '-f', str(pg), '-l', str(pg), '-png', pdf, f'{cache}/k{m.group(1)}'], check=False)
        pp = [f for f in glob.glob(f'{cache}/k{m.group(1)}-*.png') if int(re.search(r'-(\d+)\.png$', f).group(1)) == pg]
    if not pp: return None
    page = cv2.imread(pp[0]); im = cv2.imread(path)
    f = min(1.0, 1400 / max(im.shape[:2])); small = cv2.resize(im, None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
    sift = cv2.SIFT_create(nfeatures=5000)
    ka, da = sift.detectAndCompute(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY), None); kb, db = sift.detectAndCompute(cv2.cvtColor(page, cv2.COLOR_BGR2GRAY), None)
    if da is None or db is None: return None
    g = [x[0] for x in cv2.BFMatcher().knnMatch(da, db, k=2) if len(x) == 2 and x[0].distance < 0.75 * x[1].distance]
    if len(g) < 12: return None
    A = np.float32([ka[x.queryIdx].pt for x in g]) / f; B = np.float32([kb[x.trainIdx].pt for x in g])
    M, inl = cv2.estimateAffinePartial2D(A, B, method=cv2.RANSAC, ransacReprojThreshold=3)
    if M is None or inl.sum() < 12: return None
    c = np.float32([[box[0], box[1]], [box[2], box[3]]]) @ M[:, :2].T + M[:, 2]
    return page, [int(min(c[0][0], c[1][0])), int(min(c[0][1], c[1][1])), int(max(c[0][0], c[1][0])), int(max(c[0][1], c[1][1]))]

def legend(paper, name, onpage, box, H):
    """Legend text for the page an image sits on (see pdf_legend.py). Returns (heading, text)."""
    r = pdf_page(paper, name) if paper else None
    if not r: return 'legend: image not taken from a PDF, no text layer', ''
    return page_legend(r[0], r[1], box[3] / H if onpage else None)
def ascii(t):
    for a, b in (('\u00b5', 'u'), ('\u03bc', 'u'), ('\u00b0', ' deg'), ('\u00b1', '+/-'), ('\u00d7', 'x'), ('\u2013', '-'), ('\u2014', '-')): t = t.replace(a, b)
    return unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()
def band(head, text, width=940, mx=1600):
    """Typed text under a card half: a heading line, then the text wrapped to the width (Hershey fonts are ASCII only)."""
    text = ascii(text); text = text[:mx] + (' ...' if len(text) > mx else ''); ln = [ascii(head) + ':'] if text else [ascii(head)]; cur = ''
    for w in text.split():
        if cur and cv2.getTextSize(cur + ' ' + w, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)[0][0] > width - 12: ln.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    if cur: ln.append(cur)
    o = np.full((len(ln) * 20 + 16, width, 3), 255, np.uint8); cv2.line(o, (0, 4), (width - 1, 4), (160, 160, 160), 1)
    for i, l in enumerate(ln): cv2.putText(o, l, (6, 26 + 20 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0) if i or not text else (90, 90, 90), 1)
    return o

def ctx(path, box, col, paper=None):
    im = cv2.imread(path)
    r = on_page(paper, os.path.basename(path), path, box) if paper else None
    if r: im, box = r
    lg = legend(paper, os.path.basename(path), bool(r) or os.path.basename(path)[:1] == 'S', box, im.shape[0]) if LAYOUT == 'page+crop+legend' else None
    H, W = im.shape[:2]; x0, y0, x1, y1 = box; w, h = x1 - x0, y1 - y0
    px, py = max(int(1.6 * w), int(0.8 * h), 260), max(int(1.6 * h), int(0.8 * w), 260)
    X0, Y0, X1, Y1 = max(0, x0 - px), max(0, y0 - py), min(W, x1 + px), min(H, y1 + py)
    c = im[Y0:Y1, X0:X1].copy(); cv2.rectangle(c, (x0 - X0, y0 - Y0), (x1 - X0, y1 - Y0), col, 3)
    s = min(940 / c.shape[1], 560 / c.shape[0], 3.0)
    near = cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA)
    # the whole figure or page as well, so that headers far from the panel can be read
    f = im.copy(); cv2.rectangle(f, (x0, y0), (x1, y1), col, max(3, int(max(W, H) / 400)))
    s = min(940 / W, 1150 / H, 1.0); far = cv2.resize(f, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    if LAYOUT == 'crop': far = np.zeros((0, 940, 3), np.uint8)
    o = np.full((near.shape[0] + far.shape[0] + 12, 940, 3), 255, np.uint8)
    o[:far.shape[0], :far.shape[1]] = far; o[far.shape[0] + 12:, :near.shape[1]] = near
    return (np.vstack([o, band(*lg)]), lg) if lg else (o, None)
def choose(pairs, mx, limit=None):
    """(pairs that get a card, in the order of the tiers json; {paper: pairs left without a card})"""
    if limit is None: limit = PER_PAPER if len({t['paper'] for t in pairs}) > 1 else 0
    by = {}
    for n, t in enumerate(pairs): by.setdefault(t['paper'], []).append(n)
    if limit:                                     # the order of tiers.py's sheets
        for p in by: by[p] = sorted(by[p], key=lambda n: (not pairs[n]['moved'], pairs[n]['a'] == pairs[n]['b'], -pairs[n]['inliers']))[:limit]
    take = sorted(n for v in by.values() for n in v)[:mx]; left = {}
    for n in set(range(len(pairs))) - set(take): left[pairs[n]['paper']] = left.get(pairs[n]['paper'], 0) + 1
    return [pairs[n] for n in take], left
def named(paper):
    """{picture file: {label, caption, ...}} from figure_names.py, when run_paper.sh wrote it; else nothing."""
    try: return json.load(open(f'{root}/{paper}/figures.json', encoding='utf-8'))
    except (OSError, ValueError): return {}
T, left = choose(json.load(open(tj))['tier1'], mx, None if LIMIT is None else int(LIMIT)); meta = []
for n, t in enumerate(T):
    src = f"{root}/{t['paper']}/in"; sp = f"{root}/{t['paper']}/src.txt"
    if os.path.exists(sp): src = open(sp).read().strip()
    (a, la), (b, lb) = ctx(f"{src}/{t['a']}", t['box_a'], (0, 0, 255), t['paper']), ctx(f"{src}/{t['b']}", t['box_b'], (255, 0, 0), t['paper'])
    card = np.full((max(a.shape[0], b.shape[0]) + 34, a.shape[1] + b.shape[1] + 20, 3), 255, np.uint8)
    card[34:34 + a.shape[0], :a.shape[1]] = a; card[34:34 + b.shape[0], a.shape[1] + 20:] = b
    fig = named(t['paper']); fa, fb = fig.get(t['a']), fig.get(t['b']); says = lambda f, x: f"{x}, {ascii(f['label'])[:30]}" if f and f.get('label') else x
    cv2.putText(card, f"card {n:03d}   first panel (red box): {says(fa, t['a'])}        second panel (blue box): {says(fb, t['b'])}", (4, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 1)
    cv2.imwrite(f"{out}/card_{n:03d}.jpg", card, [cv2.IMWRITE_JPEG_QUALITY, 88])
    meta.append(dict(card=n, **{k: t[k] for k in ('paper', 'a', 'box_a', 'b', 'box_b', 'inliers', 'scale', 'angle', 'zncc', 'overlap_share', 'moved')}))
    if LAYOUT != 'page+crop': meta[-1]['layout'] = LAYOUT
    for k, f in (('a', fa), ('b', fb)):                    # the article's own label and caption of the figure, from its XML
        if f: meta[-1].update({'figure_' + k: f.get('label', ''), 'caption_' + k: f.get('caption', '')})
    if la: meta[-1].update(legend_a=la[1], legend_b=lb[1], legend_source_a=la[0], legend_source_b=lb[0])
json.dump(meta, open(f"{out}/cards.json", 'w'), indent=1); print(len(meta), 'cards in', out)
if left:
    print(f"{sum(left.values())} pairs left without a card, in {len(left)} papers: "
          + ', '.join(f'{p} {n}' for p, n in sorted(left.items(), key=lambda x: (-x[1], x[0]))) + '  (see --per-paper and max)')
