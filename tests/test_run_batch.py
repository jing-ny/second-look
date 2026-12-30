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
    two = ''.join(f'<Contents><Key>B1.{v}/{n}</Key><Size>{s}</Size></Contents>' for v in (2, 10) for n, s in full('B1'))
    assert rb.candidates(two) == [('B1', 'B1.10/B1.1.txt')], 'two versions of one article are one paper: the highest version'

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
        open(d + '/card_000.jpg', 'wb').write(b'x')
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
        assert c == dict(seen=1, skipped={}, scanned=0, with_tier1_pair=0, errors=1, card_errors=0, cards=0), c
        assert isinstance(s['seed'], int), 'a run without --seed records the seed it took from the clock'

class Run:
    """What subprocess.run gives back, as the stubbed steps need it."""
    def __init__(self, code=0, out=''): self.returncode, self.stdout, self.stderr = code, out, ''

def steps(a, pid, paper=0, tiers=0, cards=0, report=True, pairs=2):
    """A stub for subprocess.run that plays run_paper.sh, tiers.py and context_card.py with the given exit codes."""
    pair = lambda i: dict(a='p0-001.png', b='p0-002.png', inliers=40 + i, moved=False, paper=pid)
    def run(cmd, **kw):
        name = os.path.basename(cmd[1] if cmd[0] == 'sh' else cmd[2])
        if name == 'run_paper.sh':
            if not paper: os.makedirs(f'{a}/work/{pid}/triage', exist_ok=True); open(f'{a}/work/{pid}/triage/triage.json', 'w').write('[]')
            return Run(paper, f'{pid}: download failed, not scanned; run again' if paper else '')
        if name == 'tiers.py':
            if report: json.dump(dict(per_paper={pid: dict(tier1=pairs)}, tier1=[pair(i) for i in range(pairs)]), open(cmd[4] + '.json', 'w'))
            return Run(tiers)
        if name == 'context_card.py':
            if cards == 'slow': raise rb.subprocess.TimeoutExpired(cmd, 1)
            if not cards:
                os.makedirs(cmd[5], exist_ok=True); open(cmd[5] + '/card_000.jpg', 'wb').write(b'x')
                json.dump([dict(card=0), dict(card=1)], open(cmd[5] + '/cards.json', 'w'))     # card_001.jpg is never written
            return Run(cards)
    return run

def check_failures_are_not_scans():
    """A step that fails must be an error in the log, never a scanned paper without pairs."""
    def go(a, **kw):
        get = lambda url: listing({'P1': full('P1')}).encode() if 'prefix=' in url else IMAGING.encode()
        real = rb.get, rb.PAUSE, rb.subprocess.run; rb.get, rb.PAUSE, rb.subprocess.run = get, 0, steps(a, 'P1', **kw)
        try: rb.main(['--minutes', '5', '--out', a, '--jobs', '1', '--max-papers', '1'] + kw.get('more', []))
        finally: rb.get, rb.PAUSE, rb.subprocess.run = real
        return json.load(open(a + '/summary.json'))['counts'], [json.loads(l) for l in open(a + '/papers.jsonl')]
    with tempfile.TemporaryDirectory() as a:                     # the download fails
        c, rows = go(a, paper=1)
        assert c['errors'] == 1 and c['scanned'] == 0 and not c['skipped'] and 'download failed' in rows[0]['error'], (c, rows)
    with tempfile.TemporaryDirectory() as a:                     # tiers.py fails and writes nothing; the download is kept
        os.makedirs(a + '/data/P1')
        c, rows = go(a, tiers=7, report=False)
        assert c['errors'] == 1 and c['scanned'] == 0 and 'exit code 7' in rows[0]['error'] and os.path.isdir(a + '/data/P1'), (c, rows)
    with tempfile.TemporaryDirectory() as a:                     # tiers.py writes its report and then fails
        c, rows = go(a, tiers=7)
        assert c['errors'] == 1 and c['scanned'] == 0, c
    with tempfile.TemporaryDirectory() as a:                     # a report from an earlier run is there; this run writes none
        os.makedirs(a + '/tiers'); json.dump(dict(per_paper={'P1': dict(tier1=1)}, tier1=[dict(a='x', b='y', inliers=9, moved=True)]), open(a + '/tiers/P1.json', 'w'))
        c, rows = go(a, report=False)
        assert c['errors'] == 1 and c['scanned'] == 0 and c['cards'] == 0, c
    for cards in (9, 'slow'):                                    # the cards fail: the two pairs found are kept, and it is noted
        with tempfile.TemporaryDirectory() as a:
            c, rows = go(a, cards=cards)
            assert c['scanned'] == 1 and c['with_tier1_pair'] == 1 and c['card_errors'] == 1 and c['cards'] == 0 and c['errors'] == 0, (cards, c)
            assert rows[0]['tier1'] == 2
    with tempfile.TemporaryDirectory() as a:                     # two cards listed, one picture written: one card counts
        c, rows = go(a)
        assert c['cards'] == 1 and c['card_errors'] == 1 and c['scanned'] == 1, c
    with tempfile.TemporaryDirectory() as a:                     # a paper without pairs is still a scan
        c, rows = go(a, pairs=0)
        assert c == dict(seen=1, skipped={}, scanned=1, with_tier1_pair=0, errors=0, card_errors=0, cards=0), c

def check_log():
    """A cut-off last line does not stop a second run; a paper logged twice counts once; --retry-errors tries errors again."""
    with tempfile.TemporaryDirectory() as a:
        open(a + '/papers.jsonl', 'w').write('{"id": "P9", "error": "x"}\n{"id": "P9", "tier1": 0}\n{"id": "P8", "error": "x"}\n{"id": "P7", "ti')
        get = lambda url: listing({'P8': full('P8'), 'P9': full('P9')}).encode() if 'prefix=' in url else IMAGING.encode()
        def go(*more):
            real = rb.get, rb.scan, rb.PAUSE; rb.get, rb.scan, rb.PAUSE = get, (lambda pid, o, top: 0), 0
            try: rb.main(['--minutes', '0.03', '--out', a, '--jobs', '1', '--max-papers', '1', *more])   # P9 is never drawn again: time ends it
            finally: rb.get, rb.scan, rb.PAUSE = real
            return json.load(open(a + '/summary.json'))['counts']
        c = go()                                                 # nothing new to draw: P8 and P9 are in the log
        assert c['seen'] == 2 and c['scanned'] == 1 and c['errors'] == 1, c
        c = go('--retry-errors')                                 # P8 is tried again and now counts as scanned, once
        assert c['seen'] == 2 and c['scanned'] == 2 and c['errors'] == 0, c
        assert all(json.loads(l) for l in open(a + '/papers.jsonl').read().split('\n') if l.startswith('{"id": "P8"'))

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
    check_candidates(); check_why_skip(); check_runs(); check_errors_are_counted(); check_failures_are_not_scans(); check_log(); check_scan_limit()
    print('ok: listing filter, text filter, seeded draws, a clock seed, --scan, no rescans, failed steps are errors, summary counts')
