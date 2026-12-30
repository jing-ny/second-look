"""Prepare figures from files on this computer: a PDF, a picture, or a folder of them. Nothing is sent anywhere.
usage: prep_local.py <PDF, picture or folder> <outdir> [max_side=3600]
PDF pages that hold a picture are rendered whole at 300 dpi, so the printed labels stay next to the panels. Picture files
(PNG, JPEG, TIFF, BMP) are read as they are; every page of a multi-page TIFF is read, and 16-bit pictures are stretched to
8 bits. The long side is limited to max_side. Folders are read with their subfolders; hidden files are left out.
Writes NNN_<name>.png and sources.json (outdir's parent): what each picture came from, files that could not be read, and
files that are the same picture pixel for pixel (scanned once, but reported). Exit code 1 when nothing could be read."""
import sys, os, json, re, hashlib, subprocess, shutil, tempfile
import numpy as np
from PIL import Image, ImageOps, ImageSequence
Image.MAX_IMAGE_PIXELS = 400_000_000     # large scans are fine; a broken file claiming more is refused
PIC = ('.png', '.jpg', '.jpeg', '.tif', '.tiff', '.bmp'); DPI = 300
MIN_SIDE = 100                           # smaller pictures are icons
MIN_PDF_PICTURE = 40                     # a PDF page counts when it holds a picture at least this many pixels wide and high

def to_rgb(im):
    if im.mode[0] in 'IF':               # 16-bit, 32-bit or float: a plain convert('RGB') would clip to white
        x = np.asarray(im).astype(np.float64); lo, hi = np.nanpercentile(x, (0.1, 99.9))
        return Image.fromarray((np.nan_to_num((x - lo) / max(hi - lo, 1e-9)).clip(0, 1) * 255).astype(np.uint8)).convert('RGB')
    if im.mode in ('RGBA', 'LA', 'PA') or 'transparency' in im.info:
        im = im.convert('RGBA'); return Image.alpha_composite(Image.new('RGBA', im.size, 'white'), im).convert('RGB')
    return im.convert('RGB')

def listed(src, skip):
    """Every PDF and picture under src, in name order, without hidden files and without the output folder."""
    if os.path.isfile(src): return [src]
    out = []
    for r, ds, fs in os.walk(src):
        ds[:] = sorted(d for d in ds if not d.startswith('.') and os.path.realpath(os.path.join(r, d)) != skip)
        out += [os.path.join(r, f) for f in sorted(fs) if not f.startswith('.') and f.lower().endswith(PIC + ('.pdf',))]
    return out

def pdf_pages(pdf, tmp):
    """Yield (page number, picture) for every page that holds a picture."""
    if not (shutil.which('pdfimages') and shutil.which('pdftoppm')): raise RuntimeError('PDFs need poppler (see the README)')
    r = subprocess.run(['pdfimages', '-list', pdf], capture_output=True, text=True, errors='replace')
    if r.returncode: raise RuntimeError('the PDF could not be opened (damaged, or locked with a password)')
    rows = [l.split() for l in r.stdout.splitlines()[2:]]
    pages = sorted({int(w[0]) for w in rows if len(w) > 4 and w[2] == 'image' and min(int(w[3]), int(w[4])) >= MIN_PDF_PICTURE})
    for p in pages:
        base = os.path.join(tmp, 'page')
        r = subprocess.run(['pdftoppm', '-r', str(DPI), '-f', str(p), '-l', str(p), '-singlefile', '-png', pdf, base], capture_output=True)
        if r.returncode or not os.path.exists(base + '.png'): raise RuntimeError(f'page {p} could not be drawn')
        with Image.open(base + '.png') as im: yield p, im.convert('RGB')
        os.remove(base + '.png')

def pictures(path, tmp):
    if path.lower().endswith('.pdf'): yield from pdf_pages(path, tmp); return
    with Image.open(path) as im:
        n = getattr(im, 'n_frames', 1)
        for k, fr in enumerate(ImageSequence.Iterator(im)): yield (k + 1 if n > 1 else None), ImageOps.exif_transpose(to_rgb(fr))

def main():
    src, out = os.path.abspath(sys.argv[1]), sys.argv[2]; side = int(sys.argv[3]) if len(sys.argv) > 3 else 3600
    os.makedirs(out, exist_ok=True); skip = os.path.realpath(os.path.dirname(os.path.dirname(os.path.abspath(out))))
    pics, problems, same, seen = [], [], [], {}
    root = src if os.path.isdir(src) else os.path.dirname(src)
    files = listed(src, skip)
    with tempfile.TemporaryDirectory() as tmp:
        for path in files:
            rel = os.path.relpath(path, root); got = 0
            try:
                for page, im in pictures(path, tmp):
                    got += 1; name = rel + (f', page {page}' if page else '')
                    if min(im.size) < MIN_SIDE: problems.append(dict(file=name, why=f'smaller than {MIN_SIDE} pixels, left out')); continue
                    h = hashlib.sha256(repr(im.size).encode() + im.tobytes()).hexdigest()
                    if h in seen: same.append([seen[h], name]); continue
                    seen[h] = name
                    if max(im.size) > side: im.thumbnail((side, side), Image.LANCZOS)
                    stem = re.sub(r'[^A-Za-z0-9]+', '-', os.path.splitext(rel)[0]).strip('-')[:40] or 'picture'
                    png = f'{len(pics) + 1:03d}_{stem}{f"_page{page}" if page else ""}.png'
                    im.save(os.path.join(out, png)); pics.append(dict(png=png, file=rel, page=page, name=name, path=path))
                if not got: problems.append(dict(file=rel, why='no picture found in it'))
            except Exception as e:
                why = str(e) if isinstance(e, RuntimeError) else f'could not be read ({type(e).__name__})'
                problems.append(dict(file=rel, why=why))
    json.dump(dict(input=os.path.basename(src), files=len(files), pictures=pics, problems=problems, same=same),
              open(os.path.join(os.path.dirname(os.path.abspath(out)), 'sources.json'), 'w'), indent=1)
    for p in problems: print(f"warning: {p['file']}: {p['why']}", file=sys.stderr)
    n = lambda k, word: f'{k} {word}' + ('' if k == 1 else 's')
    print(f"{n(len(files), 'file')}, {n(len(pics), 'picture')}")
    if not pics: sys.exit('No pictures to scan: give a PDF, a picture (PNG, JPEG, TIFF, BMP) or a folder of them.')

if __name__ == '__main__': main()
