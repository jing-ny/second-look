"""Pick a fixed-seed random sample of ordinary open-access papers, for measuring how often the scan flags figures that
have no known problem (EXPERIMENTS.md E1, and the strip-pass test on #5).
To look for new pairs in papers of any field, use run_batch.py: this script covers two fields on purpose.
usage: pick_sample.py <out.json> [--n 30] [--seed 20261215] [--years 2015-2020] [--cap 1000] [--exclude ids.txt]
                      [--cache DIR]

"Ordinary" means only this: Europe PMC lists no retraction, erratum, correction, expression of concern or update for the
paper, and the paper is not itself such a notice. It does not mean the paper has been checked anywhere else (PubPeer,
journal pages). A person still reads every flagged pair.

The query is split into strata so the sample covers each field; n is split evenly between them. Each stratum requires
"western blot", because the strip pass needs blots. Each year is fetched on its own, up to --cap records per year, so
a stratum with more hits than the cap is not cut to its newest papers; a year the cap cut short is listed. The pool is sorted by PMCID before sampling, and the whole pool is
written to the output, so the same pool and seed always give the same sample even after Europe PMC changes.
--cache DIR keeps each finished stratum-year as a file (default: <out>.cache next to the output), so a run that stops
part way resumes where it stopped instead of fetching everything again. Delete the folder to fetch fresh.
--exclude takes a file of PMCIDs (one per line, # comments) to leave out, e.g. papers already scanned. Keep that file
and the output in work/ (not committed): EXPERIMENTS.md asks for aggregates only, never a list of named papers.
Uses the Europe PMC REST search (public). One request per 2 s."""
import os, sys, json, time, random, argparse, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import epmc
BLOT = '"western blot"'
STRATA = {
    'protein-dna-binding': '(TITLE:"DNA-binding" OR TITLE:"DNA binding" OR ABSTRACT:"protein-DNA" OR '
                           'ABSTRACT:"electrophoretic mobility shift" OR ABSTRACT:"chromatin immunoprecipitation")',
    'drug-discovery': '(TITLE:"inhibitor" OR ABSTRACT:"small-molecule inhibitor" OR ABSTRACT:"small molecule inhibitor" OR '
                      'ABSTRACT:"drug discovery" OR ABSTRACT:"lead compound")',
}
NOTICE_LINK = ('retract', 'errat', 'correct', 'concern', 'update in', 'withdraw')
NOTICE_TYPE = ('retraction', 'erratum', 'correction', 'expression of concern', 'retracted publication', 'withdrawn')

def get(params):
    return epmc.get(params)

def query(topic, years):
    return f'{topic} AND {BLOT} AND OPEN_ACCESS:y AND IN_PMC:y AND SRC:MED AND PUB_YEAR:[{years[0]} TO {years[1]}]'

def why_out(x, excluded):
    """Reason a record is left out of the pool, or None."""
    p = x.get('pmcid')
    if not p: return 'no pmcid'
    if p in excluded: return 'excluded list'
    types = [t.lower() for t in x.get('pubTypeList', {}).get('pubType', [])]
    if any(n in t for t in types for n in NOTICE_TYPE): return 'is a notice'
    links = [c.get('type', '').lower() for c in x.get('commentCorrectionList', {}).get('commentCorrection', [])]
    if any(n in t for t in links for n in NOTICE_LINK): return 'has a notice'
    return None

def fetch(q, cap, pause):
    items, cur, hits = [], '*', None
    while len(items) < cap:
        r = get(dict(query=q, format='json', resultType='core', pageSize=100, cursorMark=cur, sort='P_PDATE_D desc'))
        hits = r.get('hitCount', hits)
        page = r.get('resultList', {}).get('result', [])
        if not page: break
        items += page
        nxt = r.get('nextCursorMark')
        if not nxt or nxt == cur: break
        cur = nxt; time.sleep(pause)
    return items[:cap], hits

def pick(pools, n, seed):
    """Even split of n over the strata, sampled from each sorted pool; a paper in two strata counts once."""
    rng, taken, out = random.Random(seed), set(), []
    names = sorted(pools)
    for i, s in enumerate(names):
        k = n // len(names) + (1 if i < n % len(names) else 0)
        cand = [p for p in sorted(pools[s]) if p not in taken]
        for p in rng.sample(cand, min(k, len(cand))):
            taken.add(p); out.append(dict(pmcid=p, stratum=s, **pools[s][p]))
    return out

def main(argv=None):
    a = argparse.ArgumentParser(); a.add_argument('out'); a.add_argument('--n', type=int, default=30)
    a.add_argument('--seed', type=int, default=20261215); a.add_argument('--years', default='2015-2020')
    a.add_argument('--cap', type=int, default=1000); a.add_argument('--exclude'); a.add_argument('--pause', type=float, default=2.0)
    a.add_argument('--cache')
    o = a.parse_args(argv)
    years = o.years.split('-')
    excluded = set()
    if o.exclude:
        excluded = {l.split('#')[0].strip() for l in open(o.exclude)} - {''}
    cache = o.cache or o.out + '.cache'
    os.makedirs(cache, exist_ok=True)
    pools, report = {}, {}
    for s, topic in STRATA.items():
        items, hits, cut = [], 0, []
        for y in range(int(years[0]), int(years[-1]) + 1):
            q = query(topic, (y, y))
            f = os.path.join(cache, f'{s}-{y}.json')
            if os.path.exists(f) and json.load(open(f)).get('query') == q and json.load(open(f)).get('cap') == o.cap:
                c = json.load(open(f)); got, h = c['items'], c['hits']
            else:
                got, h = fetch(q, o.cap, o.pause)
                json.dump(dict(query=q, cap=o.cap, hits=h, items=got), open(f + '.part', 'w'))
                os.replace(f + '.part', f)
                time.sleep(o.pause)
            items += got; hits += h or 0
            if h and h > len(got): cut.append(y)
        pool, reasons = {}, {}
        for x in items:
            r = why_out(x, excluded)
            if r: reasons[r] = reasons.get(r, 0) + 1; continue
            pool[x['pmcid']] = dict(year=x.get('pubYear'), journal=x.get('journalInfo', {}).get('journal', {}).get('medlineAbbreviation'))
        pools[s] = pool
        report[s] = dict(query=query(topic, years), hit_count=hits, fetched=len(items), years_cut_by_cap=cut,
                         left_out=reasons, pool=len(pool))
        print(s, 'hits', hits, 'fetched', len(items), 'pool', len(pool), 'left out', reasons, flush=True)
    picked = pick(pools, o.n, o.seed)
    json.dump(dict(tool='pick_sample.py', utc=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                   seed=o.seed, n=o.n, years=o.years, strata=report, picked=picked,
                   pools={s: sorted(p) for s, p in pools.items()}), open(o.out, 'w'), indent=1)
    print('picked', len(picked), 'papers ->', o.out)

if __name__ == '__main__': main()
