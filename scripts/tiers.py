"""Second pass over triage.json: split "same" into label / similar / tier1 and write a contact sheet of tier1.
usage: tiers.py <work root> <out prefix> <PMCID> [<PMCID> ...]
  label    matched region under 15% of the smaller panel (scale bars, panel letters, label text)
  partial  under 30 consistent points and the two panels differ outside the matched region (imaging stages, holders)
  similar  blurred grey correlation under 0.95 or weakest colour channel under 0.90 (same layout, different data:
           embedding plots coloured by another gene, one animal at another time point, recoloured channels)
  tier1    the rest -> a person looks at these. "moved" marks rotation over 5 degrees, a mirror, or scale outside 0.9-1.1.
Thresholds are provisional and come from the first baseline run."""
import sys, json, os, collections
import numpy as np, cv2
root, out, ids = sys.argv[1], sys.argv[2], sys.argv[3:]
def tier(t):
    if t['type'] != 'same': return t['type']
    if t['overlap_share'] < 0.15: return 'label'
    if t.get('zncc_whole', 1) < 0.8 and t['inliers'] < 30: return 'partial'   # few points in a small region, rest of the panels differ (imaging stage, holder)
    moved = abs(t['angle']) > 5 or t.get('flip') or not 0.9 <= t['scale'] <= 1.1
    if moved and t['inliers'] >= 50: return 'tier1'          # many consistent points after a rotation, mirror or rescale
    if t['zncc'] < 0.95 or t['min_channel'] < 0.90: return 'similar'
    return 'tier1'
tot = collections.Counter(); T1 = []; per = {}
for i in ids:
    p = f'{root}/{i}/triage/triage.json'
    if not os.path.exists(p): continue
    c = collections.Counter()
    for t in json.load(open(p)):
        k = tier(t); c[k] += 1
        if k == 'tier1':
            t['paper'] = i; t['moved'] = bool(abs(t['angle']) > 5 or t.get('flip') or not 0.9 <= t['scale'] <= 1.1); T1.append(t)
    tot += c; per[i] = dict(c)
json.dump(dict(total=dict(tot), per_paper=per, tier1=T1), open(out + '.json', 'w'), indent=1)
print('papers', len(per), dict(tot)); print('tier1 per paper:', sorted((v.get('tier1', 0) for v in per.values()), reverse=True))
print('tier1 moved:', sum(t['moved'] for t in T1), ' tier1 across two images:', sum(t['a'] != t['b'] for t in T1))
T1.sort(key=lambda t: (not t['moved'], t['a'] == t['b'], -t['inliers']))
for k in range(0, min(len(T1), 240), 24):
    rows = []
    for t in T1[k:k+24]:
        im = cv2.imread(f"{root}/{t['paper']}/panelscan/{t['pic']}"); s = min(470 / im.shape[1], 200 / im.shape[0]); im = cv2.resize(im, None, fx=s, fy=s)
        row = np.full((222, 480, 3), 255, np.uint8); row[20:20+im.shape[0], :im.shape[1]] = im
        cv2.putText(row, f"{t['paper']} {t['pic'][:4]} inl {t['inliers']} z {t['zncc']} ov {t['overlap_share']} sc {t['scale']} r {t['angle']}{' X' if t['a']!=t['b'] else ''}", (2, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 0, 255), 1); rows.append(row)
    while len(rows) % 4: rows.append(np.full((222, 480, 3), 255, np.uint8))
    cv2.imwrite(f'{out}_{k//24:02d}.jpg', np.vstack([np.hstack(rows[i:i+4]) for i in range(0, len(rows), 4)]))
