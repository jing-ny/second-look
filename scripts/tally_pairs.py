"""Count the answers sent through the "check a pair" form.

usage: gh issue list --label check-a-pair --state all --limit 1000 --json number,author,createdAt,body > answers.json
       python scripts/tally_pairs.py answers.json [site/pairs]

Reads the form's fields from each issue body. Ignores any pair id that is not in site/pairs/pairs.json, and keeps one
answer per person per pair (their latest). For synthetic pairs it also counts agreement with the known answer.
Prints one line per pair, then the issue numbers it ignored, so someone can look at them.
"""
import json, os, re, sys
from collections import Counter

ANSWERS = ('same', 'different', "can't tell")


def fields(body):
    """Form bodies look like '### Label\\n\\nvalue\\n\\n### Next label ...'. Returns {label: value}."""
    out = {}
    for block in re.split(r'^### ', body or '', flags=re.M)[1:]:
        label, _, value = block.partition('\n')
        out[label.strip()] = value.strip()
    return out


def parse(issue, known):
    f = fields(issue.get('body'))
    pair = f.get('Pair', '').strip()
    answer = next((v for k, v in f.items() if k.startswith('Do the two panels')), '').strip().replace('\u2019', "'")
    if pair not in known or answer not in ANSWERS:
        return None
    return pair, answer


def tally(issues, pairs, truth):
    known = {p['id'] for p in pairs}
    latest, ignored = {}, []
    for it in sorted(issues, key=lambda i: (i.get('createdAt', ''), i.get('number', 0))):
        r = parse(it, known)
        if r is None:
            ignored.append(it.get('number')); continue
        who = (it.get('author') or {}).get('login', '?')
        latest[(who, r[0])] = r[1]
    counts = {p: Counter() for p in sorted(known)}
    for (_, pid), a in latest.items():
        counts[pid][a] += 1
    rows = []
    for pid, c in counts.items():
        n = sum(c.values()); t = (truth.get(pid) or {}).get('answer')
        agree = c[t] if t else None
        rows.append({'pair': pid, 'n': n, **{a: c[a] for a in ANSWERS}, 'known': t, 'agree': agree})
    return rows, ignored


def main():
    src = sys.argv[1]; d = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(__file__), '..', 'site', 'pairs')
    pairs = json.load(open(os.path.join(d, 'pairs.json')))['pairs']
    tp = os.path.join(d, 'answers.json'); truth = json.load(open(tp)) if os.path.exists(tp) else {}
    rows, ignored = tally(json.load(open(src)), pairs, truth)
    print(f"{'pair':5s} {'n':>3s} {'same':>5s} {'diff':>5s} {'cant':>5s}  known      agree")
    for r in rows:
        k = r['known'] or '-'; a = '-' if r['agree'] is None else f"{r['agree']}/{r['n']}"
        print(f"{r['pair']:5s} {r['n']:3d} {r['same']:5d} {r['different']:5d} {r[ANSWERS[2]]:5d}  {k:10s} {a}")
    print(f"ignored issues (not a listed pair, or no answer): {ignored or 'none'}")


if __name__ == '__main__':
    main()
