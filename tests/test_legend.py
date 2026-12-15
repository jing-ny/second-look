"""Check scripts/pdf_legend.py with the pdftotext calls stubbed out. No PDFs, no poppler needed.
Covers: the positioned (-bbox-layout) route picking the caption nearest the panel; that call failing (as poppler
26.04 does on some PDFs: std::out_of_range, empty output) and the plain -layout route taking over; a page with no
caption; and "no text layer" only when both calls are empty.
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

if __name__ == '__main__': main()
