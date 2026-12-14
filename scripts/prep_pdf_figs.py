"""Prepare figure images for scanning from an article PDF (and supplementary PDFs).
usage: prep_pdf_figs.py <dir with *.pdf> <outdir> [max_side=2600]
Takes the images embedded in the article PDF (pdfimages), drops small ones and exact repeats, scales the long side
to max_side; renders PDFs whose name contains 'supp', 'MOESM' or 'mmc' at 200 dpi. Needs poppler (pdfimages, pdftoppm)."""
import sys, os, glob, subprocess, hashlib, re
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
src, out = sys.argv[1], sys.argv[2]; side = int(sys.argv[3]) if len(sys.argv) > 3 else 2600
raw = os.path.join(out, '_raw'); os.makedirs(raw, exist_ok=True)
for k, pdf in enumerate(sorted(glob.glob(os.path.join(src, '*.pdf')))):
    if re.search(r'supp|MOESM|mmc', os.path.basename(pdf), re.I):
        subprocess.run(['pdftoppm', '-r', '200', '-png', pdf, os.path.join(raw, f'S{k}')], check=False)
    else:
        subprocess.run(['pdfimages', '-png', pdf, os.path.join(raw, f'p{k}')], check=False)
seen, n = set(), 0
for f in sorted(glob.glob(os.path.join(raw, '*.png'))):
    try: im = Image.open(f).convert('RGB')
    except Exception: continue
    if im.width < 600 or im.height < 500: continue
    if max(im.size) > side:
        s = side / max(im.size); im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    h = hashlib.md5(im.tobytes()).hexdigest()
    if h in seen: continue
    seen.add(h); im.save(os.path.join(out, os.path.basename(f))); n += 1
print(os.path.basename(os.path.normpath(src)), 'images kept', n)
