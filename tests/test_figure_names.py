"""figure_names.py gives each scanned picture the label and caption of the figure file it matches, and context_card.py
carries them to the card and to cards.json.   Run: python tests/test_figure_names.py   (no network, no poppler)"""
import json, os, subprocess, sys, tempfile
import numpy as np, cv2
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts')
# <fig-count> comes before the figures in real files and must not be read as a figure; one href has no extension
XML = '''<article xmlns:xlink="http://www.w3.org/1999/xlink"><counts><fig-count count="2"/></counts>
<table-wrap><label>Table 1</label></table-wrap>
<fig id="abs" fig-type="graphical"><graphic xlink:href="art-ga1.jpg"/></fig>
<fig id="F1"><label>Figure 1</label><caption><title>Made up.</title><p>Cells &amp; <italic>more</italic> cells.</p></caption><graphic xlink:href="art-g001.jpg"/></fig>
<fig id="F2"><label>Figure 2</label><caption><p>Another one.</p></caption><graphic xlink:href="art-g002"/></fig>
<fig id="F3"><label>Figure 3</label><caption><p>Twin.</p></caption><graphic xlink:href="art-g003.jpg"/></fig>
<fig id="F8"><label>Figure 8</label><caption><p>The same file again.</p></caption><graphic xlink:href="art-g008.jpg"/></fig>
<fig id="F9"><label>Figure 9</label><caption><p>Two rows.</p></caption><graphic xlink:href="art-g009.jpg"/></fig>
<fig id="F10"><label>Figure 10</label><caption><p>One of the rows again.</p></caption><graphic xlink:href="art-g010.jpg"/></fig></article>'''

