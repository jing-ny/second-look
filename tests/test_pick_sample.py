"""pick_sample.py leaves out notices and papers with notices, splits n over the strata, and the same pool and seed give
the same sample. No network: Europe PMC is stubbed.
run: python tests/test_pick_sample.py"""
import os, sys, json, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import pick_sample as ps

def rec(p, links=(), types=('research-article',)):
    return dict(pmcid=p, pubYear='2018', journalInfo=dict(journal=dict(medlineAbbreviation='J')),
                pubTypeList=dict(pubType=list(types)), commentCorrectionList=dict(commentCorrection=[dict(type=t) for t in links]))

def fake_pages(stratum_of):
    def get(params):
        s = 'protein-dna-binding' if 'DNA-binding' in params['query'] else 'drug-discovery'
        recs = stratum_of[s]
        start = 0 if params['cursorMark'] == '*' else int(params['cursorMark'])
        page = recs[start:start + 3]
        return dict(hitCount=len(recs), nextCursorMark=str(start + 3), resultList=dict(result=page))
    return get

def main():
    dna = [rec(f'PMC{i}') for i in range(1, 21)] + [rec('PMC900', links=['Retraction in']), rec('PMC901', links=['Erratum in']),
           rec('PMC902', types=['Published Erratum']), rec(None), rec('PMC903', links=['Comment in']), rec('PMC5')]
    drug = [rec(f'PMC{i}') for i in range(15, 40)] + [rec('PMC904', links=['Expression of concern in'])]
    ps.get = fake_pages({'protein-dna-binding': dna, 'drug-discovery': drug})
    d = tempfile.mkdtemp(); ex = os.path.join(d, 'ex.txt'); open(ex, 'w').write('PMC2  # already scanned\n\n')
    out1, out2, out3 = (os.path.join(d, f) for f in ('a.json', 'b.json', 'c.json'))
    ps.main([out1, '--n', '11', '--exclude', ex, '--pause', '0'])
    ps.main([out2, '--n', '11', '--exclude', ex, '--pause', '0'])
    ps.main([out3, '--n', '11', '--exclude', ex, '--pause', '0', '--seed', '7'])
    a, b, c = (json.load(open(f)) for f in (out1, out2, out3))
    ids = [x['pmcid'] for x in a['picked']]
    assert len(ids) == 11 == len(set(ids)), ids
    assert ids == [x['pmcid'] for x in b['picked']], 'same pool and seed must give the same sample'
    assert ids != [x['pmcid'] for x in c['picked']], 'another seed should give another sample'
    bad = {'PMC900', 'PMC901', 'PMC902', 'PMC904', 'PMC2'}
    assert not bad & set(ids), bad & set(ids)
    pool = a['pools']['protein-dna-binding']
    assert 'PMC903' in pool, 'a comment is not a notice'
    assert not bad & set(pool) and None not in pool
    lo = a['strata']['protein-dna-binding']['left_out']
    assert lo == {'has a notice': 2, 'is a notice': 1, 'no pmcid': 1, 'excluded list': 1}, lo
    per = {s: sum(x['stratum'] == s for x in a['picked']) for s in ps.STRATA}
    assert sorted(per.values()) == [5, 6], per
    assert all(x['pmcid'] in a['pools'][x['stratum']] for x in a['picked'])
    assert not a['strata']['drug-discovery']['truncated']
    print('ok: picked', len(ids), 'of pools', {s: len(p) for s, p in a['pools'].items()}, 'notices left out, seed fixes the sample')

if __name__ == '__main__': main()
