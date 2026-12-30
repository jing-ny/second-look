"""Second pass over triage.json: split "same" into label / similar / tier1 and write a contact sheet of tier1.
usage: tiers.py <work root> <out prefix> <PMCID> [<PMCID> ...]
  label    matched region under 15% of the smaller panel, or both panels look like sharp printed letter strokes on a
           smooth ground (#76: printed words in drawings, plot labels, numeric tables; keeps photos, blots and charts)
  partial  under 30 consistent points and the two panels differ outside the matched region (imaging stages, holders)
  channel, different   one staining layer the same and another, about as strong in both panels, not the same -> tier1 (#78);
           a channel beside its merge stays set aside. Both types, because the grey picture hides blue (weight 0.11) but not
           green or red: with another red or green layer on top the pair is typed "different" before "channel"
  different, under print   the grey correlation is low only because of white print on one panel (a scale bar, a label,
           arrowheads): with near-white pixels left out every colour channel agrees at 0.90 or more -> tier1 (#92);
           not when a channel is there in one panel and missing in the other (a picture beside its merge), nor when
           under half of the matched region is left (a light ground)
  similar  blurred grey correlation under 0.95 or weakest colour channel under 0.90 (same layout, different data:
           embedding plots coloured by another gene, one animal at another time point, recoloured channels)
  similar, small print   an exception to "similar" (#101): the white print is smaller, so the grey correlation stays at 0.8 or
           more and the pair is typed "same". With near-white pixels left out it meets the limits of tier 1 itself (grey 0.95,
           channels 0.90, and the conditions of #92), and 30 or more consistent points lie outside the print -> tier1
  strong   an exception to "similar" (#75): 100 or more consistent points over 30% of the smaller panel, grey correlation
           0.90 or more and every colour channel within 0.03 of it -> tier1 (on pictures printed in grey the channel
           condition always holds, because the channels are equal)
  tier1    the rest -> a person looks at these. "moved" marks rotation over 5 degrees, a mirror, or scale outside 0.9-1.1.
Thresholds are provisional, come from the first baseline run and live in thresholds.py.
A hit picture missing from <work root>/<PMCID>/panelscan/ is left off the contact sheet with a warning."""
import sys, json, os, collections
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I does not add the script's folder
from thresholds import *
def moved(t): return bool(abs(t['angle']) > MOVED_ANGLE or t.get('flip') or not MOVED_SCALE[0] <= t['scale'] <= MOVED_SCALE[1])
def strong(t):
    return bool(t['inliers'] >= STRONG_INLIERS and t['overlap_share'] >= STRONG_SHARE and t['zncc'] >= STRONG_ZNCC
                and t['min_channel'] >= t['zncc'] - STRONG_CHANNEL_GAP)
def layer(t):
    """One colour channel is the same picture and another, about as strong in both panels, is not. A channel beside its merge
    does not look like this: there the channel that differs is much stronger in one panel, because the merge adds to it."""
    c = [v for v in t.get('channels', {}).values() if not v['minor']]
    even = lambda v: min(v['spread_a'], v['spread_b']) >= LAYER_EVEN * max(v['spread_a'], v['spread_b'])
    return any(v['r'] >= LAYER_SAME for v in c) and any(even(v) and v['r'] < LAYER_OTHER for v in c)
def graphic_region(g):
    """One matched region looks like printed words or plot labels rather than a photograph, blot or chart (#76)."""
    if not g: return False
    smooth = g.get('smooth') or 0.0; sharp = g.get('sharp') or 0.0; edge = g.get('edge_p95') or 0.0
    ortho = g.get('ortho') or 0.0; glyph = g.get('glyph') or 0.0
    if ortho < GRAPHIC_ORTHO or glyph < GRAPHIC_GLYPH: return False
    return bool((smooth >= GRAPHIC_SMOOTH and sharp >= GRAPHIC_SHARP and edge >= GRAPHIC_EDGE)
                or (sharp >= GRAPHIC_STROKE_SHARP and edge >= GRAPHIC_STROKE))
def graphic_match(t):
    """Both matched regions look like printed words or plot labels (#76)."""
    if 'graphic_a' in t or 'graphic_b' in t:
        return graphic_region(t.get('graphic_a')) and graphic_region(t.get('graphic_b'))
    return graphic_region(t.get('graphic'))
