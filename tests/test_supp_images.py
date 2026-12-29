"""prep_pdf_figs.py takes the image files that the article's XML lists as supplementary material, and not the figure files.
16-bit, float and see-through pictures keep their content, and a file name with & is found.
Run: python tests/test_supp_images.py   (no network, no poppler: the made-up folder holds no PDF)"""
import os, subprocess, sys, tempfile
import numpy as np
from PIL import Image
PREP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts', 'prep_pdf_figs.py')
XML = '''<article xmlns:xlink="http://www.w3.org/1999/xlink"><fig id="F1"><label>Figure 1</label><caption><p>Made up.</p></caption>
<graphic xlink:href="fig1.jpg"/></fig><fig id="F2"><graphic xlink:href="fig2"/></fig>
<supplementary-material id="S1"><media xlink:href="supp1.tif"/></supplementary-material>
<supplementary-material><media xlink:href="supp2.png"/></supplementary-material><media xlink:href="notes.docx"/>
<supplementary-material><media xlink:href="tiny.png"/></supplementary-material><media xlink:href="missing.tif"/></article>'''

def picture(path, seed, size=(900, 700)):
    Image.fromarray(np.random.default_rng(seed).integers(0, 255, (size[1], size[0], 3), dtype=np.uint8)).save(path)

def prep(src, out):
    r = subprocess.run([sys.executable, PREP, src, out], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return sorted(f for f in os.listdir(out) if f.endswith('.png')), r.stdout

def main():
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, 'oa'); os.makedirs(src)
        for n, name in enumerate(('fig1.jpg', 'fig2.jpg', 'supp1.tif', 'supp2.png', 'unlisted.png')): picture(os.path.join(src, name), n)
        picture(os.path.join(src, 'tiny.png'), 9, (300, 200)); open(os.path.join(src, 'notes.docx'), 'w').write('x')
        got, said = prep(src, os.path.join(d, 'no_xml'))
        assert got == [] and 'nothing to scan: no PDF here' in said, f'without an XML file no image file is taken: {got} {said}'
        open(os.path.join(src, 'a.xml'), 'w').write(XML)
        got, said = prep(src, os.path.join(d, 'with_xml'))
        assert len(got) == 2 and all(g.startswith('X') for g in got), f'the two supplementary image files, and nothing else: {got}'
        assert '2 kept' not in said and 'images kept 2' in said and '3 supplementary image files read' in said, said
        a = np.asarray(Image.open(os.path.join(d, 'with_xml', got[0])))
        assert any(np.array_equal(a, np.asarray(Image.open(os.path.join(src, s)).convert('RGB'))) for s in ('supp1.tif', 'supp2.png')), 'the picture is unchanged'
        # pictures that a plain convert('RGB') would turn white, black or into what is hidden under the see-through part
        src = os.path.join(d, 'deep'); os.makedirs(src); ramp = np.add.outer(np.arange(700), np.arange(900)) * 255 // 1598
        grey = np.where((np.indices((700, 900)).sum(0) // 50) % 2, ramp, 255 - ramp).astype(np.uint8)
        clear = np.zeros((700, 900, 4), np.uint8); clear[..., 3] = 255 - grey                        # black ink, see-through elsewhere
        made = {'deep16.tif': grey.astype(np.uint16) * 257, 'dim16.tif': grey[::-1].astype(np.uint16) * 4,
                'float.tif': (grey[:, ::-1] / 255).astype(np.float32), 'ink & clear.png': clear}
        want = {'deep16.tif': grey, 'dim16.tif': grey[::-1], 'float.tif': grey[:, ::-1], 'ink & clear.png': grey}
        for name, a in made.items(): Image.fromarray(a).save(os.path.join(src, name))
        open(os.path.join(src, 'a.xml'), 'w').write('<article>' + ''.join(
            f'<supplementary-material><media xlink:href="{n.replace("&", "&amp;")}"/></supplementary-material>' for n in made) + '</article>')
        got, said = prep(src, os.path.join(d, 'deep_out')); assert len(got) == 4, f'all four are taken: {got} {said}'
        for f, name in zip(got, sorted(made)):
            g = np.asarray(Image.open(os.path.join(d, 'deep_out', f)).convert('L'), float)
            assert g.std() > 40 and np.corrcoef(g.ravel(), want[name].ravel())[0, 1] > 0.99, f'{name}: the picture lost its content (mean {g.mean():.0f}, spread {g.std():.0f})'
    print('ok: 2 supplementary image files taken; 2 figure files, 1 unlisted file, 1 small file and 1 document left out; none without XML; 16-bit, float and see-through pictures keep their content')

if __name__ == '__main__': main()
