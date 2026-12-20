"""Checks for site/practice.html. No network, no real papers.
1. The pair data copied into the page matches site/pairs/pairs.json and answers.json exactly, in order.
2. Every picture the page names exists.
3. The script sends nothing and stores nothing: no fetch, XMLHttpRequest, storage, cookies or outside script.
4. The page asks people to answer on the form before they see the answers, and index.html links the page.
run: python tests/test_practice.py"""
import json, os, re
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); SITE = os.path.join(ROOT, 'site')
html = open(os.path.join(SITE, 'practice.html')).read()
data = json.loads(re.search(r'<script id="pairs" type="application/json">(.*?)</script>', html, re.S).group(1))
pairs = json.load(open(os.path.join(SITE, 'pairs', 'pairs.json')))['pairs']
ans = json.load(open(os.path.join(SITE, 'pairs', 'answers.json')))
assert [d['id'] for d in data] == [p['id'] for p in pairs], 'page lists other pairs than pairs.json'
for d, p in zip(data, pairs):
    a = ans[p['id']]
    assert d == dict(id=p['id'], kind=p['kind'], img='pairs/' + p['image'], answer=a['answer'], how=a['how'],
                     fit=a['fit'], fit_img='pairs/' + a['fit_image']), p['id']
    for k in ('img', 'fit_img'):
        assert os.path.exists(os.path.join(SITE, d[k])), d[k]
code = ''.join(re.findall(r'<script>(.*?)</script>', html, re.S))
for bad in ('fetch(', 'XMLHttpRequest', 'localStorage', 'sessionStorage', 'document.cookie', 'sendBeacon', 'WebSocket'):
    assert bad not in code, bad
assert not re.search(r'<script[^>]+src=', html), 'no outside scripts'
assert 'before you see the answers here' in html
assert 'href="practice.html"' in open(os.path.join(SITE, 'index.html')).read()
print(f'ok: {len(data)} practice pairs match pairs.json and answers.json; script sends and stores nothing')
