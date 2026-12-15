"""Queue A: open-access correction notices that mention a duplicated or misplaced image, and the papers they correct.
usage: find_corrections.py <out.json> [max=300] [--blots]
--blots keeps only notices that mention a blot, a band or a loading control (the recall set for the strip pass).
Uses the Europe PMC REST search (public). One request per 2 s."""
import sys, json, time, urllib.request, urllib.parse
UA = {'User-Agent': 'second-look/0.1 (+https://github.com/jing-ny/second-look)'}
Q = ('(TITLE:"Correction" OR TITLE:"Corrigendum" OR TITLE:"Erratum" OR TITLE:"Author Correction") AND OPEN_ACCESS:y AND PUB_YEAR:[2023 TO 2026] AND '
     '("inadvertently duplicated" OR "image was duplicated" OR "images were duplicated" OR "mistakenly duplicated" OR "inadvertently reused" '
     'OR "duplicated image" OR "image duplication" OR "inadvertently placed" OR "mistakenly included" OR "incorrect image" OR "wrong image")')
BLOTS = ('("western blot" OR "immunoblot" OR "band" OR "bands" OR "loading control" OR "actin" OR "GAPDH" OR "tubulin")')
def get(params):
    u = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?' + urllib.parse.urlencode(params)
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))
args = [a for a in sys.argv[1:] if a != '--blots']
if '--blots' in sys.argv: Q = Q + ' AND ' + BLOTS
out, mx = args[0], int(args[1]) if len(args) > 1 else 300
res, cur = [], '*'
while len(res) < mx:
    r = get(dict(query=Q, format='json', resultType='core', pageSize=100, cursorMark=cur, sort='P_PDATE_D desc'))
    items = r.get('resultList', {}).get('result', [])
    if not items: break
    for x in items:
        cc = x.get('commentCorrectionList', {}).get('commentCorrection', [])
        parents = [c for c in cc if 'rratum for' in c.get('type', '') or 'orrection' in c.get('type', '') or 'Update of' in c.get('type', '')]
        res.append(dict(notice_pmcid=x.get('pmcid'), notice_doi=x.get('doi'), journal=x.get('journalInfo', {}).get('journal', {}).get('medlineAbbreviation'),
                        year=x.get('pubYear'), title=x.get('title', '')[:160],
                        parents=[dict(id=c.get('id'), source=c.get('source'), ref=c.get('reference')) for c in parents]))
    print('fetched', len(res), 'of', r.get('hitCount'), flush=True)
    nxt = r.get('nextCursorMark')
    if not nxt or nxt == cur: break
    cur = nxt; time.sleep(2)
json.dump(res, open(out, 'w'), indent=1)
