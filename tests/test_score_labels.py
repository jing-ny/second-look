"""Check scripts/score_labels.py on made-up reader files. No network, no real papers.
Run 1 is clean; run 2 has prose, a code fence, list markers, two objects on a line, an array, a broken line,
an unknown kind and card ids written three ways; run 3 skips card 9 and adds card 10.
Hand-computed for run 1 vs run 2 (10 cards): agreement 7/10; both runs give icon 1, same 4, diff 3, cant 2,
so chance agreement (1+16+9+4)/100 = 0.30 and kappa = (0.70-0.30)/(1-0.30) = 4/7.
run: python tests/test_score_labels.py"""
import os, sys, json, subprocess, tempfile, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); SCRIPT = os.path.join(HERE, '..', 'scripts', 'score_labels.py')
spec = importlib.util.spec_from_file_location('score_labels', SCRIPT); sl = importlib.util.module_from_spec(spec); spec.loader.exec_module(sl)
K = dict(i='icon_or_diagram', s='same_label', d='different_label', c='cannot_tell')
R1 = 'ssssdddcci'  # cards 0-9: same x4, diff x3, cant x2, icon
R2 = 'sssdddccsi'
RUN2 = '''Here are my readings of the cards.
```json
{"card": 0, "label_a": "Control", "label_b": "Control", "kind": "same_label", "confidence": "high", "note": "inset"}
- {"card": "card_001.jpg", "kind": "same_label", "confidence": "High", "note": "note with {braces}"}
card 2: {"card": "002", "kind": "Same label", "confidence": "medium", "note": ""} (end of card 2)
{"card": 3, "kind": "different_label", "confidence": "low"}, {"card": 4, "kind": "different_label", "confidence": "high"}
[{"card": 5, "kind": "different-label", "confidence": "high"}]
{"card": 6, "kind": "cannot_tell", "confidence": "low", "note": "label cut off in the second panel"}
{"card": 7, "kind": "cannot_tell" this line is broken
{"card": 7, "kind": "cannot_tell", "confidence": "medium"}
{"card": 8, "kind": "same_label", "confidence": "low"}
{"card": 9, "kind": "icon_or_diagram", "confidence": "high"}
{"card": 99, "kind": "maybe", "confidence": "low"}
```
That is all.
'''

def main():
    assert len(R1) == len(R2) == 10
    d = tempfile.mkdtemp(); p = lambda n: os.path.join(d, n)
    with open(p('run1.jsonl'), 'w') as f:
        for c, k in enumerate(R1): f.write(json.dumps(dict(card=c, label_a='A', label_b='B', kind=K[k], confidence='high', note='')) + '\n')
    open(p('run2.jsonl'), 'w').write(RUN2)
    with open(p('run3.jsonl'), 'w') as f:
        for c, k in list(enumerate(R1))[:9] + [(10, 's')]: f.write(json.dumps(dict(card=c, kind=K[k], confidence='medium')) + '\n')
    truth = R1[:3] + 'd' + R1[4:]   # the person reads card 3 as different
    open(p('truth.txt'), 'w').write('# card kind\n' + ''.join(f'{c} {K[k]}\n' for c, k in enumerate(truth[:5]))
                                    + ''.join(json.dumps(dict(card=c, kind=K[k])) + '\n' for c, k in enumerate(truth) if c >= 5))

    r2, warn = sl.read_run(p('run2.jsonl'))
    assert sorted(r2) == list(range(10)), sorted(r2)
    assert ''.join({v: k for k, v in K.items()}[r2[c]['kind']] for c in range(10)) == R2
    assert any('99' in w and 'maybe' in w for w in warn), warn

    t = sl.table([K[k] for k in R1], [K[k] for k in R2])
    assert t == [[1, 0, 0, 0], [0, 3, 1, 0], [0, 0, 2, 1], [0, 1, 0, 1]], t
    assert abs(sl.kappa(t) - 4 / 7) < 1e-12, sl.kappa(t)
    assert sl.kappa([[5, 0, 0, 0]] + [[0] * 4] * 3) is None   # one kind only: kappa undefined

    out = subprocess.run([sys.executable, '-I', SCRIPT, p('run1.jsonl'), p('run2.jsonl'), '--truth', p('truth.txt'), '--json', p('two.json')],
                         check=True, capture_output=True, text=True)
    R = json.load(open(p('two.json'))); pr = R['pairs'][0]
    assert R['common'] == 10 and R['all_agree'] == 7 and abs(R['agreement'] - 0.7) < 1e-12, R
    assert abs(pr['kappa'] - 4 / 7) < 1e-12 and pr['table'] == t, pr
    assert [x['card'] for x in R['disagree']] == [3, 6, 8], R['disagree']
    assert R['disagree'][0]['run1.jsonl']['kind'] == 'same_label' and R['disagree'][0]['truth'] == 'different_label'
    c2 = {k: v['n'] for k, v in R['confidence']['run2.jsonl'].items()}
    assert c2 == dict(high=5, medium=2, low=3), c2
    assert abs(R['truth']['run1.jsonl']['accuracy'] - 0.9) < 1e-12 and abs(R['truth']['run2.jsonl']['accuracy'] - 0.8) < 1e-12, R['truth']
    assert [w['card'] for w in R['truth']['run2.jsonl']['wrong']] == [6, 8]
    assert 'kappa 0.571' in out.stdout and 'card 3: run1.jsonl same_label (high) | run2.jsonl different_label (low)' in out.stdout, out.stdout

    out = subprocess.run([sys.executable, '-I', SCRIPT, p('run1.jsonl'), p('run2.jsonl'), p('run3.jsonl'), '--json', p('three.json')],
                         check=True, capture_output=True, text=True)
    R = json.load(open(p('three.json')))
    assert R['common'] == 9 and R['all_agree'] == 6 and len(R['pairs']) == 3, R
    assert R['missing']['run3.jsonl'] == [9] and R['missing']['run1.jsonl'] == [10], R['missing']
    assert [x['card'] for x in R['disagree']] == [3, 6, 8]
    assert {(q['a'], q['b']): q['n'] for q in R['pairs']} == {('run1.jsonl', 'run2.jsonl'): 10, ('run1.jsonl', 'run3.jsonl'): 9, ('run2.jsonl', 'run3.jsonl'): 9}
    print('ok: agreement 0.7, kappa', round(pr['kappa'], 4), '(4/7), disagreements on cards 3, 6, 8; three runs: 6/9 agree')

if __name__ == '__main__': main()
