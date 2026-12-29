"""scripts/run_paper.sh says why a paper was not scanned, one line per case: Python missing, poppler missing, a PDF without
pictures, pictures that are all too small, a step that failed. The download is replaced by made-up PDFs; no network needed.
run: python tests/test_run_paper.py"""
import os, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); SCRIPTS = os.path.join(HERE, '..', 'scripts')
sys.path.insert(0, SCRIPTS); import run_batch as rb
BLANK = b"""%PDF-1.4
1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj
2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj
3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]>>endobj
trailer<</Root 1 0 R>>
%%EOF
"""
FETCH = '#!/bin/sh\nmkdir -p "$2"; cp "$PDFS"/* "$2"/ 2>/dev/null; exit 0\n'          # plays fetch_pmc_oa.sh: <ID> <outdir>
FAILING = '#!/bin/sh\ncase "$*" in *"$FAIL_AT"*) echo "made-up crash in $FAIL_AT" >&2; exit 9;; esac\nexec "$REAL" "$@"\n'

def picture(w, h, seed):
    return Image.fromarray(np.random.default_rng(seed).integers(0, 255, (h, w, 3), dtype=np.uint8).astype(np.uint8))

def main():
    if not (shutil.which('pdfimages') and shutil.which('pdftoppm')): print('skipped: needs poppler'); return
    with tempfile.TemporaryDirectory() as d:
        sc = os.path.join(d, 'scripts'); os.mkdir(sc)                     # the real scripts, with the download replaced
        for f in os.listdir(SCRIPTS):
            if f.endswith(('.py', '.sh')) and f != 'fetch_pmc_oa.sh': shutil.copy(os.path.join(SCRIPTS, f), sc)
        for name, text in (('fetch_pmc_oa.sh', FETCH), ('failing-python', FAILING)):
            open(os.path.join(sc, name), 'w').write(text); os.chmod(os.path.join(sc, name), 0o755)
        made = {}
        def pdfs(name, **files):
            p = os.path.join(d, 'pdfs-' + name); os.mkdir(p)
            for f, x in files.items():
                if isinstance(x, bytes): open(os.path.join(p, f + '.pdf'), 'wb').write(x)
                else: x.save(os.path.join(p, f + '.pdf'))
            made[name] = p
        pdfs('empty'); pdfs('blank', a=BLANK); pdfs('small', a=picture(300, 200, 1)); pdfs('broken', a=b'this is not a PDF')
        pdfs('fine', a=picture(800, 700, 2))
        def run(case, **env):
            e = dict(os.environ, PYTHON=sys.executable, PDFS=made[case.split('-')[0]], REAL=sys.executable); e.update(env)
            r = subprocess.run(['sh', os.path.join(sc, 'run_paper.sh'), 'PMC0000000', os.path.join(d, case, 'data'), os.path.join(d, case, 'work')],
                               capture_output=True, text=True, env=e)
            return r.returncode, r.stdout.strip(), os.path.exists(os.path.join(d, case, 'work', 'PMC0000000', 'triage', 'triage.json'))
        seen = {}
        def check(case, code, words, skip=None, **env):
            got = run(case, **env); seen[case] = got[1]
            assert got[0] == code and words in got[1] and not got[2], (case, got)
            assert len(got[1].splitlines()) == 1 and got[1].startswith('PMC0000000: '), ('one line, with the paper in front', case, got)
            if skip: assert rb.why_not(got[1]) == skip, (case, rb.why_not(got[1]))
        check('fine-nopython', 2, 'Python not found', PYTHON=os.path.join(d, 'no-such-python'))
        tools = os.path.join(d, 'bin'); os.mkdir(tools)                   # a PATH with the shell's tools and without poppler
        for t in 'sh sed grep tail cut ls wc tr head mkdir rm dirname cp'.split(): os.symlink(shutil.which(t), os.path.join(tools, t))
        check('fine-nopoppler', 2, 'Install poppler', PATH=tools)
        check('empty', 0, 'no PDF in the open-access bucket', skip='no PDF in the package')
        check('blank', 0, 'holds no pictures', skip='no pictures in the PDF')
        check('small', 0, 'all smaller than 600 x 500', skip='pictures too small to scan')
        check('broken', 1, 'preparing the figures failed, not scanned: poppler could read none of the PDFs')
        check('fine-scanfails', 1, 'comparing the panels failed (exit code 9), not scanned: made-up crash in panelscan.py',
              PYTHON=os.path.join(sc, 'failing-python'), FAIL_AT='panelscan.py')
        check('fine-sortfails', 1, 'sorting the hits failed (exit code 9), not scanned: made-up crash in triage.py',
              PYTHON=os.path.join(sc, 'failing-python'), FAIL_AT='triage.py')
        assert len(set(seen.values())) == len(seen), ('each case has its own line', seen)
        code, said, done = run('fine')
        assert code == 0 and done and '1 images' in said, ('a paper with one usable picture is scanned', code, said)
        code, said, done = run('fine')
        assert code == 0 and 'already done' in said, (code, said)
        # supplementary image files must not push a paper over the limit of 45 pictures
        many = [picture(620, 520, 100 + k).quantize(4).convert('RGB') for k in range(35)]
        p = os.path.join(d, 'pdfs-many'); os.mkdir(p); made['many'] = p
        many[0].save(os.path.join(p, 'a.pdf'), save_all=True, append_images=many[1:])
        for k in range(12): picture(620, 520, 200 + k).save(os.path.join(p, f's{k:02d}.png'))
        open(os.path.join(p, 'a.xml'), 'w').write('<article>' + ''.join(f'<supplementary-material><media xlink:href="s{k:02d}.png"/></supplementary-material>' for k in range(12)) + '</article>')
        code, said, done = run('many-scanfails', PYTHON=os.path.join(sc, 'failing-python'), FAIL_AT='panelscan.py')   # the scan itself is not needed here
        kept = os.listdir(os.path.join(d, 'many-scanfails', 'work', 'PMC0000000', 'in'))
        assert code == 1 and 'skipped as too large' not in said and sum(f.startswith('p') for f in kept) == 35 \
            and sorted(f for f in kept if f.startswith('X')) == [f'X{k}.png' for k in range(10)], ('X10 and X11 are the two left out', code, said, sorted(kept)[:12])
    assert rb.why_not('PMC0000000: 60 images, skipped as too large for this pass') == 'more than 45 figure images'
    assert rb.why_not('') == 'no figures to scan'
    print('ok: missing Python, missing poppler, no PDF, no pictures, small pictures and three failed steps each print their own line')

if __name__ == '__main__': main()
