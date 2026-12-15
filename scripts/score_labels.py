"""Score label-reading runs (skills/read-labels.md) against each other and, optionally, against a person's answers.
usage: score_labels.py <run1.jsonl> <run2.jsonl> [<run3.jsonl> ...] [--truth <answers>] [--json <out.json>]
Each run file holds the reader's output for the same cards: one JSON object per card with `card`, `kind` and
`confidence`. Text around the objects (prose, code fences, list markers, several objects on one line) is skipped.
`card` may be 12, "012", "card 012" or "card_012.jpg". The truth file is in the same format; plain lines such as
"12 same_label" are accepted there too. A card read twice in one file keeps the last answer.
Prints: cards per run, agreement of all runs, per pair a 4x4 confusion table with agreement and Cohen's kappa,
counts by confidence, the cards where runs disagree, and per run accuracy and kappa against the truth file."""
import sys, json, re, itertools, collections, os
KINDS = ('icon_or_diagram', 'same_label', 'different_label', 'cannot_tell'); SHORT = ('icon', 'same', 'diff', 'cant')
CONF = ('high', 'medium', 'low')
FALLBACK = re.compile(r'^\W*(?:card[\s_-]*)?(\d+)\b\D*?\b(' + '|'.join(KINDS) + r')\b', re.I)

def card_id(v):
    m = re.search(r'\d+', str(v)); return int(m.group()) if m else str(v).strip()
def CK(c): return (isinstance(c, str), c if isinstance(c, int) else 0, str(c))
def norm_kind(v): return re.sub(r'[\s-]+', '_', str(v).strip().lower())

def read_run(path, plain=False):
    """{card: answer dict} from a file of JSON lines with any text around them; (answers, warnings)."""
    out, warn, dec = {}, [], json.JSONDecoder()
    for ln, line in enumerate(open(path, encoding='utf-8', errors='replace'), 1):
        objs, i = [], line.find('{')
        while i >= 0:
            try: o, j = dec.raw_decode(line, i)
            except ValueError: i = line.find('{', i + 1); continue
            if isinstance(o, dict) and 'card' in o and 'kind' in o: objs.append(o)
            i = line.find('{', j)
        if not objs and plain and (m := FALLBACK.match(line)): objs = [dict(card=m.group(1), kind=m.group(2))]
        for o in objs:
            c, k = card_id(o['card']), norm_kind(o['kind'])
            if k not in KINDS: warn.append(f'{path}:{ln}: card {c}: unknown kind {o["kind"]!r}, skipped'); continue
            if c in out: warn.append(f'{path}:{ln}: card {c} read again, last answer kept')
            out[c] = dict(o, card=c, kind=k, confidence=str(o.get('confidence', '')).strip().lower() or 'none')
    return out, warn

def table(xs, ys):
    """4x4 counts, rows = first run, columns = second run, in KINDS order."""
    t = [[0] * 4 for _ in KINDS]
    for x, y in zip(xs, ys): t[KINDS.index(x)][KINDS.index(y)] += 1
    return t
def kappa(t):
    """Cohen's kappa from a square count table; None when chance agreement is 1 (both runs gave one kind only)."""
    n = sum(map(sum, t))
    if not n: return None
    po = sum(t[i][i] for i in range(len(t))) / n
    pe = sum(sum(t[i]) * sum(r[i] for r in t) for i in range(len(t))) / n / n
    return None if pe == 1 else (po - pe) / (1 - pe)
def agree(t):
    n = sum(map(sum, t)); return sum(t[i][i] for i in range(len(t))) / n if n else None

