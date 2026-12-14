"""Contact sheet of scan hit pictures for review by eye.
usage: hit_sheet.py <scan outdir with pNNN.png or hitNN.png> <out prefix> [per_sheet=12] [cols=3]"""
import sys, glob, os
from PIL import Image, ImageDraw
src, out = sys.argv[1], sys.argv[2]
per = int(sys.argv[3]) if len(sys.argv) > 3 else 12; cols = int(sys.argv[4]) if len(sys.argv) > 4 else 3
fs = sorted(glob.glob(os.path.join(src, 'p[0-9]*.png')) + glob.glob(os.path.join(src, 'hit[0-9]*.png')))
W, H = 640, 300
for k in range(0, len(fs), per):
    part = fs[k:k+per]; rows = (len(part) + cols - 1) // cols
    S = Image.new('RGB', (cols * W, rows * H), 'white')
    for i, f in enumerate(part):
        im = Image.open(f).convert('RGB'); im.thumbnail((W - 6, H - 20))
        x, y = (i % cols) * W, (i // cols) * H
        S.paste(im, (x + 3, y + 18)); ImageDraw.Draw(S).text((x + 4, y + 3), os.path.basename(f), fill='red')
    S.save(f'{out}{k // per}.jpg', quality=88); print(f'{out}{k // per}.jpg', S.size)
