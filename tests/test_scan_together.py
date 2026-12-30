"""scan_together.py on made-up figures. No network, no real papers.
Three "papers". One panel appears in paper1 and in paper2: listed. Another appears twice inside paper1: not listed,
because the one-paper report has it. paper3 shares nothing. One paper alone is refused with a plain message.
run: python tests/test_scan_together.py"""
import os, sys, json, subprocess, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', 'scripts'); sys.path.insert(0, HERE)
from test_synthetic import texture
from test_triage import word_box, small_photo

def run(*a): return subprocess.run([sys.executable, os.path.join(S, 'scan_together.py'), *a], capture_output=True, text=True)

def figure(*seeds):
    fig = np.full((300, 40 + 260 * len(seeds), 3), 255, np.uint8)
    for i, s in enumerate(seeds): fig[40:260, 40 + 260 * i:260 + 260 * i] = texture(s)
    return fig

def main():
    d = tempfile.mkdtemp(); root = os.path.join(d, 'papers')
    for name, sub, seeds in (('paper1', 'in', (1, 2, 2)), ('paper2', '', (3, 1)), ('paper3', '', (4, 5))):
        p = os.path.join(root, name, sub); os.makedirs(p); cv2.imwrite(os.path.join(p, 'fig1.png'), figure(*seeds))
    out = os.path.join(d, 'out'); r = run(root, out)
    assert r.returncode == 0, r.stderr[-600:]
    j = json.load(open(os.path.join(out, 'across.json')))
    assert j['papers'] == 3 and j['images'] == 3 and j['panels'] == 7, (j['papers'], j['images'], j['panels'])
    assert j['matches_inside_one_paper'] >= 1, 'the panel repeated inside paper1 was not matched at all'
    assert j['pairs_for_a_person'] == 1, [(q['paper_a'], q['paper_b']) for q in j['pairs']]
    q = j['pairs'][0]
    assert {q['paper_a'], q['paper_b']} == {'paper1', 'paper2'}, q
    assert j['by_two_papers'] == [dict(papers=['paper1', 'paper2'], pairs=1)], j['by_two_papers']
    assert os.path.exists(os.path.join(out, 'cards', 'card_000.jpg')), 'no card for the pair'
    alone = os.path.join(d, 'alone'); os.makedirs(os.path.join(alone, 'paper1')); cv2.imwrite(os.path.join(alone, 'paper1', 'fig1.png'), figure(1, 2))
    r = run(alone, os.path.join(d, 'out2'))
    assert r.returncode != 0 and 'at least 2 papers are needed' in r.stderr, r.stderr[-200:]
    assert q['file_a'] == q['file_b'] == 'fig1.png' and q['card'] == 'card_000.jpg' and j['cards_written'] == 1, q
    r = run(root, out)
    assert r.returncode != 0 and 'exists and is not empty' in r.stderr, 'a second run into the same folder must be refused'
    # Folder names that the first version took for one another, or read as a pattern. One shared panel each time, between the two named.
    for k, (shared, other) in enumerate(((('paper__a', 'paper_b'), 'paper_a'), (('A', 'A_'), 'B'), (('lab___x', 'z'), 'lab'), (('lab[1]', 'B'), 'lab1'))):
        root = os.path.join(d, f'names{k}')
        for name, seeds in ((shared[0], (11, 12)), (shared[1], (13, 11)), (other, (14, 15))):
            os.makedirs(os.path.join(root, name)); cv2.imwrite(os.path.join(root, name, 'f.png'), figure(*seeds))
        out = os.path.join(d, f'names{k}_out'); r = run(root, out); assert r.returncode == 0, r.stderr[-600:]
        j = json.load(open(os.path.join(out, 'across.json')))
        assert j['papers'] == 3 and j['images'] == 3, (shared, other, j['papers'], j['images'])
        assert j['by_two_papers'] == [dict(papers=sorted(shared), pairs=1)], (shared, other, j['by_two_papers'])
    # An output folder whose name is also a pattern must not touch its neighbour.
    near = os.path.join(d, 'out1', 'POOL', 'in'); os.makedirs(near); keep = os.path.join(near, 'keep.png'); cv2.imwrite(keep, figure(1))
    r = run(os.path.join(d, 'papers'), os.path.join(d, 'out[1]'))
    assert r.returncode == 0 and os.path.exists(keep) and os.path.exists(os.path.join(d, 'out[1]', 'across.json')), 'out[1] must be written and out1 left alone'
    # Printed words repeated across two papers are not left for a person, while a repeated photograph of the same size still is (#76).
    wroot = os.path.join(d, 'words')
    w1, w2, sp = word_box('ARG 128'), word_box('LEU 245', dark=True), small_photo(61)
    for name in ('draw1', 'draw2'):
        p = os.path.join(wroot, name); os.makedirs(p)
        fig = np.full((240, 520, 3), 255, np.uint8)
        for k, tile in enumerate((w1, w2, sp)): fig[80:80 + tile.shape[0], 40 + 160 * k:40 + 160 * k + tile.shape[1]] = tile
        cv2.imwrite(os.path.join(p, 'fig.png'), fig)
    wout = os.path.join(d, 'words_out'); r = run(wroot, wout)
    assert r.returncode == 0, r.stderr[-600:]
    wj = json.load(open(os.path.join(wout, 'across.json')))
    assert wj['matches_across_papers'] >= 3, wj['matches_across_papers']
    assert wj['pairs_for_a_person'] == 1, [(q['box_a'], q['box_b'], q.get('graphic_a'), q.get('graphic_b')) for q in wj['pairs']]
    assert min(wj['pairs'][0]['box_a'][0], wj['pairs'][0]['box_b'][0]) >= 340, wj['pairs'][0]   # only the photograph (third tile) stayed
    print('ok: 3 papers pooled; the panel shared by two papers is listed with a card; the repeat inside one paper is not; one paper alone is refused; '
          'look-alike and pattern-like folder names are kept apart; a used output folder is refused; '
          'printed words across two drawings are set aside while a photograph of the same size stays')

if __name__ == '__main__': main()
