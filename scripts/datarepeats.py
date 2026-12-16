"""Find runs of identical or nearly identical numbers in a paper's data tables (Source Data, supplementary CSV/XLSX).
usage: datarepeats.py <file> [<file> ...] [--out hits.json] [--min-info 8] [--min-share 0.8]

What it looks for: two columns (in one sheet, two sheets or two files) whose values line up, at some row offset, and are
mostly the same. It reports how many aligned values are identical, how many of those are informative, the longest
identical stretch, and every aligned position where the two columns differ, with the kind of difference.

Informative values only count as evidence: a value is informative when it is not a whole number and has at least
3 significant digits (so 8.58157 is, while 0, 1, -80, 2.5 and 10 are not). Axes such as voltage steps, time points or
concentrations repeat in every table by design and are left out this way.

A hit is a pair of columns with at least --min-info informative identical values, making up at least --min-share of
the informative values the two columns share at that offset. A hit says only that the numbers match. The same
measurement shown in two figures, or a control column reused on purpose, gives a hit too; read the legends and the
Methods before drawing anything from it.

Reads .csv, .tsv and .xlsx with the standard library only (no formula evaluation: cached values are used)."""
import sys, os, re, csv, json, argparse, zipfile, itertools
import xml.etree.ElementTree as ET
from collections import defaultdict

NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}

def col_letter(i):
    s = ''
    i += 1
    while i: i, r = divmod(i - 1, 26); s = chr(65 + r) + s
    return s

def col_index(ref):
    n = 0
    for ch in re.match(r'[A-Z]+', ref).group(): n = n * 26 + ord(ch) - 64
    return n - 1

def read_xlsx(path):
    """{sheet name: list of rows (lists of cell text)}"""
    z = zipfile.ZipFile(path)
    shared = []
    if 'xl/sharedStrings.xml' in z.namelist():
        for si in ET.fromstring(z.read('xl/sharedStrings.xml')).findall('m:si', NS):
            shared.append(''.join(t.text or '' for t in si.iter('{%s}t' % NS['m'])))
    wb = ET.fromstring(z.read('xl/workbook.xml'))
    rels = ET.fromstring(z.read('xl/_rels/workbook.xml.rels'))
    target = {r.get('Id'): r.get('Target') for r in rels}
    out = {}
    for sh in wb.find('m:sheets', NS):
        t = target[sh.get('{%s}id' % NS['r'])].lstrip('/')
        t = t if t.startswith('xl/') else 'xl/' + t
        rows = {}
        for c in ET.fromstring(z.read(t)).iter('{%s}c' % NS['m']):
            ref, typ = c.get('r'), c.get('t')
            v = c.find('m:v', NS)
            if typ == 'inlineStr':
                text = ''.join(x.text or '' for x in c.iter('{%s}t' % NS['m']))
            elif v is None:
                continue
            elif typ == 's':
                text = shared[int(v.text)]
            else:
                text = v.text or ''
            r = int(re.search(r'\d+', ref).group()) - 1
            rows.setdefault(r, {})[col_index(ref)] = text
        n = max(rows) + 1 if rows else 0
        w = max((max(r) for r in rows.values()), default=-1) + 1
        out[sh.get('name')] = [[rows.get(i, {}).get(j, '') for j in range(w)] for i in range(n)]
    return out

def read_table(path):
    ext = os.path.splitext(path)[1].lower()
    if ext == '.xlsx': return read_xlsx(path)
    with open(path, newline='', encoding='utf-8-sig', errors='replace') as f:
        return {'': list(csv.reader(f, delimiter='\t' if ext == '.tsv' else ','))}

def number(text):
    t = text.strip().replace('−', '-')
    if not re.fullmatch(r'[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?', t): return None
    return float(t)

def informative(x, text):
    if x != x or abs(x) >= 1e15 or x == int(x): return False
    digits = re.sub(r'[eE].*$', '', text.strip().lstrip('+-')).replace('.', '').lstrip('0')
    return len(digits) >= 3

