"""datarepeats.py finds a column of measurements repeated in another table with a few values changed, names the kind of
each change, and stays quiet on independent columns and on axes (voltage steps, a log dose axis) that every table
repeats, while still comparing p-values and columns of tiny measured values, which look round after 10**x or 2**x.
All data are simulated. No network.
run: python tests/test_datarepeats.py"""
import os, sys, csv, json, math, random, tempfile, zipfile
from xml.sax.saxutils import escape
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import datarepeats as dr

def write_xlsx(path, sheets):
    """Minimal workbook: {name: rows}; text cells as shared strings in the first sheet, inline strings in the others."""
    shared, sheet_xml = [], []
    for n, (name, rows) in enumerate(sheets.items()):
        cells = []
        for i, r in enumerate(rows):
            cs = []
            for j, v in enumerate(r):
                ref = dr.col_letter(j) + str(i + 1)
                if v == '': continue
                if dr.number(str(v)) is not None:
                    cs.append(f'<c r="{ref}"><v>{v}</v></c>')
                elif n == 0:
                    shared.append(str(v)); cs.append(f'<c r="{ref}" t="s"><v>{len(shared) - 1}</v></c>')
                else:
                    cs.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(str(v))}</t></is></c>')
            cells.append(f'<row r="{i + 1}">{"".join(cs)}</row>')
        sheet_xml.append('<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
                         + ''.join(cells) + '</sheetData></worksheet>')
    m = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    r = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    with zipfile.ZipFile(path, 'w') as z:
        z.writestr('[Content_Types].xml', '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
        z.writestr('xl/workbook.xml', f'<workbook xmlns="{m}" xmlns:r="{r}"><sheets>' + ''.join(
            f'<sheet name="{escape(nm)}" sheetId="{k + 1}" r:id="rId{k + 1}"/>' for k, nm in enumerate(sheets)) + '</sheets></workbook>')
        z.writestr('xl/_rels/workbook.xml.rels', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + ''.join(
            f'<Relationship Id="rId{k + 1}" Type="x" Target="worksheets/sheet{k + 1}.xml"/>' for k in range(len(sheets))) + '</Relationships>')
        for k, x in enumerate(sheet_xml): z.writestr(f'xl/worksheets/sheet{k + 1}.xml', x)
        z.writestr('xl/sharedStrings.xml', f'<sst xmlns="{m}">' + ''.join(f'<si><t>{escape(s)}</t></si>' for s in shared) + '</sst>')

def main():
    rng = random.Random(2026)
    meas = lambda n: [f'{rng.uniform(-1, 1.2):.5f}' for _ in range(n)]
    volts = [str(v) for v in range(-80, 50, 10)]                       # 13 steps, same in every table
    # Table A (CSV): voltage axis, then four measured columns of 90 values each (360 values).
    cols = [meas(90) for _ in range(4)]
    a_rows = [['Voltage (mV)'] + [f'cell {k + 1}' for k in range(4)]]
    a_rows += [[volts[i] if i < 13 else ''] + [c[i] for c in cols] for i in range(90)]
    # Table B (XLSX, sheet "ED"): the same four columns with 20 values changed (5 to 1, 5 sign, 5 one digit, 5 other).
    edited = [list(c) for c in cols]
    spots = rng.sample([(k, i) for k in range(4) for i in range(90)], 20)
    for n, (k, i) in enumerate(spots):
        v = edited[k][i]
        edited[k][i] = ['1', v[1:] if v.startswith('-') else '-' + v, v[:3] + '9' + v[3:], f'{rng.uniform(2, 3):.5f}'][n % 4]
    want_kinds = {'whole number': 5, 'sign': 5, 'one character': 5, 'other': 5}
    b_rows = [['Voltage (mV)'] + [f'cell {k + 1}' for k in range(4)]]
    b_rows += [[volts[i] if i < 13 else ''] + [c[i] for c in edited] for i in range(90)]
    # Control sheet: the voltage axis again and three independent columns; one column of A shifted down by 2 rows.
    # A log10 dose axis (many digits, but round after 10**x) twice, 3 rows apart: an axis, not a match.
    ctrl = [['Voltage (mV)', 'other 1', 'other 2', 'other 3', 'blank', 'shifted', 'log dose', 'log dose again']]
    indep = [meas(60) for _ in range(3)]
    ctrl += [[volts[i] if i < 13 else '', indep[0][i], indep[1][i], indep[2][i], '', '', '', ''] for i in range(60)]
    for i in range(20): ctrl[3 + i][5] = cols[0][10 + i]
    logs = [f'{math.log10(c):.5f}' for c in (0.005, 0.02, 0.05, 0.2, 0.5, 2, 5, 20, 50, 200)]
    for i, v in enumerate(logs): ctrl[1 + i][6] = v; ctrl[4 + i][7] = v
    # Two sheets that repeat a p-value column (near 0, so 10**p is close to 1) and a column of tiny measured values
    # (0.0001-0.0003, so 2**x is close to 1): real data, to be compared, not left out as axes.
    pv = [f'{rng.uniform(1, 9):.3f}e-{rng.randint(5, 12):02d}' for _ in range(12)]
    tiny = [f'{rng.uniform(0.0001, 0.0003):.7f}' for _ in range(12)]
    stats = [['p', 'tiny']] + [[a, b] for a, b in zip(pv, tiny)]
    d = tempfile.mkdtemp(); fa, fb = os.path.join(d, 'table_a.csv'), os.path.join(d, 'table_b.xlsx')
    with open(fa, 'w', newline='') as f: csv.writer(f).writerows(a_rows)
    write_xlsx(fb, {'ED': b_rows, 'control': ctrl, 'stats': stats, 'stats again': stats})
    assert dr.axis_like([dr.number(v) for v in logs]) and not dr.axis_like([0.678] * 10), 'log axis yes, constant no'
    assert not dr.axis_like([dr.number(v) for v in pv]) and not dr.axis_like([dr.number(v) for v in tiny])

    t = dr.read_table(fb)
    assert t['ED'][0][1] == 'cell 1' and t['control'][0][5] == 'shifted', 'shared and inline strings read'
    assert t['ED'][1][1] == edited[0][0]
    try:                                     # a workbook saved by a real spreadsheet library reads the same
        import openpyxl
        wb = openpyxl.Workbook(); wb.remove(wb.active)
        for name, rows in (('ED', b_rows), ('control', ctrl)):
            ws = wb.create_sheet(name)
            for r in rows: ws.append([float(v) if dr.number(v) is not None else (v or None) for v in r])
        f2 = os.path.join(d, 'table_b_openpyxl.xlsx'); wb.save(f2)
        t2 = dr.read_table(f2)
        for i in range(1, 91):
            for j in range(1, 5): assert float(t2['ED'][i][j]) == float(t['ED'][i][j]), (i, j)
        assert t2['control'][0][5] == 'shifted'
    except ImportError:
        pass

    hits = dr.main([fa, fb, '--out', os.path.join(d, 'hits.json')])
    out = json.load(open(os.path.join(d, 'hits.json')))
    assert out['axes'] >= 2 and not out['skipped'], (out['axes'], out['skipped'])
    g = [x for x in out['groups'] if x['a_file'] == 'table_a.csv' and x['b_sheet'] == 'ED']
    assert len(g) == 1 and len(g[0]['pairs']) == 4 and g[0]['identical'] == 340 and g[0]['aligned'] == 360, g
    st = [x for x in out['groups'] if (x['a_sheet'], x['b_sheet']) == ('stats', 'stats again')]
    assert len(st) == 1 and len(st[0]['pairs']) == 2 and st[0]['identical'] == 24, st
    assert len(out['groups']) == 4, [(x['a_file'], x['a_sheet'], x['b_sheet']) for x in out['groups']]
    cells = {x['file']: x['cells'] for x in out['files']}
    big = max(cells, key=cells.get); cut = sum(cells.values()) // 2
    assert min(cells.values()) <= cut < cells[big], cells
    so = os.path.join(d, 'small.json')
    dr.main([fa, fb, '--max-cells', str(cut), '--out', so])            # the file with more cells is skipped
    sm = json.load(open(so))
    assert {x['file']: x['cells'] for x in sm['files']}[big] == f'>{cut}', sm['files']    # skipped, still listed
    assert [x['file'] for x in sm['skipped']] == [big] and sm['columns'] > 0, sm['skipped']
    assert not any(big in (x['a_file'], x['b_file']) for x in sm['groups'])
    ab = [h for h in hits if h['a']['file'] == 'table_a.csv' and h['b']['sheet'] == 'ED' and h['offset'] == 0]
    assert len(ab) == 4, [(h['a'], h['b']) for h in hits]
    assert all(h['a']['col'] == h['b']['col'] for h in ab), 'each column matches its own copy'
    assert sum(h['identical'] for h in ab) == 340 and sum(h['aligned'] for h in ab) == 360, [h['identical'] for h in ab]
    kinds = {}
    for h in ab:
        for k, v in h['difference_kinds'].items(): kinds[k] = kinds.get(k, 0) + v
    assert kinds == want_kinds, kinds
    shifted = [h for h in hits if h['b']['label'] == 'shifted' or h['a']['label'] == 'shifted']
    # Rows 11-30 of column B shown again 2 rows down a third sheet: found against table A (all 20) and against
    # its edited copy in ED (fewer, since some of the 20 changes fall in that stretch); offset is 10 rows either way.
    assert len(shifted) == 2 and all(h['offset'] == 10 and h['aligned'] == 20 for h in shifted), shifted
    assert sorted(h['a']['file'] + h['a']['sheet'] for h in shifted) == ['table_a.csv', 'table_b.xlsxED']
    assert [h['identical'] for h in shifted if h['a']['file'] == 'table_a.csv'] == [20]
    others = [h for h in hits if h not in ab and h not in shifted and h['a']['sheet'] != 'stats']
    assert not others, [(h['a'], h['b'], h['identical']) for h in others]   # no voltage axis, no independent columns
    print('ok:', len(hits), 'pairs; 340 of 360 identical across 4 columns, changes', kinds, '; controls quiet')

if __name__ == '__main__': main()