def under_print(t):
    """The same picture under white print (a scale bar, a label, arrowheads) that only one panel carries, or that sits elsewhere
    in the other. The print pulls the grey correlation down, so the pair is typed "different"; with the near-white pixels left out,
    every channel agrees."""
    every = list(t.get('channels', {}).values()); c = [v for v in every if not v['minor']]
    # a channel that is there in one panel and all but missing in the other, however faint: a picture beside its merge, not print
    one_sided = any(max(v['spread_a'], v['spread_b']) >= CH_EMPTY_STD and min(v['spread_a'], v['spread_b']) < CH_WEAK_RATIO * max(v['spread_a'], v['spread_b']) for v in every)
    if t.get('not_white', 0) < UNDER_PRINT_SHARE: return False   # a light ground: most of the region is left out, and what only one panel has goes with it
    return bool(c and not one_sided and all(v['r'] >= UNDER_PRINT for v in c) and any(max(v['spread_a'], v['spread_b']) >= UNDER_PRINT_SPREAD for v in c))
def small_print(t):
    """The same, with less white print: the pair is typed "same" and only just misses tier 1. The points have to lie on the picture:
    two plots, or two pictures under the same print, also match on the print itself."""
    return bool(under_print(t) and t.get('zncc_not_white', 0) >= SIMILAR_ZNCC and t.get('points_not_white', 0) >= PARTIAL_INLIERS)
def tier(t):
    if t['type'] == 'different' and under_print(t) and t['overlap_share'] >= LABEL_SHARE and t['inliers'] >= PARTIAL_INLIERS and not graphic_match(t): return 'tier1'   # #92
    if t['type'] in ('channel', 'different') and layer(t) and t['overlap_share'] >= LABEL_SHARE and t['inliers'] >= PARTIAL_INLIERS and not graphic_match(t): return 'tier1'   # not on a handful of points: heat-map cells do this
    if t['type'] != 'same': return t['type']
    if t['overlap_share'] < LABEL_SHARE or graphic_match(t): return 'label'
    if t.get('zncc_whole', 1) < PARTIAL_ZNCC_WHOLE and t['inliers'] < PARTIAL_INLIERS: return 'partial'   # few points in a small region, rest of the panels differ (imaging stage, holder)
    if moved(t) and t['inliers'] >= MOVED_INLIERS: return 'tier1'          # many consistent points after a rotation, mirror or rescale
    if strong(t): return 'tier1'                                           # very many points on one placement and no channel apart from the grey picture
    if small_print(t): return 'tier1'                                      # only white print on one panel kept it under the limits below (#101)
    if t['zncc'] < SIMILAR_ZNCC or t['min_channel'] < SIMILAR_CHANNEL: return 'similar'
    return 'tier1'
if __name__ == '__main__':
    root, out, ids = sys.argv[1], sys.argv[2], sys.argv[3:]
    tot = collections.Counter(); T1 = []; per = {}
    for i in ids:
        p = f'{root}/{i}/triage/triage.json'
        if not os.path.exists(p): continue
        c = collections.Counter()
        for t in json.load(open(p)):
            k = tier(t); c[k] += 1
            if k == 'tier1':
                t['paper'] = i; t['moved'] = moved(t); T1.append(t)
        tot += c; per[i] = dict(c)
    json.dump(dict(total=dict(tot), per_paper=per, tier1=T1), open(out + '.json', 'w'), indent=1)
    print('papers', len(per), dict(tot)); print('tier1 per paper:', sorted((v.get('tier1', 0) for v in per.values()), reverse=True))
    print('tier1 moved:', sum(t['moved'] for t in T1), ' tier1 across two images:', sum(t['a'] != t['b'] for t in T1))
    T1.sort(key=lambda t: (not t['moved'], t['a'] == t['b'], -t['inliers']))
    for k in range(0, min(len(T1), 240), 24):
        rows = []
        for t in T1[k:k+24]:
            f = f"{root}/{t['paper']}/panelscan/{t['pic']}"; im = cv2.imread(f)
            if im is None: print('warning: missing hit picture, left off the sheet:', f, file=sys.stderr); continue
            s = min(470 / im.shape[1], 200 / im.shape[0]); im = cv2.resize(im, None, fx=s, fy=s)
            row = np.full((222, 480, 3), 255, np.uint8); row[20:20+im.shape[0], :im.shape[1]] = im
            cv2.putText(row, f"{t['paper']} {t['pic'][:4]} inl {t['inliers']} z {t['zncc']} ov {t['overlap_share']} sc {t['scale']} r {t['angle']}{' X' if t['a']!=t['b'] else ''}", (2, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 0, 255), 1); rows.append(row)
        if not rows: continue
        while len(rows) % 4: rows.append(np.full((222, 480, 3), 255, np.uint8))
        cv2.imwrite(f'{out}_{k//24:02d}.jpg', np.vstack([np.hstack(rows[i:i+4]) for i in range(0, len(rows), 4)]))