def picture(seed, w, h):
    """Soft coloured blobs: a picture that keeps its look when made small."""
    r = np.random.default_rng(seed); im = cv2.resize(r.integers(0, 255, (h // 60, w // 60, 3), dtype=np.uint8), (w, h), interpolation=cv2.INTER_CUBIC)
    return im

def panels(seed, w=1800, h=600):
    """A row of three textured panels on white with a letter over each: detail that matching points can hold on to."""
    r = np.random.default_rng(seed); im = np.full((h, w, 3), 255, np.uint8)
    for k in range(3):
        g = cv2.GaussianBlur(r.normal(0, 1, (460, 520, 3)).astype(np.float32), (0, 0), 6); g = np.uint8(np.clip(120 + 50 * g / g.std(), 0, 255))
        for _ in range(40): cv2.circle(g, (int(r.integers(520)), int(r.integers(460))), int(r.integers(8, 20)), tuple(int(v) for v in r.integers(0, 255, 3)), -1)
        im[110:570, 40 + k * 590:560 + k * 590] = g; cv2.putText(im, 'ABC'[k], (45 + k * 590, 80), cv2.FONT_HERSHEY_SIMPLEX, 2.2, (0, 0, 0), 5)
    return im

def run(*a):
    r = subprocess.run([sys.executable, '-I', *a], capture_output=True, text=True); assert r.returncode == 0, r.stderr
    return r.stdout

def main():
    with tempfile.TemporaryDirectory() as d:
        src, work = os.path.join(d, 'data', 'P1'), os.path.join(d, 'work'); pics = os.path.join(work, 'P1', 'in'); os.makedirs(src); os.makedirs(pics)
        one, two, other, twin = picture(1, 1800, 1200), picture(2, 1500, 1500), picture(3, 1800, 1200), picture(4, 1600, 1200)
        for name, im in (('art-ga1.jpg', one), ('art-g001.jpg', one), ('art-g002.jpg', two), ('art-g003.jpg', twin), ('art-g008.jpg', twin)):               # the bucket's figure files: small JPEG copies
            cv2.imwrite(os.path.join(src, name), cv2.resize(im, None, fx=0.4, fy=0.4, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 70])
        for name, im in (('p0-000.png', one), ('p0-001.png', two), ('p0-002.png', other), ('p0-003.png', one[:, :900]), ('p0-004.png', twin)):   # p0-003: half of figure 1; p0-004: two figure files hold it
            cv2.imwrite(os.path.join(pics, name), im)
        # a figure of two rows that the PDF holds as two pictures (#91); its second row is in Figure 10 as well
        top, low, third = panels(11), panels(12), panels(13); nine, ten = np.vstack([top, low]), np.vstack([low, third])
        for name, im in (('art-g009.jpg', nine), ('art-g010.jpg', ten)): cv2.imwrite(os.path.join(src, name), cv2.resize(im, None, fx=0.4, fy=0.4, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 70])
        wide = np.full((1500, 2300, 3), 255, np.uint8); wide[150:1350, 250:2050] = nine
        for name, im in (('p1-000.png', top), ('p1-001.png', low), ('p1-002.png', wide), ('p1-003.png', panels(14)), ('p1-004.png', cv2.flip(top, 1)), ('p1-005.png', cv2.rotate(top, cv2.ROTATE_180))):
            cv2.imwrite(os.path.join(pics, name), im)
        out = os.path.join(work, 'P1', 'figures.json')
        said = run(os.path.join(S, 'figure_names.py'), src, pics, out)
        assert json.load(open(out)) == {} and '0 of 11' in said, f'without an XML file nothing is named: {said}'
        open(os.path.join(src, 'P1.xml'), 'w').write(XML)
        run(os.path.join(S, 'figure_names.py'), src, pics, out); got = json.load(open(out, encoding='utf-8'))
        assert sorted(got) == ['p0-000.png', 'p0-001.png', 'p0-003.png', 'p0-004.png', 'p1-000.png', 'p1-001.png', 'p1-002.png'], \
            f'whole figures, pieces and a figure with wide margins are named; other pictures, a mirrored and a turned one are not: {sorted(got)}'
        assert got['p1-000.png']['label'] == 'Figure 9' and got['p1-000.png']['caption'] == 'Two rows.' and 'also' not in got['p1-000.png'] and got['p1-000.png']['inside'] > 0.95, got['p1-000.png']
        assert got['p1-002.png']['label'] == 'Figure 9' and 'also' not in got['p1-002.png'] and got['p1-002.png']['inside'] < 0.8, f'other margins: {got["p1-002.png"]}'
        assert sorted(got['p1-001.png']['label'].split(' or ')) == ['Figure 10', 'Figure 9'] and len(got['p1-001.png']['also']) == 1, f'a piece that two figures hold gets both labels: {got["p1-001.png"]}'
        assert got['p0-003.png']['label'] == 'Figure 1' and 'points' in got['p0-003.png'] and 'points' not in got['p0-000.png'], 'half of figure 1 is named by its place; a whole figure as before'
        t = got['p0-004.png']
        assert t['label'] == 'Figure 3 or Figure 8' and [f['label'] for f in t['also']] == ['Figure 8'] and 'also' not in got['p0-000.png'], \
            f'two figure files that are the same picture: both labels are given, neither is chosen: {t}'
        # a graphical abstract without a label holds the same picture as Figure 1: the label is 'Figure 1', not 'Figure 1 or '
        assert got['p0-000.png']['label'] == 'Figure 1' and got['p0-000.png']['caption'] == 'Made up. Cells & more cells.', got['p0-000.png']
        assert got['p0-001.png']['label'] == 'Figure 2' and got['p0-001.png']['figure_file'] == 'art-g002.jpg', got['p0-001.png']
        # the card and cards.json
        pair = dict(paper='P1', a='p0-000.png', box_a=[100, 100, 500, 400], b='p0-002.png', box_b=[200, 200, 600, 500],
                    inliers=50, scale=1.0, angle=0.0, zncc=0.99, overlap_share=0.9, moved=False)
        tj = os.path.join(d, 't.json'); json.dump(dict(tier1=[pair]), open(tj, 'w')); cards = os.path.join(d, 'cards'); os.makedirs(cards)
        run(os.path.join(S, 'context_card.py'), tj, work, cards)
        c = json.load(open(os.path.join(cards, 'cards.json')))[0]
        assert c.get('figure_a') == 'Figure 1' and c.get('caption_a', '').startswith('Made up.'), f'the first panel has its figure label and caption: {c}'
        assert 'figure_b' not in c and 'caption_b' not in c, 'a picture that matched no figure file gets no label'
        os.remove(out); run(os.path.join(S, 'context_card.py'), tj, work, cards)
        c = json.load(open(os.path.join(cards, 'cards.json')))[0]
        assert 'figure_a' not in c, 'without figures.json the card is as before'
    print('ok: whole figures, pieces of a figure and a figure with other margins are named; an unrelated picture, a mirrored and a turned piece are not; '
          'a picture or a piece that two figure files hold gives both labels; an unlabelled copy of a figure does not change its label; fig-count is not a figure; '
          'label and caption reach cards.json; nothing without XML or without figures.json')

if __name__ == '__main__': main()