def series(tables, name):
    """Column runs of at least 3 numbers, broken by a blank or text cell; label is the nearest text above."""
    out = []
    for sheet, rows in tables.items():
        w = max((len(r) for r in rows), default=0)
        for j in range(w):
            label, run, start = '', [], None
            def flush():
                if len(run) >= 3:
                    out.append(dict(file=name, sheet=sheet, col=col_letter(j), row=start + 1, label=label,
                                    vals=[v for v, _ in run], texts=[t for _, t in run]))
            for i, r in enumerate(rows):
                t = r[j] if j < len(r) else ''
                x = number(t) if t.strip() else None
                if x is None:
                    flush(); run = []
                    if t.strip(): label = t.strip()[:60]
                    continue
                if not run: start = i
                run.append((x, t.strip()))
            flush()
    return out

def kind(a, ta, b, tb):
    if a == -b: return 'sign'
    if (a == int(a)) != (b == int(b)): return 'whole number'
    if edits(ta.lstrip('+-'), tb.lstrip('+-')) == 1: return 'one character'
    return 'other'

def edits(s, t):
    """Levenshtein distance (characters inserted, deleted or changed)."""
    prev = list(range(len(t) + 1))
    for i, a in enumerate(s, 1):
        cur = [i]
        for j, b in enumerate(t, 1): cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a != b)))
        prev = cur
    return prev[-1]

def compare(A, B, lag):
    """Aligned comparison of B[i] with A[i + lag]."""
    same, info_same, info_all, diffs, run, best = 0, 0, 0, [], 0, 0
    for i in range(len(B['vals'])):
        k = i + lag
        if not 0 <= k < len(A['vals']): continue
        a, ta, b, tb = A['vals'][k], A['texts'][k], B['vals'][i], B['texts'][i]
        ia, ib = informative(a, ta), informative(b, tb)
        if ia or ib: info_all += 1
        if a == b:
            same += 1; run += 1; best = max(best, run)
            if ia: info_same += 1
        else:
            run = 0
            diffs.append(dict(a_row=A['row'] + k, b_row=B['row'] + i, a=ta, b=tb, kind=kind(a, ta, b, tb)))
    return same, info_same, info_all, best, diffs

def find(ss, min_info=8, min_share=0.8):
    index = defaultdict(list)
    for s, S in enumerate(ss):
        for i, (x, t) in enumerate(zip(S['vals'], S['texts'])):
            if informative(x, t): index[x].append((s, i))
    votes = defaultdict(int)
    for x, pos in index.items():
        if len(pos) > 50: continue
        for (s, i), (u, j) in itertools.combinations(pos, 2):
            if s == u: continue
            a, b, ia, ib = (s, u, i, j) if s < u else (u, s, j, i)
            votes[(a, b, ia - ib)] += 1
    hits = []
    for (a, b, lag), v in votes.items():
        if v < min_info: continue
        same, info_same, info_all, best, diffs = compare(ss[a], ss[b], lag)
        if info_same < min_info or info_same < min_share * info_all: continue
        side = lambda S: {k: S[k] for k in ('file', 'sheet', 'col', 'row', 'label')} | dict(n=len(S['vals']))
        hits.append(dict(a=side(ss[a]), b=side(ss[b]), offset=lag, aligned=same + len(diffs), identical=same,
                         informative_identical=info_same, informative_aligned=info_all, longest_identical_run=best,
                         differences=diffs, difference_kinds={k: sum(d['kind'] == k for d in diffs) for k in
                                                              sorted({d['kind'] for d in diffs})}))
    return sorted(hits, key=lambda h: -h['informative_identical'])

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('files', nargs='+'); ap.add_argument('--out')
    ap.add_argument('--min-info', type=int, default=8); ap.add_argument('--min-share', type=float, default=0.8)
    o = ap.parse_args(argv)
    ss = []
    for f in o.files: ss += series(read_table(f), os.path.basename(f))
    hits = find(ss, o.min_info, o.min_share)
    for h in hits:
        a, b = h['a'], h['b']
        print(f"{a['file']}:{a['sheet']}!{a['col']}{a['row']} [{a['label']}]  vs  {b['file']}:{b['sheet']}!{b['col']}{b['row']} "
              f"[{b['label']}]  offset {h['offset']}: {h['identical']} of {h['aligned']} aligned values identical "
              f"({h['informative_identical']} informative), longest run {h['longest_identical_run']}, differences {h['difference_kinds']}")
    print(len(ss), 'columns read,', len(hits), 'pairs with matching values')
    if o.out: json.dump(dict(columns=len(ss), hits=hits), open(o.out, 'w'), indent=1)
    return hits

if __name__ == '__main__': main()
