"""Scan a short list of papers together and list the pairs of panels that sit in two different papers.

usage: scan_together.py <folder with one subfolder per paper> <new outdir> [--min-papers 2]

The output folder must be new or empty: nothing is deleted or overwritten, and a run that stops leaves no across.json.

Each subfolder holds one paper's figure images as png, either directly or in its own "in" folder, as run_local.sh and
run_paper.sh leave them (work/local/<name>/in). The subfolder's name is the paper's name in the output.

All panels go into one pool and are compared with the scripts as they are: panelscan.py, then triage.py and tiers.py.
Matches inside one paper are dropped right after panelscan.py; the one-paper report already lists those. What is left
is written to <outdir>/across.json, with one card per pair in <outdir>/cards/ (context_card.py).

This is not a search of the literature. It compares the papers that you give it, tens and not thousands: the time grows
with the number of panels, and so does the memory (docs/METHOD.md, "Across papers"). A pair is a lead for a person,
as in a one-paper report: two papers can share a picture for an ordinary reason, such as a figure reprinted with
permission or a control that both papers describe as shared.
"""
import os, sys, json, glob, shutil, argparse, subprocess, collections
HERE = os.path.dirname(os.path.abspath(__file__))

def papers_in(root):
    """{subfolder name: [png, ...]} for every subfolder that holds png files, directly or under in/. Names are kept as they are."""
    out = {}
    for d in sorted(os.listdir(root)):
        p = os.path.join(root, d)
        if not os.path.isdir(p): continue
        e = glob.escape(p)                      # a folder name may hold [, * or ?
        files = sorted(glob.glob(os.path.join(e, 'in', '*.png'))) or sorted(glob.glob(os.path.join(e, '*.png')))
        if files: out[d] = files
    return out

def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('root'); ap.add_argument('out'); ap.add_argument('--min-papers', type=int, default=2)
    a = ap.parse_args()
    if not os.path.isdir(a.root): sys.exit(f'not a folder: {a.root}')
    papers = papers_in(a.root)
    if len(papers) < a.min_papers:
        sys.exit(f'{len(papers)} subfolder(s) with png files in {a.root}; at least {a.min_papers} papers are needed to compare across papers')
    if os.path.exists(a.out) and (not os.path.isdir(a.out) or os.listdir(a.out)):
        sys.exit(f'{a.out} exists and is not empty. Give a new folder: nothing is deleted or overwritten here, and results of an earlier run must not mix with this one')
    P = os.path.join(a.out, 'POOL'); src = os.path.join(P, 'in'); os.makedirs(src)
    # In the pool a picture is called <number of its paper>__<its own name>. The paper is looked up by that number,
    # never read back out of a folder name, so two folder names cannot be taken for one another.
    names = sorted(papers); number = {f'{n:04d}': name for n, name in enumerate(names)}
    def paper_of(pooled): return number[pooled[:4]]
    for n, name in enumerate(names):
        for f in papers[name]: shutil.copyfile(f, os.path.join(src, f'{n:04d}__{os.path.basename(f)}'))
    pooled = sum(len(v) for v in papers.values())
    if len(os.listdir(src)) != pooled: sys.exit(f'{pooled} pictures were to be pooled and {len(os.listdir(src))} are in {src}')
    def run(*args):
        r = subprocess.run([sys.executable, *args], capture_output=True, text=True)
        if r.returncode: sys.exit(f'{os.path.basename(args[0])} failed:\n{r.stderr[-800:]}')
        return r.stdout
    hits_file = os.path.join(P, 'panelscan', 'hits.json')
    log = run(os.path.join(HERE, 'panelscan.py'), src, os.path.join(P, 'panelscan'), '10')
    panels = int(log.strip().splitlines()[-1].split()[0])
    if not os.path.isfile(hits_file): sys.exit(f'panelscan.py ended without an error and did not write {hits_file}')
    hits = json.load(open(hits_file)); across = [h for h in hits if paper_of(h['a']) != paper_of(h['b'])]
    json.dump(hits, open(os.path.join(P, 'panelscan', 'hits_all.json'), 'w'), indent=1)
    json.dump(across, open(hits_file, 'w'), indent=1)
    pairs = []
    def written(f, by):
        if not os.path.isfile(f): sys.exit(f'{by} ended without an error and did not write {f}')
        return json.load(open(f))
    if across:
        run(os.path.join(HERE, 'triage.py'), src, hits_file, os.path.join(P, 'triage'))
        written(os.path.join(P, 'triage', 'triage.json'), 'triage.py')
        run(os.path.join(HERE, 'tiers.py'), a.out, os.path.join(a.out, 'tiers'), 'POOL')
        pairs = written(os.path.join(a.out, 'tiers.json'), 'tiers.py')['tier1']
        if pairs:                               # one card for every pair: the limit is the number of pairs
            cards = os.path.join(a.out, 'cards')
            run(os.path.join(HERE, 'context_card.py'), '--per-paper', '0', os.path.join(a.out, 'tiers.json'), a.out, cards, str(len(pairs)))
            meta = written(os.path.join(cards, 'cards.json'), 'context_card.py')
            same = len(meta) == len(pairs) and all(m['card'] == n and (m['a'], m['box_a'], m['b'], m['box_b']) == (q['a'], q['box_a'], q['b'], q['box_b'])
                                                   for n, (m, q) in enumerate(zip(meta, pairs)))
            if not same: sys.exit(f'{len(pairs)} pairs and {len(meta)} cards, or cards that show other panels than the pairs: {cards}')
            missing = [n for n in range(len(pairs)) if not os.path.isfile(os.path.join(cards, f'card_{n:03d}.jpg')) or not os.path.getsize(os.path.join(cards, f'card_{n:03d}.jpg'))]
            if missing: sys.exit(f'{len(missing)} of {len(pairs)} cards were not written, the first is card {missing[0]:03d}: {cards}')
    for n, q in enumerate(pairs):
        q['paper_a'], q['paper_b'] = paper_of(q['a']), paper_of(q['b']); q['file_a'], q['file_b'] = q['a'][6:], q['b'][6:]; q['card'] = f'card_{n:03d}.jpg'
    by = collections.Counter(tuple(sorted((q['paper_a'], q['paper_b']))) for q in pairs)
    res = dict(papers=len(papers), images=sum(len(v) for v in papers.values()), panels=panels,
               matches_inside_one_paper=len(hits) - len(across), matches_across_papers=len(across),
               pairs_for_a_person=len(pairs), cards_written=len(pairs), pool_names={k: v for k, v in number.items()}, by_two_papers=[dict(papers=list(k), pairs=n) for k, n in by.most_common()], pairs=pairs)
    json.dump(res, open(os.path.join(a.out, 'across.json'), 'w'), indent=1)
    print(f"{res['papers']} papers, {res['images']} images, {panels} panels")
    print(f"{len(across)} matches across papers ({len(hits) - len(across)} inside one paper, left to the one-paper report)")
    print(f"{len(pairs)} pair(s) across papers for a person to look at" + (f", in {len(by)} pair(s) of papers" if pairs else ''))
    print('written:', os.path.join(a.out, 'across.json') + (' and cards in ' + os.path.join(a.out, 'cards') if pairs else ''))

if __name__ == '__main__': main()
