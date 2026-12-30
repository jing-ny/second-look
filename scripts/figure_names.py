"""Which figure of the article is each scanned picture? Label and caption from the article's XML.
usage: figure_names.py <article dir with the XML and the figure files> <dir of scanned pictures> <out json>
The XML ties each figure file to its <fig>: a label ("Figure 4") and a caption. The pictures that are scanned come out of
the PDF and carry no figure number, so each is compared with the figure files as a small grey thumbnail and takes the label
of the one it matches: correlation at least MIN_R and nearly the same shape. A picture that matches no figure file gets no
entry (a figure that the PDF holds in pieces, a supplementary page, a logo). Nothing is guessed from the order of pages.
When a second figure file with another label matches within TIE of the best, the label names both ("Figure 3 or Figure 8")
and `also` holds the other entries: two figure files that are the same picture cannot be told apart here.
Writes {picture file: {label, caption, figure_file, r[, also]}}; an empty object when there is no XML or no figure file.
The idea of keeping label and caption beside each picture is from fetchpdf (MIT) by The Metascience Observatory."""
import sys, os, re, glob, json, html
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
MIN_R, SHAPE, T, TIE = 0.9, 0.08, 48, 0.01   # thumbnail correlation; allowed difference in width/height ratio; thumbnail side; two files this close are both named
IMG = ('.jpg', '.jpeg', '.png', '.gif', '.tif', '.tiff', '.bmp')

def text(x): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x))).strip()

def figures(xml):
    """[(label, caption, [href, ...])] for every <fig> of the XML, in order."""
    out = []
    for f in re.findall(r'(?s)<fig[\s>].*?</fig>', xml):
        lab = re.search(r'(?s)<label>(.*?)</label>', f); cap = re.search(r'(?s)<caption>(.*?)</caption>', f)
        out.append((text(lab.group(1)) if lab else '', text(cap.group(1)) if cap else '', [os.path.basename(h) for h in re.findall(r'xlink:href="([^"]+)"', f)]))
    return out

def thumb(path):
    im = Image.open(path).convert('L'); v = np.asarray(im.resize((T, T), Image.BILINEAR), np.float32).ravel()
    return im.width / im.height, v - v.mean()

def main(src, pics, out):
    xml = ' '.join(open(x, encoding='utf-8', errors='replace').read() for x in sorted(glob.glob(os.path.join(src, '*.xml'))))
    files = {os.path.splitext(n)[0]: n for n in sorted(os.listdir(src)) if n.lower().endswith(IMG)} if os.path.isdir(src) else {}
    known = []
    for label, caption, hrefs in figures(xml):
        for h in hrefs:
            n = h if os.path.isfile(os.path.join(src, h)) else files.get(os.path.splitext(h)[0]) or files.get(h)   # the XML often leaves the extension out
            if not n: continue
            try: known.append((label, caption, n) + thumb(os.path.join(src, n)))
            except Exception: pass
    names = {}
    for p in sorted(glob.glob(os.path.join(pics, '*.png'))):
        try: shape, v = thumb(p)
        except Exception: continue
        fits = []
        for label, caption, n, s, w in known:
            if abs(shape / s - 1) > SHAPE: continue
            d = float(np.linalg.norm(v) * np.linalg.norm(w)); r = float(v @ w) / d if d else 0.0
            if r >= MIN_R: fits.append(dict(label=label, caption=caption, figure_file=n, r=round(r, 3)))
        if not fits: continue
        fits.sort(key=lambda f: -f['r'])                       # sorted() keeps the XML's order among equals
        top = fits[0]['r']; tied = [f for f in fits if top - f['r'] <= TIE]
        best = next((f for f in tied if f['label']), fits[0])  # a figure file without a label (a graphical abstract) gives way
        near = [f for f in tied if f['label'] and f['label'] != best['label']]
        if near:                                               # two figure files are the same picture: say both, choose neither
            best = dict(best, label=' or '.join([best['label']] + [f['label'] for f in near]), also=[dict(f) for f in near])
        names[os.path.basename(p)] = best
    json.dump(names, open(out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print(f'{len(names)} of {len(glob.glob(os.path.join(pics, "*.png")))} pictures named, from {len(known)} figure files')

if __name__ == '__main__':
    if len(sys.argv) != 4: sys.exit(__doc__.split('\n')[1])
    main(*sys.argv[1:])
