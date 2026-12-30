"""Check scripts/fetch_pmc_oa.sh with curl and sleep stubbed out: every file in the bucket listing is fetched, the last one too
(the listing has no newline after its last key); with no network, it and run_paper.sh say so and exit 1, instead of
reporting that the article has no PDF. No network needed.
run: python tests/test_fetch.py"""
import os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); SH = os.path.join(HERE, '..', 'scripts', 'fetch_pmc_oa.sh')
NAMES = ['PMC0000000.1.json', 'PMC0000000.1.pdf', 'supp-s001.pdf']
LISTING = '<ListBucketResult>' + ''.join(f'<Contents><Key>PMC0000000.1/{n}</Key><Size>1</Size></Contents>' for n in NAMES) + '</ListBucketResult>'
CURL = """#!/bin/sh
[ -n "$OFFLINE" ] && exit 6
while [ $# -gt 0 ]; do case "$1" in -o) O="$2"; shift;; esac; U="$1"; shift; done
case "$U" in *list-type*) printf '%s' "$LISTING" > "$O";; *) printf 'x' > "$O";; esac
"""

with tempfile.TemporaryDirectory() as d:
    b = os.path.join(d, 'bin'); os.mkdir(b)
    for name, text in (('curl', CURL), ('sleep', '#!/bin/sh\n')):
        p = os.path.join(b, name); open(p, 'w').write(text); os.chmod(p, 0o755)
    out = os.path.join(d, 'out')
    r = subprocess.run(['sh', SH, 'PMC0000000', out], capture_output=True, text=True,
                       env=dict(os.environ, PATH=b + os.pathsep + os.environ['PATH'], LISTING=LISTING, OFFLINE=''))
    got = sorted(f for f in os.listdir(out) if f != '_keys.txt')
    assert r.returncode == 0 and got == sorted(NAMES), (got, r.stdout, r.stderr)
    assert '3 files' in r.stdout, r.stdout
    two = '<ListBucketResult>' + ''.join(f'<Contents><Key>PMC0000001.{v}/PMC0000001.{v}.pdf</Key><Size>1</Size></Contents>'
                                         for v in (2, 10)) + '</ListBucketResult>'
    out2 = os.path.join(d, 'two')
    r = subprocess.run(['sh', SH, 'PMC0000001', out2], capture_output=True, text=True,
                       env=dict(os.environ, PATH=b + os.pathsep + os.environ['PATH'], LISTING=two, OFFLINE=''))
    got = sorted(f for f in os.listdir(out2) if f != '_keys.txt')
    assert r.returncode == 0 and got == ['PMC0000001.10.pdf'], ('an article in two versions: the highest only', got, r.stdout, r.stderr)
    env = dict(os.environ, PATH=b + os.pathsep + os.environ['PATH'], LISTING=LISTING, OFFLINE='1')
    r = subprocess.run(['sh', SH, 'PMC0000001', os.path.join(d, 'off')], capture_output=True, text=True, env=env)
    assert r.returncode == 1 and 'could not reach' in r.stdout, (r.returncode, r.stdout)
    r = subprocess.run(['sh', os.path.join(HERE, '..', 'scripts', 'run_paper.sh'), 'PMC0000001', os.path.join(d, 'data'), os.path.join(d, 'work')],
                       capture_output=True, text=True, env=dict(env, PYTHON=sys.executable))
    if shutil.which('pdfimages') and shutil.which('pdftoppm'):
        assert r.returncode == 1 and 'download failed' in r.stdout and 'no PDF' not in r.stdout, (r.returncode, r.stdout)
    else: assert r.returncode == 2 and 'Install poppler' in r.stdout, (r.returncode, r.stdout)
print('ok: all 3 listed files fetched, including the last one; of two versions the highest only; no network is reported as such')
