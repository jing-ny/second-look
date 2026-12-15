"""Draw the three example pictures for site/index.html from computer-generated textures. No real paper is used.

The made-up figure has four panels. Panel D is panel A turned 90 degrees and enlarged 1.18x, printed under a different
label. The figure is saved once as JPEG, like a published figure, before anything is measured.

usage: python site/make_figures.py            (writes site/img/*.jpg and prints the numbers quoted on the page)
needs: numpy, Pillow
"""
import io, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'img')
N, BIG = 200, 236                      # panel size; D is enlarged to 236 px (1.18x)
RED, BLUE = (214, 40, 40), (36, 92, 200)


def font(size):
    try:
        return ImageFont.load_default(size=size)
    except TypeError:                  # Pillow < 10.1
        return ImageFont.load_default()


def texture(seed, n=N):
    """Blurry coloured dots on grey, with a little noise: looks like a stained tissue section, carries no meaning."""
    r = np.random.default_rng(seed)
    im = Image.new('RGB', (n, n), (205, 205, 205)); d = ImageDraw.Draw(im)
    for _ in range(130):
        c = tuple(int(v) for v in r.integers(40, 230, 3)); x, y = (int(v) for v in r.integers(0, n, 2)); s = int(r.integers(3, 13))
        d.ellipse((x - s, y - s, x + s, y + s), fill=c)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), float) + r.normal(0, 4, (n, n, 3))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def build_figure():
    a = texture(11)
    d = a.transpose(Image.Transpose.ROTATE_270).resize((BIG, BIG), Image.Resampling.BICUBIC)   # 90 degrees clockwise, enlarged
    panels = {'A': (a, 'Group 1, day 0'), 'B': (texture(12), 'Group 1, day 7'),
              'C': (texture(13), 'Group 2, day 0'), 'D': (d, 'Group 2, day 7')}
    fig = Image.new('RGB', (600, 640), 'white'); dr = ImageDraw.Draw(fig); boxes = {}
    spots = {'A': (40, 40), 'B': (330, 40), 'C': (40, 360), 'D': (330, 342)}
    for k, (im, label) in panels.items():
        x, y = spots[k]; fig.paste(im, (x, y)); w = im.size[0]; boxes[k] = (x, y, x + w, y + w)
        dr.text((x, y - 28), k, fill='black', font=font(22))
        dr.text((x, y + w + 6), label, fill='black', font=font(17))
    buf = io.BytesIO(); fig.save(buf, 'JPEG', quality=80)                                         # as published
    return Image.open(io.BytesIO(buf.getvalue())).convert('RGB'), boxes, {k: v[1] for k, v in panels.items()}


def boxed(fig, boxes, width=4):
    f = fig.copy(); dr = ImageDraw.Draw(f)
    dr.rectangle(boxes['A'], outline=RED, width=width); dr.rectangle(boxes['D'], outline=BLUE, width=width)
    return f


def tile(im, title, w):
    t = Image.new('RGB', (w, im.size[1] + 40), 'white'); t.paste(im, ((w - im.size[0]) // 2, 36))
    ImageDraw.Draw(t).text((8, 6), title, fill='black', font=font(18)); return t


def main():
    os.makedirs(OUT, exist_ok=True)
    fig, boxes, labels = build_figure()

    # 1. the match the scripts report
    boxed(fig, boxes).save(os.path.join(OUT, 'match.jpg'), quality=82, optimize=True)

    # 2. overlay: A turned and enlarged onto D, D itself, and their difference
    a, d = fig.crop(boxes['A']), fig.crop(boxes['D'])
    a_on_d = a.transpose(Image.Transpose.ROTATE_270).resize(d.size, Image.Resampling.BICUBIC)
    m = 6                                                       # leave out the panel edges, where JPEG blurs into the white page
    x = np.asarray(a_on_d.convert('L'), float)[m:-m, m:-m]; y = np.asarray(d.convert('L'), float)[m:-m, m:-m]
    zncc = float(((x - x.mean()) * (y - y.mean())).mean() / (x.std() * y.std())); mad = float(np.abs(x - y).mean())
    diff = np.full(np.asarray(d.convert('L')).shape, 255, np.uint8)
    diff[m:-m, m:-m] = np.clip(255 - 4 * np.abs(x - y), 0, 255).astype(np.uint8)   # darkened 4x so small differences show
    w = BIG + 16
    row = [tile(a_on_d, 'A, turned and enlarged', w), tile(d, 'D as printed', w),
           tile(Image.fromarray(diff).convert('RGB'), 'Difference (white = same)', w)]
    ov = Image.new('RGB', (sum(t.size[0] for t in row) + 20, row[0].size[1]), 'white'); xo = 0
    for t in row: ov.paste(t, (xo, 0)); xo += t.size[0] + 10
    ov.save(os.path.join(OUT, 'overlay.jpg'), quality=82, optimize=True)

    # 3. context card: the whole figure, then a closer view of each panel with its printed label
    whole = boxed(fig, boxes, 6); whole.thumbnail((420, 448))
    def near(k, col):
        x0, y0, x1, y1 = boxes[k]; c = fig.crop((max(0, x0 - 30), max(0, y0 - 34), min(fig.size[0], x1 + 30), min(fig.size[1], y1 + 32)))
        ImageDraw.Draw(c).rectangle((x0 - max(0, x0 - 30), y0 - max(0, y0 - 34), x1 - max(0, x0 - 30), y1 - max(0, y0 - 34)), outline=col, width=4)
        return c
    na, nd = near('A', RED), near('D', BLUE)
    card = Image.new('RGB', (na.size[0] + nd.size[0] + 30, whole.size[1] + max(na.size[1], nd.size[1]) + 30), 'white')
    card.paste(whole, ((card.size[0] - whole.size[0]) // 2, 6))
    card.paste(na, (6, whole.size[1] + 22)); card.paste(nd, (na.size[0] + 24, whole.size[1] + 22))
    card.save(os.path.join(OUT, 'card.jpg'), quality=82, optimize=True)

    print(f"panel D = panel A turned 90 degrees, enlarged {BIG / N:.2f}x")
    print(f"correlation over the overlap {zncc:.3f}; mean grey difference {mad:.1f} of 255")
    print(f"labels: A '{labels['A']}', D '{labels['D']}'")


if __name__ == '__main__':
    main()
