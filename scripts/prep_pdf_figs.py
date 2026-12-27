"""Prepare figure images for scanning from an article PDF (and supplementary PDFs).
usage: prep_pdf_figs.py <dir with *.pdf> <outdir> [max_side=2600]
Takes the images embedded in the article PDF (pdfimages), drops small ones and exact repeats, scales the long side
to max_side; renders PDFs whose name contains 'supp', 'MOESM' or 'mmc' at 200 dpi. Needs poppler (pdfimages, pdftoppm).
When nothing is kept, the last line begins "nothing to scan:" and says why. Exit code 1 when poppler could read none of the PDFs."""
import sys, os, glob, subprocess, hashlib, re
from PIL import Image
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
print(os.path.basename(os.path.normpath(src)), 'images kept', n)
if not n:
    if not pdfs: why = 'no PDF here'
    elif not found: why = 'the PDF holds no pictures (its figures may be drawn as lines and text, which this pass does not read)'
    elif small == len(found): why = f'the PDF holds {small} pictures, all smaller than 600 x 500 pixels'
    else: why = f'none of the {len(found)} pictures in the PDF could be used ({small} too small, {unread} unreadable)'
    print('nothing to scan:', why)
