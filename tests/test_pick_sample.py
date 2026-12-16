"""pick_sample.py leaves out notices and papers with notices, fetches each year on its own, splits n over the strata,
and the same pool and seed give the same sample. epmc.get retries timeouts and 5xx but not 404. No network.
run: python tests/test_pick_sample.py"""
import os, sys, json, re, tempfile, io, urllib.error
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import pick_sample as ps, epmc

def rec(p, year, links=(), types=('research-article',)):
    return dict(pmcid=p, pubYear=str(year), journalInfo=dict(journal=dict(medlineAbbreviation='J')),
                pubTypeList=dict(pubType=list(types)), commentCorrectionList=dict(commentCorrection=[dict(type=t) for t in links]))

def stub_pages(stratum_of):
    def get(params):
        s = 'protein-dna-binding' if 'DNA-binding' in params['query'] else 'drug-discovery'
        lo, hi = map(int, re.search(r'PUB_YEAR:\[(\d+) TO (\d+)\]', params['query']).groups())
        recs = [r for r in stratum_of[s] if lo <= int(r['pubYear']) <= hi]
        start = 0 if params['cursorMark'] == '*' else int(params['cursorMark'])
        return dict(hitCount=len(recs), nextCursorMark=str(start + 3), resultList=dict(result=recs[start:start + 3]))
    return get

def check_retry():
    calls = []
    def opener(fails):
        def urlopen(req, timeout):
            calls.append(1)
            if fails: raise fails.pop(0)
            return io.BytesIO(b'{"hitCount": 1}')
        return urlopen
    real, sleep = epmc.urllib.request.urlopen, epmc.time.sleep
    slept = []
    epmc.time.sleep = slept.append
    try:
        epmc.urllib.request.urlopen = opener([TimeoutError('read'), urllib.error.HTTPError('u', 503, 'busy', {}, None)])
        assert epmc.get({'query': 'x'}) == {'hitCount': 1} and len(calls) == 3, calls
        calls.clear(); epmc.urllib.request.urlopen = opener([urllib.error.HTTPError('u', 404, 'no', {}, None)])
        try: epmc.get({'query': 'x'}); assert False, '404 must not be retried'
        except urllib.error.HTTPError: assert len(calls) == 1
        calls.clear(); epmc.urllib.request.urlopen = opener([TimeoutError('read')] * 9)
        try: epmc.get({'query': 'x'}, tries=4); assert False, 'gives up after the last try'
        except TimeoutError: assert len(calls) == 4
        assert slept[-3:] == [10, 30, 60], slept            # each wait longer than the last
    finally:
        epmc.urllib.request.urlopen, epmc.time.sleep = real, sleep

def main():
    check_retry()
    dna = [rec(f'PMC{i}', 2015 + i % 6) for i in range(1, 21)] + [rec('PMC900', 2016, links=['Retraction in']),
           rec('PMC901', 2017, links=['Erratum in']), rec('PMC902', 2018, types=['Published Erratum']), rec(None, 2019),
           rec('PMC903', 2020, links=['Comment in']), rec('PMC5', 2020)]
    drug = [rec(f'PMC{i}', 2015 + i % 6) for i in range(15, 40)] + [rec('PMC904', 2015, links=['Expression of concern in'])]
    ps.get = stub_pages({'protein-dna-binding': dna, 'drug-discovery': drug})
    d = tempfile.mkdtemp(); ex = os.path.join(d, 'ex.txt'); open(ex, 'w').write('PMC2  # already scanned\n\n')
    out1, out2, out3, out4 = (os.path.join(d, f) for f in ('a.json', 'b.json', 'c.json', 'd.json'))
    base = ['--n', '11', '--exclude', ex, '--pause', '0']
    ps.main([out1] + base); ps.main([out2] + base); ps.main([out3] + base + ['--seed', '7'])
    ps.main([out4] + base + ['--cap', '3'])
    a, b, c, e = (json.load(open(f)) for f in (out1, out2, out3, out4))
    ids = [x['pmcid'] for x in a['picked']]
    assert len(ids) == 11 == len(set(ids)), ids
    assert ids == [x['pmcid'] for x in b['picked']], 'same pool and seed must give the same sample'
    assert ids != [x['pmcid'] for x in c['picked']], 'another seed should give another sample'
    bad = {'PMC900', 'PMC901', 'PMC902', 'PMC904', 'PMC2'}
    assert not bad & set(ids), bad & set(ids)
    pool = a['pools']['protein-dna-binding']
    assert 'PMC903' in pool, 'a comment is not a notice'
    assert not bad & set(pool) and None not in pool
    st = a['strata']['protein-dna-binding']
    assert st['left_out'] == {'has a notice': 2, 'is a notice': 1, 'no pmcid': 1, 'excluded list': 1}, st['left_out']
    assert st['hit_count'] == st['fetched'] == len(dna) and st['years_cut_by_cap'] == [], st
    per = {s: sum(x['stratum'] == s for x in a['picked']) for s in ps.STRATA}
    assert sorted(per.values()) == [5, 6], per
    assert all(x['pmcid'] in a['pools'][x['stratum']] for x in a['picked'])
    # With a cap of 3 per year every year keeps 3 records: the old papers are not dropped in favour of the new ones.
    ce = e['strata']['drug-discovery']
    assert ce['fetched'] == 18 and ce['years_cut_by_cap'] == list(range(2015, 2021)), ce
    years = {int(r['pubYear']) for r in drug if r['pmcid'] in e['pools']['drug-discovery']}
    assert years == set(range(2015, 2021)), years
    # Resume: a run that stops part way keeps the years it finished; the rerun fetches only the rest, same sample.
    calls, real_get = [0], ps.get
    def counted(params):
        calls[0] += 1
        return real_get(params)
    def dies_after(n):
        def g(params):
            if calls[0] >= n: raise TimeoutError('gave up')
            return counted(params)
        return g
    out5 = os.path.join(d, 'e.json')
    ps.get = dies_after(7)
    try: ps.main([out5] + base); assert False, 'should have stopped'
    except TimeoutError: pass
    first = calls[0]; calls[0] = 0
    ps.get = counted; ps.main([out5] + base)
    resumed = calls[0]; calls[0] = 0
    ps.main([os.path.join(d, 'f.json')] + base); full = calls[0]
    assert first == 7 and 0 < resumed < full, (first, resumed, full)
    assert json.load(open(out5))['picked'] == a['picked']
    calls[0] = 0; ps.main([out5] + base)
    assert calls[0] == 0, 'a finished run is not fetched again'
    print('ok: picked', len(ids), 'of pools', {s: len(p) for s, p in a['pools'].items()}, '; per-year fetch, retries, fixed seed')

if __name__ == '__main__': main()
