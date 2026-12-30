"""A pointer caption ("Figure 4. (See legend on next page.)") is replaced only by the next page's caption of the same
figure, and that caption's text stops where another figure's caption starts (review of #34). Both pdftotext routes are
stubbed out; no PDFs, no poppler needed.
run: python tests/test_legend_identity.py"""
import os, sys
from xml.sax.saxutils import escape
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import pdf_legend as pl

FAIL = (134, '', 'std::out_of_range')
STUB = 'Figure 4. (See legend on next page.)'


def bbox(flows, height=792):
    """flows: [[(yMin, text), ...], ...] -> pdftotext -bbox-layout output."""
    out = [f'<doc><page width="612.0" height="{height}.0">']
    for fl in flows:
        out.append('<flow>')
        for y, t in fl:
            words = ''.join(f'<word>{escape(w)}</word>' for w in t.split())
            out.append(f'<block xMin="50" yMin="{y}" xMax="500" yMax="{y + 10}"><line>{words}</line></block>')
        out.append('</flow>')
    out.append('</page></doc>')
    return '\n'.join(out)


def plain(top_lines, low_lines=()):
    """top_lines go first (inside the top 40%), then padding, then low_lines."""
    return '\n'.join(['Journal header', ''] + list(top_lines) + [''] + ['Body text.'] * 20 + [''] + list(low_lines)) + '\n'


def run_pages(p5, p6):
    """p5, p6: (bbox result, plain result) for pages 5 and 6."""
    def run(cmd):
        pg = int(cmd[cmd.index('-f') + 1])
        b, p = {5: p5, 6: p6}.get(pg, (FAIL, (1, '', 'no such page')))
        return b if cmd[1] == '-bbox-layout' else p
    pl.run = run


def stub_page_bbox(stub=STUB):
    return (0, bbox([[(40, 'Journal header'), (740, stub)]]), ''), None


def stub_page_plain(stub=STUB):
    return FAIL, (0, 'Journal header\n\n' + stub + '\n\nBody.\n', '')


n = 0
def check(name, stub, next_top, want, next_low=(), flows=None):
    """want: the legend text expected, or None for 'pointer kept'. Run on the bbox route and on the plain route."""
    global n
    keep = stub
    # bbox route: page 6 blocks at the top (y 60, 80, ...) in one flow, or as given
    fl = flows if flows is not None else [[(20, 'Journal header')] + [(60 + 20 * k, t) for k, t in enumerate(next_top)]
                                           + [(600 + 20 * k, t) for k, t in enumerate(next_low)]]
    run_pages(stub_page_bbox(stub), ((0, bbox(fl), ''), None))
    got = pl.legend('x.pdf', 5)[1]
    assert got == (want if want is not None else keep), (name, 'bbox', got)
    n += 1
    if flows is None:                                  # plain route: one line per block, same order
        run_pages(stub_page_plain(stub), (FAIL, (0, plain(next_top, next_low), '')))
        got = pl.legend('x.pdf', 5)[1]
        assert got == (want if want is not None else keep), (name, 'plain', got)
        n += 1


def main():
    # figure identity
    fid = pl.figure_id
    assert fid('Figure 4. Legend') == fid('Fig. 4 Legend') == fid('FIG. 4') == ('main', 4, '')
    assert fid('Fig. S4 x') == fid('S4 Fig. x') == fid('Suppl. Fig. 4 x') == fid('Supplementary Figure 4. x') == ('supplementary', 4, '')
    assert fid('Extended Data Fig. 4 x') == ('extended data', 4, '') and fid('Appendix Figure 4 x') == ('appendix', 4, '')
    assert fid('Figure 4A. x') == ('main', 4, 'a') and fid('Figure 40 x') == ('main', 40, '')
    assert fid('(See figure on previous page.) Fig. 4 x') == ('main', 4, '') and fid('Body text') is None

    # another figure's caption: the pointer is kept
    for other in ('Figure 5. Next', 'Figure 40. Next', 'Figure S4. Next', 'Supplementary Figure 4. Next',
                  'Extended Data Figure 4. Next', 'Appendix Figure 4. Next', 'Figure 4A. Next'):
        check(other, STUB, [other], None)
    # the same figure under another spelling: replaced
    check('Fig. 4', STUB, ['Fig. 4 Next page legend'], 'Fig. 4 Next page legend')
    check('FIGURE 4', STUB, ['FIGURE 4 | Next page legend'], 'FIGURE 4 | Next page legend')
    for spelling in ('Fig. S4 Legend', 'S4 Fig. Legend', 'Suppl. Fig. 4 Legend', 'Supplementary Figure 4. Legend'):
        check('supp ' + spelling, 'Supplementary Figure 4. (See legend on next page.)', [spelling], spelling)
    check('extended', 'Extended Data Fig. 4 (see legend overleaf)', ['Extended Data Figure 4. Legend'], 'Extended Data Figure 4. Legend')
    check('extended vs main', 'Extended Data Fig. 4 (see legend overleaf)', ['Figure 4. Legend'], None)
    # several captions on the next page
    check('5 then 4', STUB, ['Figure 5. Five', 'Figure 4. Four'], 'Figure 4. Four')
    check('4 then 5, same flow', STUB, ['Figure 4. Four', '(A) Blot.', 'Figure 5. Five', '(A) Cells.'], 'Figure 4. Four (A) Blot.')
    check('two of figure 4', STUB, ['Figure 4. One', 'Fig. 4 Two'], None)
    check('a line naming a panel of the same figure does not end it', STUB, ['Figure 4. Four', 'Fig. 4B shows the blot.'], 'Figure 4. Four Fig. 4B shows the blot.')
    # position: the match must start in the top 40%
    check('match low, other on top', STUB, ['Figure 5. Five'], None, next_low=['Figure 4. Four'])
    check('match low only', STUB, [], None, next_low=['Figure 4. Four'])
    # captions in separate flows (bbox route only)
    check('separate flows', STUB, None, 'Figure 4. Four (A) Blot.',
          flows=[[(20, 'Journal header'), (60, 'Figure 5. Five')], [(80, 'Figure 4. Four'), (100, '(A) Blot.'), (120, 'Figure 6. Six')]])
    # BMC back-pointer and identity together
    check('bmc same', STUB, ['(See figure on previous page.) Fig. 4 Legend'], 'Fig. 4 Legend')
    check('bmc other', STUB, ['(See figure on previous page.) Fig. 5 Legend'], None)
    # the next page's caption is itself a pointer: keep ours
    check('pointer to pointer', STUB, ['Figure 4. (Legend continued on next page.)'], None)

    # unchanged: a page with no caption at all still takes the top caption of the next page (no number to compare)
    run_pages(((0, bbox([[(40, 'Journal header')]]), ''), None), ((0, bbox([[(60, 'Figure 7. Seven')]]), ''), None))
    h, t = pl.legend('x.pdf', 5)
    assert t == 'Figure 7. Seven' and 'none on page 5' in h, (h, t)
    # unchanged: an ordinary caption on the page is used as before, and the next page is not read
    run_pages(((0, bbox([[(40, 'Journal header'), (700, 'Figure 4. A full legend that runs well past a pointer and describes the panels in detail.')]]), ''), None), (FAIL, FAIL))
    assert pl.legend('x.pdf', 5)[1].startswith('Figure 4. A full legend')
    print(f'ok: {n} route checks; a pointer is replaced only by the one caption of the same figure, which stops at the next figure')


if __name__ == '__main__': main()
