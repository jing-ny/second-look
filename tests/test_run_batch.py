"""run_batch.py: which articles of a bucket listing it keeps, which texts it skips, that a seed repeats its draws, that a
second run does not scan a paper again, and that summary.json counts what papers.jsonl holds. The bucket and the scan are
stubbed. No network.
run: python tests/test_run_batch.py"""
import os, sys, json, re, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import run_batch as rb

def listing(articles):
    """articles: {id: [(file name, size)]}"""
    return '<ListBucketResult>' + ''.join(f'<Contents><Key>{a}.1/{n}</Key><LastModified>x</LastModified><ETag>e</ETag><Size>{s}</Size></Contents>'
                                           for a, fs in articles.items() for n, s in fs) + '</ListBucketResult>'
full = lambda a, figs=5, txt=30000: [(f'{a}.1.txt', txt), (f'{a}.1.pdf', 10 ** 6)] + [(f'f{i}.jpg', 10 ** 5) for i in range(figs)]
IMAGING = 'Western blot and confocal images. Histology was done. ' * 3
T = {'T1': IMAGING, 'T2': 'Retraction notice. ' + IMAGING, 'T3': 'A survey of opinions with one micrograph.'}

def check_candidates():
    x = listing({'A1': full('A1'), 'A2': full('A2', figs=3), 'A3': full('A3', figs=46), 'A4': full('A4', txt=100),
                 'A5': [f for f in full('A5') if not f[0].endswith('.pdf')], 'A6': full('A6') + [('big.zip', 2 * 10 ** 8)]})
    assert rb.candidates(x) == [('A1', 'A1.1/A1.1.txt')], rb.candidates(x)
    assert rb.candidates('<ListBucketResult></ListBucketResult>') == []

def check_why_skip():
    assert rb.why_skip(IMAGING) is None
    assert rb.why_skip('Erratum to: a paper. ' + IMAGING) == 'begins as a notice'
    assert rb.why_skip('x' * 4000 + ' this was later retracted ' + IMAGING) is None, 'a notice word far into the text is not a notice'
    assert rb.why_skip('One western blot, one micrograph.') == 'few mentions of imaging or blots'

def run(out, seed, n):
    """One stubbed run. Returns the prefixes drawn and the ids scanned."""
    drawn, scanned = [], []
    def get(url):
        m = re.search(r'prefix=PMC(\d+)', url)
        if m:
            drawn.append(m.group(1)); p = 'PMC' + m.group(1)
            return listing({p + '01': full(p + '01'), p + '02': full(p + '02'), p + '03': full(p + '03', figs=1)}).encode()
        return (IMAGING if url.split('.1/')[0].endswith('01') else T['T3']).encode()
    def scan(pid, o, top):
        scanned.append(pid); d = f'{o}/cards/{pid}'; os.makedirs(d, exist_ok=True)
        json.dump([dict(card=0, a='p0-001.png', b='p0-002.png', zncc=0.9, overlap_share=0.5, inliers=40, scale=1.0, angle=0.0, moved=False)], open(d + '/cards.json', 'w'))
        return 1
    real = rb.get, rb.scan, rb.PAUSE
    rb.get, rb.scan, rb.PAUSE = get, scan, 0
    try: code = rb.main(['--minutes', '5', '--seed', str(seed), '--out', out, '--jobs', '1', '--max-papers', str(n)])
    finally: rb.get, rb.scan, rb.PAUSE = real
    assert code == 0
    return drawn, scanned

def check_runs():
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        da, sa = run(a, 7, 6); db, sb = run(b, 7, 6)
        assert da == db and sa == sb, 'the same seed must draw the same numbers'
        assert all(40000 <= int(x) < 95000 for x in da)
        assert run(tempfile.mkdtemp(), 8, 6)[0] != da, 'another seed draws other numbers'
        s = json.load(open(a + '/summary.json')); c = s['counts']
        rows = [json.loads(l) for l in open(a + '/papers.jsonl')]
        assert c['seen'] == len(rows) == 6 and c['scanned'] == len(sa) == 3 and c['with_tier1_pair'] == 3 and c['cards'] == 3, c
        assert c['skipped'] == {'few mentions of imaging or blots': 3} and c['errors'] == 0, c
        assert s['seed'] == 7 and s['ids'] == '40000-95000' and len(s['cards']) == 3
        assert all(x['card'].endswith('/card_000.jpg') and x['paper'] in x['card'] and x['zncc'] == 0.9 for x in s['cards'])
        assert all(r['id'].endswith(('01', '02')) for r in rows), 'the article with one figure is never taken'
        d2, s2 = run(a, 7, 6)                                    # same folder, same seed: nothing is scanned twice
        assert not set(s2) & set(sa) and len({json.loads(l)['id'] for l in open(a + '/papers.jsonl')}) == 12
        assert json.load(open(a + '/summary.json'))['counts']['seen'] == 12

def check_errors_are_counted():
    with tempfile.TemporaryDirectory() as a:
        def get(url):
            if 'prefix=' in url: return listing({'P1': full('P1')}).encode()
            raise OSError('no route')
        real = rb.get, rb.PAUSE; rb.get, rb.PAUSE = get, 0
        try: rb.main(['--minutes', '5', '--out', a, '--jobs', '1', '--max-papers', '1'])
        finally: rb.get, rb.PAUSE = real
        s = json.load(open(a + '/summary.json')); c = s['counts']
        assert c == dict(seen=1, skipped={}, scanned=0, with_tier1_pair=0, errors=1, cards=0), c
        assert isinstance(s['seed'], int), 'a run without --seed records the seed it took from the clock'

def check_scan_limit():
    with tempfile.TemporaryDirectory() as a:
        def get(url):
            m = re.search(r'prefix=PMC(\d+)', url)
            if m: p = 'PMC' + m.group(1); return listing({p + '01': full(p + '01'), p + '02': full(p + '02')}).encode()
            return (IMAGING if url.split('.1/')[0].endswith('01') else T['T3']).encode()
        real = rb.get, rb.scan, rb.PAUSE; rb.get, rb.scan, rb.PAUSE = get, (lambda pid, o, top: 0), 0
        try: rb.main(['--minutes', '5', '--out', a, '--jobs', '1', '--scan', '2'])
        finally: rb.get, rb.scan, rb.PAUSE = real
        c = json.load(open(a + '/summary.json'))['counts']
        assert c['scanned'] == 2 and c['seen'] == 4, c           # --scan counts scanned papers, not drawn ones

if __name__ == '__main__':
    check_candidates(); check_why_skip(); check_runs(); check_errors_are_counted(); check_scan_limit()
    print('ok: listing filter, text filter, seeded draws, a clock seed, --scan, no rescans, summary counts')
