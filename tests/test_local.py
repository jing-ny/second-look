"""run_local.sh end to end on made-up figures. No network, no real papers.
A folder with a space in its name holds two PNG figures (one panel of the first is shown again, turned, in the second), a
16-bit TIFF, a PDF, an exact copy, a broken file, and a file name with HTML in it.
run: python tests/test_local.py"""
import os, sys, json, shutil, subprocess, tempfile
import numpy as np, cv2
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); RUN = os.path.join(HERE, '..', 'scripts', 'run_local.sh')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))
from test_synthetic import texture
import prep_local

def fig(*ps):
    f = np.full((340, 40 + 300 * len(ps), 3), 255, np.uint8)
    for i, p in enumerate(ps): f[40:40 + p.shape[0], 40 + 300 * i:40 + 300 * i + p.shape[1]] = p
    return f

def run(*a, **env):
    return subprocess.run(['sh', RUN, *a], capture_output=True, text=True, env={**os.environ, 'PYTHON': sys.executable, **env})

def main():
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, 'my figures'); os.makedirs(os.path.join(src, 'sub')); out = os.path.join(d, 'out')
        cv2.imwrite(os.path.join(src, 'Fig1.png'), fig(texture(1), texture(2)))
        cv2.imwrite(os.path.join(src, 'sub', '<b>Fig2.png'), fig(texture(3), cv2.rotate(texture(1), cv2.ROTATE_90_CLOCKWISE)))
        shutil.copy(os.path.join(src, 'Fig1.png'), os.path.join(src, 'Fig1_copy.png'))
        open(os.path.join(src, 'broken.tif'), 'w').write('not a picture')
        open(os.path.join(src, 'notes.txt'), 'w').write('not a figure')
        cv2.imwrite(os.path.join(src, 'blank.png'), np.full((300, 300, 3), 255, np.uint8))
        r = run(src, out); assert r.returncode == 0, r.stdout + r.stderr
        t1 = json.load(open(os.path.join(out, 'scan', 'tiers.json')))['tier1']; assert len(t1) == 1 and t1[0]['a'] != t1[0]['b'], t1
        h = open(os.path.join(out, 'report.html'), encoding='utf-8').read()
        for s in ('1 pair to look at', 'turned 90 degrees', 'Fig1.png and Fig1_copy.png', 'broken.tif: could not be read', '&lt;b&gt;Fig2.png'): assert s in h, s
        for s in ('<b>Fig2', 'http://', 'https://', '<script', d): assert s not in h, s
        assert h.count('src="data:image/jpeg') == 2, 'card and comparison expected'
        # the two panels of a pair are "first" and "second", never A and B: figures print those letters on their own panels
        for s in ('First panel (red box):', 'Second panel (blue box):', 'To lay the first onto the second it is ', 'the first laid onto the second; the second;'): assert s in h, s
        for s in ('A (red box)', 'B (blue box)', 'A onto B', 'laid onto B'): assert s not in h, s

        j = json.load(open(os.path.join(out, 'report.json'))); q = j['pairs'][0]
        assert j['pairs_total'] == 1 and q['pair'] == 1 and all(os.path.exists(os.path.join(out, q[k])) for k in ('card', 'compare')), j
        assert j['not_scanned'][0]['file'] == 'broken.tif' and j['no_panels_found'] == ['blank.png'] and 'blank.png' in h, j
        assert d not in json.dumps(j) and 'a and box_a are the first panel' in j['note'], j['note']

        # running again replaces the old result; a folder that is not ours is left alone
        os.remove(os.path.join(src, 'sub', '<b>Fig2.png'))
        r = run(src, out); assert r.returncode == 0 and '0 pairs to look at' in open(os.path.join(out, 'report.html')).read(), r.stdout + r.stderr
        other = os.path.join(d, 'other'); os.makedirs(os.path.join(other, 'scan')); open(os.path.join(other, 'scan', 'keep'), 'w').close()
        assert run(src, other).returncode == 2 and os.path.exists(os.path.join(other, 'scan', 'keep'))

        # nothing readable, too many pictures, missing input: a clear stop, no report
        empty = os.path.join(d, 'empty'); os.makedirs(empty)
        for a, env in ((empty, {}), (src, {'MAX_IMAGES': '0'}), (os.path.join(d, 'none'), {})):
            o = os.path.join(d, 'stop'); r = run(a, o, **env); assert r.returncode and not os.path.exists(os.path.join(o, 'report.html')), a

        # 16-bit pictures keep their contrast; PDF pages with a picture are rendered, with the page number
        g = cv2.cvtColor(texture(5), cv2.COLOR_BGR2GRAY).astype(np.uint16) * 16 + 1000
        x = np.asarray(prep_local.to_rgb(Image.fromarray(g))); assert x.std() > 30 and (x == 255).mean() < 0.05, x.std()
        if shutil.which('pdfimages') and shutil.which('pdftoppm'):
            pdf = os.path.join(d, 'paper.pdf'); f = Image.fromarray(fig(texture(1), texture(1))[..., ::-1])
            Image.new('RGB', (30, 30), 'white').save(pdf, save_all=True, append_images=[f])
            r = run(pdf, os.path.join(d, 'pdf')); h = open(os.path.join(d, 'pdf', 'report.html')).read()
            assert r.returncode == 0 and '1 pair to look at' in h and 'paper.pdf, page 2' in h and 'page 1' not in h, r.stdout + r.stderr
        else: print('skipped: PDF part needs poppler')
    print('ok: local run reports the repeat, the copy and the unreadable file, and stays offline-safe')

if __name__ == '__main__': main()
