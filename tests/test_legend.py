"""Check scripts/pdf_legend.py with the pdftotext calls stubbed out. No PDFs, no poppler needed.
Covers: the positioned (-bbox-layout) route picking the caption nearest the panel; that call failing (as poppler
26.04 does on some PDFs: std::out_of_range, empty output) and the plain -layout route taking over; a page with no
caption; "no text layer" only when both calls are empty; and a caption taken from the top of the next page when the
panel's page has none, or only a pointer such as "(See legend on next page.)" (#22).
run: python tests/test_legend.py"""
import os, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('pdf_legend', os.path.join(HERE, '..', 'scripts', 'pdf_legend.py'))
pl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pl)

BBOX = '''<doc><page width="612.0" height="792.0"><flow>
<block xMin="50" yMin="40" xMax="500" yMax="50"><line><word>Journal</word><word>header</word></line></block>
<block xMin="50" yMin="300" xMax="500" yMax="320"><line><word>Figure</word><word>2.</word><word>Upper</word><word>legend</word></line></block>
</flow><flow>
<block xMin="50" yMin="700" xMax="500" yMax="720"><line><word>Fig.</word><word>3</word><word>Lower</word><word>&amp;</word><word>legend</word></line></block>
</flow></page></doc>'''
PLAIN = '''Journal header                                  12
   0    50   100

Fig. 5   Knockdown   of  X  reduces  Y.
(A) Western blot of lysates.

Body text that is not part of the caption.
'''
calls = []
def stub(bbox, plain):
    def run(cmd):
        calls.append(cmd[1]); return bbox if cmd[1] == '-bbox-layout' else plain
    pl.run = run; calls.clear()

def main():
    stub((0, BBOX, ''), (0, 'unused', ''))
    h, t = pl.legend('x.pdf', 4, y_frac=600 / 792)
    assert h == 'legend, page 4 (PDF text layer)' and t == 'Fig. 3 Lower & legend', (h, t)
    assert pl.legend('x.pdf', 4, y_frac=250 / 792)[1] == 'Figure 2. Upper legend'
    assert pl.legend('x.pdf', 4)[1] == 'Figure 2. Upper legend'  # place unknown: first caption
    assert calls == ['-bbox-layout'] * 3, calls                     # plain route not needed

    stub((134, '', "terminate called after throwing an instance of 'std::out_of_range'\n  what():  basic_string"), (0, PLAIN, ''))
    h, t = pl.legend('x.pdf', 7, y_frac=0.5)
    assert 'plain route' in h and 'page 7' in h, h
    assert t == 'Fig. 5 Knockdown of X reduces Y. (A) Western blot of lysates.', t
    assert calls == ['-bbox-layout', '-layout'], calls

    stub((0, '', ''), (0, PLAIN, ''))                                # exit 0 but nothing printed: same fallback
    assert 'plain route' in pl.legend('x.pdf', 7)[0]
    stub((0, '<doc><page width="612" height="792"></page></doc>', ''), (0, PLAIN, ''))  # page with no words
    assert 'plain route' in pl.legend('x.pdf', 7)[0]

    stub((134, '', 'std::out_of_range'), (0, 'Journal header\n\nBody text only.\n', ''))
    h, t = pl.legend('x.pdf', 2)
    assert 'no caption found' in h and 'plain route' in h and t == 'Journal header Body text only.', (h, t)

    for plain in ((0, '', ''), (0, '\n \n', ''), (1, 'partial', 'error'), (127, '', 'not found')):
        stub((134, '', 'std::out_of_range'), plain)
        assert pl.legend('x.pdf', 3) == ('legend: page 3 has no text layer', ''), plain
    print('ok: positioned route picks the nearest caption; failed or empty positioned call falls back to plain text;'
          ' "no text layer" only when both are empty')


def page_stub(pages):
    """pages: {page: (bbox result, plain result)}; a page not listed fails on both routes. calls gets (route, page)."""
    def run(cmd):
        pg = int(cmd[cmd.index('-f') + 1]); calls.append((cmd[1], pg))
        bbox, plain = pages.get(pg, ((134, '', 'std::out_of_range'), (1, '', 'no such page')))
        return bbox if cmd[1] == '-bbox-layout' else plain
    pl.run = run; calls.clear()

FIG_ONLY = '''<doc><page width="612.0" height="792.0"><flow>
<block xMin="50" yMin="40" xMax="500" yMax="50"><line><word>Journal</word><word>header</word></line></block>
</flow></page></doc>'''
NEXT_TOP_CAP = '''<doc><page width="612.0" height="792.0"><flow>
<block xMin="50" yMin="20" xMax="500" yMax="30"><line><word>Journal</word><word>header</word></line></block>
<block xMin="50" yMin="60" xMax="500" yMax="80"><line><word>Figure</word><word>4.</word><word>Next</word><word>page</word><word>legend</word></line></block>
</flow></page></doc>'''
NEXT_LOW_CAP = NEXT_TOP_CAP.replace('yMin="60"', 'yMin="500"')
FAIL = (134, '', 'std::out_of_range')

