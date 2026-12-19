"""Find runs of identical or nearly identical numbers in a paper's data tables (Source Data, supplementary CSV/XLSX).
usage: datarepeats.py <file> [<file> ...] [--out hits.json] [--min-info 8] [--min-share 0.8] [--max-cells 1000000]

What it looks for: two columns (in one sheet, two sheets or two files) whose values line up, at some row offset, and are
mostly the same. It reports how many aligned values are identical, how many of those are informative, the longest
identical stretch, and every aligned position where the two columns differ, with the kind of difference.

Informative values only count as evidence: a value is informative when it is not a whole number and has at least
3 significant digits (so 8.58157 is, while 0, 1, -80, 2.5 and 10 are not). Axes such as voltage steps, time points or
concentrations repeat in every table by design and are left out this way. Whole numbers never count, so columns of
counts (cells, colonies) cannot match. A column that looks like an axis is left out as well, even when its values
have many digits: when most of its values are round numbers after 10**x, e**x or 2**x (a log dose axis such as
-2.30103, -1.69897, ...), with at least 3 different round numbers and fewer than 20% of them equal to 1 (so p-values,
which are near 0 and give 10**p close to 1, a column of tiny measured values, or a constant column, stay in), or when
most steps between neighbouring values are the same. Only columns with at least 3 informative values are tested.

A hit is a pair of columns with at least --min-info informative identical values, making up at least --min-share of
the informative values the two columns share at that offset. A hit says only that the numbers match. The same
measurement shown in two figures, or a control column reused on purpose, gives a hit too; read the legends and the
Methods before drawing anything from it.

Column pairs between the same two sheets are reported together as one group (a sheet that repeats every figure's own
sheet gives one line, not one per column). A file with more than --max-cells filled cells is skipped with a message:
very large tables (omics) are slow to compare and their columns often coincide by construction. The limit counts
cells, not megabytes, because Source Data workbooks are often large only for the pictures embedded in them; reading
stops as soon as a file passes the limit, so a skipped file costs little time.

Reads .csv, .tsv and .xlsx with the standard library only (no formula evaluation: cached values are used)."""
import sys, os, re, csv, json, math, argparse, zipfile, itertools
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

class TooBig(Exception):
    pass

def read_xlsx(path, max_cells=None):
    """{sheet name: list of rows (lists of cell text)}. Raises TooBig once more than max_cells cells are filled."""
    z = zipfile.ZipFile(path)
    filled = 0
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
        for _, c in ET.iterparse(z.open(t)):              # streamed, so a huge sheet is never held whole
            if c.tag == '{%s}row' % NS['m']:
                c.clear(); continue
            if c.tag != '{%s}c' % NS['m']: continue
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
            filled += 1
            if max_cells and filled > max_cells: raise TooBig(filled)
        n = max(rows) + 1 if rows else 0
        w = max((max(r) for r in rows.values()), default=-1) + 1
        out[sh.get('name')] = [[rows.get(i, {}).get(j, '') for j in range(w)] for i in range(n)]
    return out

def read_table(path, max_cells=None):
    ext = os.path.splitext(path)[1].lower()
    if ext == '.xlsx': return read_xlsx(path, max_cells)
    rows, filled = [], 0
    with open(path, newline='', encoding='utf-8-sig', errors='replace') as f:
        for r in csv.reader(f, delimiter='\t' if ext == '.tsv' else ','):
            rows.append(r); filled += sum(1 for x in r if x.strip())
            if max_cells and filled > max_cells: raise TooBig(filled)
    return {'': rows}

def number(text):
    t = text.strip().replace('−', '-')
    if not re.fullmatch(r'[-+]?(\d+\.?\d*|\.\d+)([eE][-+]?\d+)?', t): return None
    return float(t)

def informative(x, text):
    if x != x or abs(x) >= 1e15 or x == int(x): return False
    digits = re.sub(r'[eE].*$', '', text.strip().lstrip('+-')).replace('.', '').lstrip('0')
    return len(digits) >= 3

def roundish(x):
    """True for a number with at most 2 significant digits (0.005, 20, 1.5e-6), allowing for rounding in the table."""
    if not (1e-15 < abs(x) < 1e15): return False
    r = float(f'{x:.2g}')
    return abs(x - r) <= 2e-4 * abs(x)

