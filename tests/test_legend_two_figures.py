"""Two figures on one page, plain route (#22): the caption is chosen by the panel's place on the page.
Part 1 stubs the calls out. Part 2 writes a small PDF (made-up text, no paper), makes the positioned call fail as
poppler 26.04 does on some PDFs, and runs the real pdfinfo and pdftotext; it is skipped when poppler is not installed.
run: python tests/test_legend_two_figures.py"""
import os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import pdf_legend as pl
FAIL = (134, '', 'std::out_of_range'); REAL = pl.run
BOX = 'Page    3 size:   612 x 792 pts\nPage    3 rot:  {}\nPage    3 MediaBox:     0.00     0.00   612.00   792.00\n'
NEAR, FIRST = 'caption nearest the panel', 'first caption on the page'


def stub(page, info=(0, BOX.format(0), ''), cut_fails=False):
    """page: [(y in points, line)]. A cut call gets the lines inside its cut, as pdftotext gives them."""
    calls = []
    def run(cmd):
        calls.append(cmd)
        if cmd[0] == 'pdfinfo': return info
        if cmd[1] == '-bbox-layout': return FAIL
        if '-y' not in cmd: return 0, '\n'.join(l for _, l in page) + '\n', ''
        if cut_fails: return FAIL
        y, h = int(cmd[cmd.index('-y') + 1]), int(cmd[cmd.index('-H') + 1])
        return 0, '\n'.join(l for v, l in page if y <= v < y + h) + '\n', ''
    pl.run = run; return calls


TWO = [(30, 'Journal header'), (31, ''), (300, 'Figure 2. Upper legend.'), (312, '(A) Cells.'), (320, ''),
       (700, 'Fig. 3 Lower legend.'), (712, '(B) Blot.'), (720, '')]
ONE = [(30, 'Journal header'), (31, ''), (300, 'Figure 2. Only legend.'), (312, 'Fig. 2B shows the blot.'), (320, ''), (700, 'Body.')]


def stubbed():
    for y, want in ((250, 'Figure 2. Upper legend. (A) Cells.'), (600, 'Fig. 3 Lower legend. (B) Blot.'), (760, 'Fig. 3 Lower legend. (B) Blot.')):
        stub(TWO); h, t = pl.legend('x.pdf', 3, y_frac=y / 792)
        assert t == want and NEAR in h, (y, h, t)
    stub(TWO); h, t = pl.legend('x.pdf', 3); assert FIRST in h and t.startswith('Figure 2.'), (h, t)    # place unknown: as before
    c = stub(ONE); h, t = pl.legend('x.pdf', 3, y_frac=.8)                                                 # one figure: as before
    assert FIRST in h and t.startswith('Figure 2. Only') and len(c) == 2, (h, t, c)
    for kw in (dict(info=(127, '', 'not found')), dict(info=(0, 'no boxes', '')), dict(cut_fails=True)):  # no height or no cut: as before
        stub(TWO, **kw); h, t = pl.legend('x.pdf', 3, y_frac=600 / 792); assert FIRST in h and t.startswith('Figure 2.'), (kw, h, t)
    stub(TWO, info=(0, BOX.format(90), '')); assert pl.page_height('x.pdf', 3) == 612                       # rotated page
    print('ok: with two figures on a page the plain route takes the caption nearest the panel; otherwise nothing changes')


def make_pdf(path, lines, rot=0, H=792):
    """One page of Helvetica text; lines: [(x, y from the top, text)]."""
    body = '\n'.join(f'BT /F1 10 Tf {x} {H - y} Td ({t}) Tj ET' for x, y, t in lines).encode()
    obj = [b'<</Type/Catalog/Pages 2 0 R>>', b'<</Type/Pages/Kids[3 0 R]/Count 1>>',
           f'<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 {H}]/Rotate {rot}/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>'.encode(),
           b'<</Length %d>>stream\n%s\nendstream' % (len(body), body), b'<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>']
    out, at = b'%PDF-1.4\n', []
    for i, o in enumerate(obj, 1): at.append(len(out)); out += b'%d 0 obj%s endobj\n' % (i, o)
    x = len(out); out += b'xref\n0 6\n0000000000 65535 f \n' + b''.join(b'%010d 00000 n \n' % a for a in at)
    open(path, 'wb').write(out + b'trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n' % x)


def real():
    if not (shutil.which('pdftotext') and shutil.which('pdfinfo')): print('skipped the real calls: poppler is not installed'); return
    pl.run = lambda cmd: FAIL if '-bbox-layout' in cmd else REAL(cmd)
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, 'two.pdf')
        make_pdf(f, [(50, 30, 'Journal header'), (50, 300, 'Figure 2. Upper legend.'), (50, 312, 'Upper, second line.'),
                     (50, 700, 'Figure 3. Lower legend.'), (50, 712, 'Lower, second line.')])
        for y, want in ((250, 'Figure 2. Upper legend. Upper, second line.'), (600, 'Figure 3. Lower legend. Lower, second line.'),
                        (770, 'Figure 3. Lower legend. Lower, second line.')):
            h, t = pl.legend(f, 1, y_frac=y / 792); assert t == want and NEAR in h, (y, h, t)
        assert pl.page_height(f, 1) == 792
    print('ok: the same with the real pdfinfo and pdftotext on a made-up page')


if __name__ == '__main__': stubbed(); real()