def next_page():
    page_stub({5: ((0, FIG_ONLY, ''), None), 6: ((0, NEXT_TOP_CAP, ''), None)})
    h, t = pl.legend('x.pdf', 5, y_frac=0.9)
    assert t == 'Figure 4. Next page legend' and 'top of next page 6' in h and 'none on page 5' in h, (h, t)
    assert calls == [('-bbox-layout', 5), ('-bbox-layout', 6)], calls

    page_stub({5: ((0, FIG_ONLY, ''), None), 6: ((0, NEXT_LOW_CAP, ''), None)})  # caption low on the next page: not taken
    h, t = pl.legend('x.pdf', 5)
    assert h == 'page 5 text (PDF text layer; no caption found)' and t == 'Journal header', (h, t)

    page_stub({5: ((0, BBOX, ''), None)})                            # caption on the page itself: next page not read
    assert pl.legend('x.pdf', 5)[1] == 'Figure 2. Upper legend' and calls == [('-bbox-layout', 5)], calls

    top = 'Journal header\n\nFig. 6 Legend on the next page.\n(A) Blot.\n\n' + 'Body text.\n' * 10
    low = 'Journal header\n\n' + 'Body text.\n' * 10 + '\nFig. 6 Legend low on the page.\n'
    for nxt, want in ((top, 'Fig. 6 Legend on the next page. (A) Blot.'), (low, None)):  # plain route on both pages
        page_stub({5: (FAIL, (0, 'Journal header\n\nBody text only.\n', '')), 6: (FAIL, (0, nxt, ''))})
        h, t = pl.legend('x.pdf', 5)
        if want: assert t == want and 'top of next page 6' in h and 'plain route' in h, (h, t)
        else: assert t == 'Journal header Body text only.' and 'no caption found' in h, (h, t)

    page_stub({5: ((0, FIG_ONLY, ''), None)})                        # no next page: as before
    assert pl.legend('x.pdf', 5)[0] == 'page 5 text (PDF text layer; no caption found)'
    page_stub({5: (FAIL, (0, '', ''))})                              # no text layer: next page not tried
    assert pl.legend('x.pdf', 5) == ('legend: page 5 has no text layer', '') and len(calls) == 2, calls
    print('ok: no caption on the page takes a caption from the top of the next page, on both routes, and nothing lower')

STUB_PAGE = FIG_ONLY.replace('</flow>', '''<block xMin="50" yMin="740" xMax="500" yMax="750"><line><word>Figure</word><word>4.</word><word>(See</word><word>legend</word><word>on</word><word>next</word><word>page.)</word></line></block>
</flow>''')

def stub_caption():
    page_stub({5: ((0, STUB_PAGE, ''), None), 6: ((0, NEXT_TOP_CAP, ''), None)})  # pointer on the page: next page read
    h, t = pl.legend('x.pdf', 5, y_frac=0.9)
    assert t == 'Figure 4. Next page legend' and 'top of next page 6' in h and 'page 5 points there' in h, (h, t)
    page_stub({5: ((0, STUB_PAGE, ''), None), 6: ((0, NEXT_LOW_CAP, ''), None)})  # next page has none on top: pointer kept
    assert pl.legend('x.pdf', 5) == ('legend, page 5 (PDF text layer)', 'Figure 4. (See legend on next page.)')
    page_stub({5: ((0, STUB_PAGE, ''), None)})                                    # no next page: pointer kept
    assert pl.legend('x.pdf', 5)[1] == 'Figure 4. (See legend on next page.)'
    plain = 'Journal header\n\nFig. 6 Legend continued overleaf.\n\nBody.\n'                # plain route, other wording
    top = 'Journal header\n\nFig. 6 Full legend. (A) Blot.\n\n' + 'Body text.\n' * 10
    page_stub({5: (FAIL, (0, plain, '')), 6: (FAIL, (0, top, ''))})
    h, t = pl.legend('x.pdf', 5)
    assert t == 'Fig. 6 Full legend. (A) Blot.' and 'page 5 points there' in h and 'plain route' in h, (h, t)
    long_cap = 'Figure 2. ' + 'Cells were treated as in the next experiment and imaged. ' * 3        # long caption that mentions "next"
    page_stub({5: (FAIL, (0, 'Journal header\n\n' + long_cap + '\n', '')), 6: (FAIL, (0, top, ''))})
    assert pl.legend('x.pdf', 5)[1] == long_cap.strip() and len(calls) == 2, calls     # a real caption: next page not read
    page_stub({5: ((0, BBOX, ''), None)})                                        # ordinary caption: unchanged
    assert pl.legend('x.pdf', 5)[1] == 'Figure 2. Upper legend' and calls == [('-bbox-layout', 5)], calls
    # BMC layout: the next page starts with the running header, then "(See figure on previous page.)" and the legend in
    # one block (bbox route) or one line (plain route). The back-pointer is dropped and the legend taken.
    bmc = NEXT_TOP_CAP.replace('<word>Figure</word><word>4.</word>', '<word>(See</word><word>figure</word><word>on</word>'
                               '<word>previous</word><word>page.)</word><word>Fig.</word><word>4</word>')
    page_stub({5: ((0, STUB_PAGE, ''), None), 6: ((0, bmc, ''), None)})
    h, t = pl.legend('x.pdf', 5)
    assert t == 'Fig. 4 Next page legend' and 'page 5 points there' in h, (h, t)
    page_stub({5: (FAIL, (0, plain, '')), 6: (FAIL, (0, 'Journal header\n\n(Figure on previous page.) Fig. 6 Full legend.\n(A) Blot.\n\n' + 'Body text.\n' * 10, ''))})
    assert pl.legend('x.pdf', 5)[1] == 'Fig. 6 Full legend. (A) Blot.'
    assert pl.unback('(See figure on previous page.) Fig. 3 X') == 'Fig. 3 X' and pl.unback('Fig. 3 see previous page') == 'Fig. 3 see previous page'
    page_stub({5: ((0, FIG_ONLY, ''), None), 6: ((0, bmc.replace('Fig.</word><word>4', 'Body</word><word>text'), ''), None)})
    assert 'no caption found' in pl.legend('x.pdf', 5)[0]                            # back-pointer alone is no caption
    print('ok: a pointer caption ("see legend on next page", "overleaf") takes the caption from the top of the next page,'
          ' and is kept when there is none; a leading "(See figure on previous page.)" on the next page is dropped')

if __name__ == '__main__': main(); next_page(); stub_caption()