def axis_like(vals):
    """Most values are round after 10**x, e**x or 2**x, with at least 3 different round values and fewer than 20% of
    them equal to 1; or most steps between neighbours are equal."""
    if len(vals) < 3: return False
    need = 0.8 * len(vals)
    for f in (lambda v: 10 ** v, math.exp, lambda v: 2 ** v):
        rounds = [float(f'{f(v):.2g}') for v in vals if -300 < v < 300 and roundish(f(v))]
        if len(rounds) >= need and len(set(rounds)) >= 3 and rounds.count(1.0) < 0.2 * len(vals): return True
    steps = [float(f'{b - a:.6g}') for a, b in zip(vals, vals[1:])]
    if len(steps) >= 3:
        common = max(set(steps), key=steps.count)
        if common != 0 and steps.count(common) >= 0.8 * len(steps): return True
    return False

def series(tables, name):
    """Column runs of at least 3 numbers, broken by a blank or text cell; label is the nearest text above."""
    out = []
    for sheet, rows in tables.items():
        w = max((len(r) for r in rows), default=0)
        for j in range(w):
            label, run, start = '', [], None
            def flush():
                if len(run) >= 3:
                    vals = [v for v, _ in run]
                    out.append(dict(file=name, sheet=sheet, col=col_letter(j), row=start + 1, label=label,
                                    vals=vals, texts=[t for _, t in run],
                                    axis=sum(informative(v, t) for v, t in run) >= 3 and axis_like(vals)))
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
        if S.get('axis'): continue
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

def group(hits):
    """Column pairs between the same two sheets, summed."""
    g = {}
    for h in hits:
        k = (h['a']['file'], h['a']['sheet'], h['b']['file'], h['b']['sheet'])
        x = g.setdefault(k, dict(a_file=k[0], a_sheet=k[1], b_file=k[2], b_sheet=k[3], pairs=[], aligned=0, identical=0,
                                 informative_identical=0, difference_kinds={}))
        x['pairs'].append(h)
        for f in ('aligned', 'identical', 'informative_identical'): x[f] += h[f]
        for kd, n in h['difference_kinds'].items(): x['difference_kinds'][kd] = x['difference_kinds'].get(kd, 0) + n
    return sorted(g.values(), key=lambda x: -x['informative_identical'])

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('files', nargs='+'); ap.add_argument('--out')
    ap.add_argument('--min-info', type=int, default=8); ap.add_argument('--min-share', type=float, default=0.8)
    ap.add_argument('--max-cells', type=int, default=1_000_000, help='skip a file with more filled cells (0: no limit)')
    o = ap.parse_args(argv)
    ss, skipped, files = [], [], []
    for f in o.files:
        name = os.path.basename(f)
        try:
            tables = read_table(f, o.max_cells or None)
        except TooBig:
            skipped.append(dict(file=name, cells=f'>{o.max_cells}', mb=round(os.path.getsize(f) / 2 ** 20, 3)))
            print(f'skipped {name}: more than --max-cells {o.max_cells:,} filled cells')
            continue
        cells = sum(1 for rows in tables.values() for r in rows for x in r if x.strip())
        files.append(dict(file=name, cells=cells, mb=round(os.path.getsize(f) / 2 ** 20, 3)))
        ss += series(tables, name)
    files += skipped                                    # every file listed; a skipped one has cells '>limit'
    hits = find(ss, o.min_info, o.min_share)
    groups = group(hits)
    for x in groups:
        cols = ', '.join(f"{h['a']['col']}{h['a']['row']}~{h['b']['col']}{h['b']['row']}" for h in x['pairs'][:6])
        more = f" and {len(x['pairs']) - 6} more" if len(x['pairs']) > 6 else ''
        print(f"{x['a_file']}:{x['a_sheet']}  vs  {x['b_file']}:{x['b_sheet']}  {len(x['pairs'])} column pair(s) [{cols}{more}]: "
              f"{x['identical']} of {x['aligned']} aligned values identical ({x['informative_identical']} informative), "
              f"differences {x['difference_kinds']}")
    axes = sum(1 for S in ss if S['axis'])
    print(f'{len(ss)} columns read ({axes} left out as axes), {len(hits)} column pairs in {len(groups)} sheet pairs'
          + (f', {len(skipped)} file(s) skipped for size' if skipped else ''))
    if o.out: json.dump(dict(columns=len(ss), axes=axes, files=files, skipped=skipped, groups=groups), open(o.out, 'w'), indent=1)
    return hits

if __name__ == '__main__': main()
