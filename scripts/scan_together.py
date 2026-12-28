"""Scan a short list of papers together and list the pairs of panels that sit in two different papers.

usage: scan_together.py <folder with one subfolder per paper> <outdir> [--min-papers 2]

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
HERE = os.path.dirname(os.path.abspath(__file__)); SEP = '__'

def papers_in(root):
    """{name: [png, ...]} for every subfolder that holds png files, directly or under in/."""
    out = {}
    for d in sorted(os.listdir(root)):
        p = os.path.join(root, d)
        if not os.path.isdir(p): continue
        files = sorted(glob.glob(os.path.join(p, 'in', '*.png'))) or sorted(glob.glob(os.path.join(p, '*.png')))
        if files: out[d.replace(SEP, '_')] = files
    return out

def paper_of(name): return name.split(SEP)[0]

def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('root'); ap.add_argument('out'); ap.add_argument('--min-papers', type=int, default=2)
    a = ap.parse_args()
    if not os.path.isdir(a.root): sys.exit(f'not a folder: {a.root}')
    papers = papers_in(a.root)
    if len(papers) < a.min_papers:
        sys.exit(f'{len(papers)} subfolder(s) with png files in {a.root}; at least {a.min_papers} papers are needed to compare across papers')
    P = os.path.join(a.out, 'POOL'); src = os.path.join(P, 'in'); os.makedirs(src, exist_ok=True)
    for old in glob.glob(os.path.join(src, '*.png')): os.remove(old)
    for name, files in papers.items():
        for f in files: shutil.copyfile(f, os.path.join(src, name + SEP + os.path.basename(f)))
    def run(*args):
        r = subprocess.run([sys.executable, *args], capture_output=True, text=True)
        if r.returncode: sys.exit(f'{os.path.basename(args[0])} failed:\n{r.stderr[-800:]}')
        return r.stdout
    hits_file = os.path.join(P, 'panelscan', 'hits.json')
    log = run(os.path.join(HERE, 'panelscan.py'), src, os.path.join(P, 'panelscan'), '10')
    panels = int(log.strip().splitlines()[-1].split()[0])
    hits = json.load(open(hits_file)); across = [h for h in hits if paper_of(h['a']) != paper_of(h['b'])]
    json.dump(hits, open(os.path.join(P, 'panelscan', 'hits_all.json'), 'w'), indent=1)
    json.dump(across, open(hits_file, 'w'), indent=1)
    pairs = []
    if across:
        run(os.path.join(HERE, 'triage.py'), src, hits_file, os.path.join(P, 'triage'))
        run(os.path.join(HERE, 'tiers.py'), a.out, os.path.join(a.out, 'tiers'), 'POOL')
        tiers = json.load(open(os.path.join(a.out, 'tiers.json')))
        pairs = tiers['tier1']
        if pairs: run(os.path.join(HERE, 'context_card.py'), '--per-paper', '0', os.path.join(a.out, 'tiers.json'), a.out, os.path.join(a.out, 'cards'), '500')
    for q in pairs: q['paper_a'], q['paper_b'] = paper_of(q['a']), paper_of(q['b'])
    by = collections.Counter(tuple(sorted((q['paper_a'], q['paper_b']))) for q in pairs)
    res = dict(papers=len(papers), images=sum(len(v) for v in papers.values()), panels=panels,
               matches_inside_one_paper=len(hits) - len(across), matches_across_papers=len(across),
               pairs_for_a_person=len(pairs), by_two_papers=[dict(papers=list(k), pairs=n) for k, n in by.most_common()], pairs=pairs)
    json.dump(res, open(os.path.join(a.out, 'across.json'), 'w'), indent=1)
    print(f"{res['papers']} papers, {res['images']} images, {panels} panels")
    print(f"{len(across)} matches across papers ({len(hits) - len(across)} inside one paper, left to the one-paper report)")
    print(f"{len(pairs)} pair(s) across papers for a person to look at" + (f", in {len(by)} pair(s) of papers" if pairs else ''))
    print('written:', os.path.join(a.out, 'across.json') + (' and cards in ' + os.path.join(a.out, 'cards') if pairs else ''))

if __name__ == '__main__': main()