def score(runs, names, truth=None):
    common = sorted(set.intersection(*(set(r) for r in runs)), key=CK)
    R = dict(runs={nm: len(r) for nm, r in zip(names, runs)}, common=len(common),
             missing={nm: sorted((set().union(*runs) - set(r)), key=CK) for nm, r in zip(names, runs)})
    same = [c for c in common if len({r[c]['kind'] for r in runs}) == 1]
    R['all_agree'] = len(same); R['agreement'] = len(same) / len(common) if common else None
    R['pairs'] = []
    for (i, a), (j, b) in itertools.combinations(enumerate(runs), 2):
        cs = sorted(set(a) & set(b), key=CK); t = table([a[c]['kind'] for c in cs], [b[c]['kind'] for c in cs])
        R['pairs'].append(dict(a=names[i], b=names[j], n=len(cs), table=t, agreement=agree(t), kappa=kappa(t)))
    R['confidence'] = {}
    for nm, r in zip(names, runs):
        cnt = collections.Counter(r[c]['confidence'] for c in r); ok = collections.Counter(r[c]['confidence'] for c in same)
        on = collections.Counter(r[c]['confidence'] for c in common)
        R['confidence'][nm] = {k: dict(n=v, common=on[k], all_agree=ok[k]) for k, v in sorted(cnt.items(), key=lambda kv: (CONF.index(kv[0]) if kv[0] in CONF else 9, kv[0]))}
    R['disagree'] = [dict(card=c, **{nm: dict(kind=r[c]['kind'], confidence=r[c]['confidence'], label_a=r[c].get('label_a'),
                                              label_b=r[c].get('label_b')) for nm, r in zip(names, runs)},
                          **({'truth': truth[c]['kind']} if truth and c in truth else {}))
                     for c in common if c not in same]
    if truth is not None:
        R['truth'] = {}
        for nm, r in zip(names, runs):
            cs = sorted(set(r) & set(truth), key=CK); t = table([truth[c]['kind'] for c in cs], [r[c]['kind'] for c in cs])
            R['truth'][nm] = dict(n=len(cs), table=t, accuracy=agree(t), kappa=kappa(t),
                                  wrong=[dict(card=c, truth=truth[c]['kind'], run=r[c]['kind']) for c in cs if truth[c]['kind'] != r[c]['kind']])
    return R

def f(v, p='{:.3f}'): return 'n/a' if v is None else p.format(v)
def show_table(t, rows, cols):
    h = rows + ' \\ ' + cols; w = len(h); s = [h + ''.join(f'{k:>6}' for k in SHORT) + f'{"sum":>6}']
    s += [f'  {SHORT[i]:<{w - 2}}' + ''.join(f'{v:>6}' for v in r) + f'{sum(r):>6}' for i, r in enumerate(t)]
    s += [f'  {"sum":<{w - 2}}' + ''.join(f'{sum(r[j] for r in t):>6}' for j in range(4)) + f'{sum(map(sum, t)):>6}']
    return '\n'.join(s)

def text(R, names):
    L = ['runs: ' + ', '.join(f'{nm} ({n} cards)' for nm, n in R['runs'].items()) + f'; read by all: {R["common"]}']
    L += [f'  missing from {nm}: {", ".join(map(str, m[:20]))}{" ..." if len(m) > 20 else ""}' for nm, m in R['missing'].items() if m]
    L += [f'all runs agree: {R["all_agree"]}/{R["common"]} = {f(R["agreement"])}', '']
    for p in R['pairs']:
        L += [f'{p["a"]} vs {p["b"]}: {p["n"]} cards, agreement {f(p["agreement"])}, kappa {f(p["kappa"])}',
              show_table(p['table'], p['a'], p['b']), '']
    L += ['by confidence (cards; of those read by all, how many all runs agree on):']
    for nm, d in R['confidence'].items():
        L += [f'  {nm}: ' + ', '.join(f'{k} {v["n"]} ({v["all_agree"]}/{v["common"]})' for k, v in d.items())]
    L += ['', f'disagreements: {len(R["disagree"])}']
    for d in R['disagree']:
        L += [f'  card {d["card"]}: ' + ' | '.join(f'{nm} {d[nm]["kind"]} ({d[nm]["confidence"]})' for nm in names)
              + (f' | truth {d["truth"]}' if 'truth' in d else '')]
    for nm, t in (R.get('truth') or {}).items():
        L += ['', f'{nm} vs truth: {t["n"]} cards, accuracy {f(t["accuracy"])}, kappa {f(t["kappa"])}',
              show_table(t['table'], 'truth', nm)]
        if t['wrong']: L += ['  wrong: ' + ', '.join(f'{w["card"]} ({w["truth"]}->{w["run"]})' for w in t['wrong'])]
    return '\n'.join(L)

def main(argv):
    files, truth, js = [], None, None; it = iter(argv)
    for a in it:
        if a == '--truth': truth = next(it)
        elif a == '--json': js = next(it)
        elif a.startswith('--truth='): truth = a.split('=', 1)[1]
        elif a.startswith('--json='): js = a.split('=', 1)[1]
        else: files.append(a)
    if len(files) < 2: sys.exit(__doc__)
    names = [os.path.basename(p) for p in files]
    if len(set(names)) < len(names): names = files
    runs, warns = zip(*(read_run(p) for p in files)); warns = [w for ws in warns for w in ws]
    tr = None
    if truth: tr, tw = read_run(truth, plain=True); warns += tw
    for w in warns: print('warning:', w, file=sys.stderr)
    if not all(runs): sys.exit('a run file holds no answers')
    R = score(list(runs), names, tr); print(text(R, names))
    if js: json.dump(R, open(js, 'w'), indent=1)
    return R

if __name__ == '__main__': main(sys.argv[1:])
