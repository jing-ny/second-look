"""Prepare figure images for scanning from an article PDF (and supplementary PDFs and image files).
usage: prep_pdf_figs.py <dir with *.pdf> <outdir> [max_side=2600]
Takes the images embedded in the article PDF (pdfimages), drops small ones and exact repeats, scales the long side
to max_side; renders PDFs whose name contains 'supp', 'MOESM' or 'mmc' at 200 dpi. Needs poppler (pdfimages, pdftoppm).
Image files (TIFF, JPEG, PNG, GIF, BMP) that the article's XML lists as supplementary material are taken too, as X<n>.png;
of a file with several pages, the first. 16-bit and float grey is stretched to 8 bits and see-through parts are laid on
white, as prep_local.py does. The figure files that the XML lists under <fig> are left out: they are small copies of what
the PDF holds, and each would only match itself there. Without an XML file no image file is taken.
When nothing is kept, the last line begins "nothing to scan:" and says why. Exit code 1 when poppler could read none of the PDFs."""
import sys, os, glob, subprocess, hashlib, re, html
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I does not add the script's folder
from prep_local import to_rgb
Image.MAX_IMAGE_PIXELS = None
src, out = sys.argv[1], sys.argv[2]; side = int(sys.argv[3]) if len(sys.argv) > 3 else 2600
raw = os.path.join(out, '_raw'); os.makedirs(raw, exist_ok=True)
pdfs = sorted(glob.glob(os.path.join(src, '*.pdf'))); failed = []
for k, pdf in enumerate(pdfs):
    supp = re.search(r'supp|MOESM|mmc', os.path.basename(pdf), re.I)
    cmd = ['pdftoppm', '-r', '200', '-png', pdf, os.path.join(raw, f'S{k}')] if supp else ['pdfimages', '-png', pdf, os.path.join(raw, f'p{k}')]
    try: r = subprocess.run(cmd, capture_output=True, text=True, errors='replace')
    except OSError as e: sys.exit(f'{cmd[0]} could not be started: {e}')
    if r.returncode: failed.append(f'{cmd[0]} exit code {r.returncode} on PDF {k}: ' + (r.stderr.strip().splitlines() or [''])[-1][:100])
for f in failed: print(f)
if pdfs and len(failed) == len(pdfs): sys.exit('poppler could read none of the PDFs: ' + failed[-1])
IMG = ('.tif', '.tiff', '.jpg', '.jpeg', '.png', '.gif', '.bmp')
xml = ' '.join(open(x, encoding='utf-8', errors='replace').read() for x in sorted(glob.glob(os.path.join(src, '*.xml'))))
figure = {os.path.basename(h) for f in re.findall(r'(?s)<fig[\s>].*?</fig>', xml) for h in re.findall(r'xlink:href="([^"]+)"', f)}
listed = [os.path.basename(h) for m in re.findall(r'(?s)<supplementary-material\b.*?</supplementary-material>|<media\b[^>]*>', xml)
          for h in re.findall(r'xlink:href="([^"]+)"', m)]
extra = 0
for k, name in enumerate(sorted({h for h in listed if h.lower().endswith(IMG) and h not in figure and os.path.splitext(h)[0] not in figure})):
    f = os.path.join(src, html.unescape(name))       # the XML writes & in a file name as &amp;
    if not os.path.isfile(f): continue
    try: to_rgb(Image.open(f)).save(os.path.join(raw, f'X{k}.png')); extra += 1
    except Exception: print(f'supplementary image file {k} could not be read')
seen, n, small, unread = set(), 0, 0, 0
found = sorted(glob.glob(os.path.join(raw, '*.png')))
for f in found:
    try: im = Image.open(f).convert('RGB')
    except Exception: unread += 1; continue
    if im.width < 600 or im.height < 500: small += 1; continue
    if max(im.size) > side:
        s = side / max(im.size); im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    h = hashlib.md5(im.tobytes()).hexdigest()
    if h in seen: continue
    seen.add(h); im.save(os.path.join(out, os.path.basename(f))); n += 1
print(os.path.basename(os.path.normpath(src)), 'images kept', n, f'({extra} supplementary image files read)' if extra else '')
if not n:
    if not pdfs and not found: why = 'no PDF here'
    elif not found: why = 'the PDF holds no pictures (its figures may be drawn as lines and text, which this pass does not read)'
    elif small == len(found): why = f'the PDF holds {small} pictures, all smaller than 600 x 500 pixels'
    else: why = f'none of the {len(found)} pictures in the PDF could be used ({small} too small, {unread} unreadable)'
    print('nothing to scan:', why)
