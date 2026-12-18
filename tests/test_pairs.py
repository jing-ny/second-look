"""Checks for the "check a pair" form (docs/HELP.md). No network, no real papers.
1. The form's Pair dropdown lists exactly the ids in site/pairs/pairs.json, so it cannot take any other pair.
2. Every listed pair has its picture, and is synthetic or carries the DOI of a published notice.
3. The form says it is not a place to raise concerns about papers.
4. tally_pairs.py reads form bodies, ignores unlisted pairs and keeps one answer per person per pair.
run: python tests/test_pairs.py"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
sys.path.insert(0, os.path.join(ROOT, 'scripts')); from tally_pairs import tally, fields

FORM = os.path.join(ROOT, '.github', 'ISSUE_TEMPLATE', 'check-a-pair.yml'); PAIRS = os.path.join(ROOT, 'site', 'pairs')


def dropdown_options(text, block_id):
    """Options of one dropdown in the form, read without a YAML library (none is in requirements.txt)."""
    part = text.split(f'id: {block_id}\n', 1)[1].split('\n  - type:', 1)[0]
    opts = part.split('options:\n', 1)[1].split('validations:', 1)[0]
    return [re.sub(r"^\s*-\s*", '', l).strip().strip('"\'') for l in opts.splitlines() if l.strip().startswith('-')]


form = open(FORM).read()
listing = json.load(open(os.path.join(PAIRS, 'pairs.json')))['pairs']; ids = [p['id'] for p in listing]
assert len(ids) == len(set(ids)), 'duplicate pair id'
assert dropdown_options(form, 'pair') == ids, (dropdown_options(form, 'pair'), ids)
assert dropdown_options(form, 'answer') == ['same', 'different', "can't tell"]
assert 'not a place to raise concerns about a paper' in form
for p in listing:
    assert os.path.exists(os.path.join(PAIRS, p['image'])), p['image']
    assert p['source'] in ('synthetic', 'public-notice'), p
    if p['source'] == 'public-notice':
        assert re.match(r'^10\.\d{4,}/\S+$', p.get('notice_doi', '')), f"{p['id']}: public-notice pair needs notice_doi"
truth = json.load(open(os.path.join(PAIRS, 'answers.json')))
assert set(truth) == {p['id'] for p in listing if p['source'] == 'synthetic'}

def body(pair, answer, reason='same spots'):
    return (f"### Pair\n\n{pair}\n\n### Do the two panels show the same picture, in whole or in part?\n\n{answer}\n\n"
            f"### One line of reason\n\n{reason}\n\n### Before you send\n\n- [X] I answered about a pair from the list only")

assert fields(body('P01', 'same'))['Pair'] == 'P01'
issues = [
    {'number': 1, 'author': {'login': 'a'}, 'createdAt': '2026-01-01', 'body': body('P01', 'different')},
    {'number': 2, 'author': {'login': 'a'}, 'createdAt': '2026-01-02', 'body': body('P01', 'same')},       # a changes mind: latest counts
    {'number': 3, 'author': {'login': 'b'}, 'createdAt': '2026-01-03', 'body': body('P01', "can\u2019t tell")},
    {'number': 4, 'author': {'login': 'b'}, 'createdAt': '2026-01-04', 'body': body('P99', 'same')},       # not on the list
    {'number': 5, 'author': {'login': 'c'}, 'createdAt': '2026-01-05', 'body': 'free text, not the form'},
]
rows, ignored = tally(issues, listing, truth)
r = {x['pair']: x for x in rows}['P01']
assert (r['n'], r['same'], r['different'], r["can't tell"]) == (2, 1, 0, 1), r
assert r['agree'] == (1 if truth['P01']['answer'] == 'same' else 0)
assert ignored == [4, 5], ignored
assert all(x['n'] == 0 for x in rows if x['pair'] != 'P01')
print('ok: form lists exactly', len(ids), 'pairs; tally ignores unlisted pairs and keeps the latest answer per person')
