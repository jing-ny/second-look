"""Queue A: open-access correction notices that mention a duplicated or misplaced image, and the papers they correct.
usage: find_corrections.py <out.json> [max=300]
Uses the Europe PMC REST search (public). One request per 2 s."""
import sys, json, time, urllib.request, urllib.parse
UA = {'User-Agent': 'second-look/0.1 (+https://github.com/jing-ny/second-look)'}
Q = ('(TITLE:"Correction" OR TITLE:"Corrigendum" OR TITLE:"Erratum" OR TITLE:"Author Correction") AND OPEN_ACCESS:y AND PUB_YEAR:[2023 TO 2026] AND '
     '("inadvertently duplicated" OR "image was duplicated" OR "images were duplicated" OR "mistakenly duplicated" OR "inadvertently reused" '
     'OR "duplicated image" OR "image duplication" OR "inadvertently placed" OR "mistakenly included" OR "incorrect image" OR "wrong image")')
def get(params):
    u = 'https://www.ebi.ac.uk/europepmc/webservices/rest/search?' + urllib.parse.urlencode(params)
    return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))
out, mx = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 300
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
