"""Scan a random batch of open-access papers, and count what reached the short list.
usage: run_batch.py [--scan 25] [--minutes 30] [--seed N] [--out work/batch] [--ids 40000-95000] [--jobs 2] [--top 8] [--max-papers N]

Three numbers, in this order, and they are not the same thing:
  drawn     papers taken at random from the bucket (about a quarter of them get scanned)
  scanned   drawn papers whose text mentions imaging or blots often enough: only these are compared
  cards     pairs on the short list of the scanned papers, for a reader; a few papers at most are left after reading
--scan stops after that many papers scanned in this run; --max-papers after that many drawn; --minutes after that time.

What it does, until one of those limits is reached:
  1. Draws a random five-digit number from --ids and lists the articles in the PMC Open Access bucket whose number begins
     with it (numbers beginning 40000 to 94999 are roughly 2014 to 2022). Takes up to three of them at random.
  2. Keeps an article that has 4 to 45 picture files, a text file and a PDF, under 120 MB in all.
  3. Reads its text. Skips it when the text begins as a correction or retraction notice, or mentions imaging or blots
     fewer than three times.
  4. Scans the rest with run_paper.sh and sorts the matches with tiers.py. For a paper with a tier-1 pair, writes cards
     for its first --top pairs (context_card.py). Downloads of papers without such a pair are deleted.
Without --seed, the seed comes from the clock, so every run and every person draws other papers; it is printed and kept
in summary.json. The same --seed and --ids draw the same numbers, so a run can be repeated. Papers already in
<out>/papers.jsonl are not scanned again, so a second run adds to the first.

Writes, under --out (keep it in work/, which is not committed):
  summary.json   read this one: the settings, the counts, and the cards with their numbers
  papers.jsonl   one line per paper seen: skipped and why, or scanned and how many tier-1 pairs
  cards/<id>/    card_NNN.jpg and cards.json for papers with a tier-1 pair
  work/<id>/     the scan's own files;  data/<id>/  the downloaded article (papers with a pair only)

A pair on a card is a lead, not a finding: most have an ordinary reason. Read the labels next (skills/read-labels.md),
then the legend and methods, and a person compares the journal's full-size figure. Report counts, never a list of papers.
Uses the public bucket only, one request per 2 s per worker."""
import os, sys, re, json, time, random, shutil, argparse, datetime, subprocess, urllib.request, concurrent.futures as cf
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
UA = 'second-look/0.1 (+https://github.com/jing-ny/second-look)'; BUCKET = 'https://pmc-oa-opendata.s3.amazonaws.com'
WORDS = re.compile(r'western blot|immunoblot|immunofluorescen|immunohistochem|confocal|micrograph|histolog', re.I)
NOTICE = re.compile(r'\b(retract|erratum|corrigendum|correction to|expression of concern)', re.I)
PICTURE = re.compile(r'\.(jpg|jpeg|png|gif|tif)$', re.I)
MIN_FIGS, MAX_FIGS, MIN_TEXT, MAX_BYTES, MIN_WORDS, PER_DRAW, PAUSE = 4, 45, 20000, 120e6, 3, 3, 2.0

def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60).read()

def candidates(listing):
    """[(PMCID, key of its text file)] for the articles in a bucket listing that have enough to scan."""
    by = {}
    for block in re.findall(r'<Contents>(.*?)</Contents>', listing, re.S):
        k, s = re.search(r'<Key>([^<]+)</Key>', block), re.search(r'<Size>(\d+)</Size>', block)
        if k and s: by.setdefault(k.group(1).split('/')[0], []).append((k.group(1), int(s.group(1))))
    out = []
    for version in sorted(by):
        files = by[version]
        figs = [k for k, s in files if PICTURE.search(k)]
        text = [k for k, s in files if k.endswith('.txt') and s > MIN_TEXT]
        if MIN_FIGS <= len(figs) <= MAX_FIGS and text and any(k.endswith('.pdf') for k, s in files) \
                and sum(s for k, s in files) < MAX_BYTES:
            out.append((version.split('.')[0], text[0]))
    return out

def why_skip(text):
    """Reason not to scan a paper with this text, or None."""
    if NOTICE.search(text[:3000]): return 'begins as a notice'
    if len(WORDS.findall(text)) < MIN_WORDS: return 'few mentions of imaging or blots'
    return None

def scan(pid, out, top):
    """run_paper.sh, tiers.py and cards for one paper. Returns the number of tier-1 pairs, or None when nothing was scanned."""
    env = {**os.environ, 'PYTHON': sys.executable, 'DATA_ROOT': out + '/data'}
    subprocess.run(['sh', HERE + '/run_paper.sh', pid, out + '/data', out + '/work'], capture_output=True, text=True,
                   cwd=REPO, env=env, timeout=2400)
    if not os.path.exists(f'{out}/work/{pid}/triage/triage.json'): return None
    tj = f'{out}/tiers/{pid}'
    subprocess.run([sys.executable, '-I', HERE + '/tiers.py', out + '/work', tj, pid], capture_output=True, cwd=REPO, timeout=600)
    pairs = json.load(open(tj + '.json'))['tier1'] if os.path.exists(tj + '.json') else []
    if pairs and top:
        pairs.sort(key=lambda t: (not t['moved'], t['a'] == t['b'], -t['inliers']))        # the order of tiers.py's sheets
        json.dump(dict(tier1=pairs[:top]), open(tj + '.top.json', 'w'))
        subprocess.run([sys.executable, '-I', HERE + '/context_card.py', tj + '.top.json', out + '/work', f'{out}/cards/{pid}', str(top)],
                       capture_output=True, cwd=REPO, env=env, timeout=1200)
    if not pairs: shutil.rmtree(f'{out}/data/{pid}', ignore_errors=True)
    return len(pairs)

def one(pid, textkey, out, top):
    t, row = time.time(), {'id': pid}
    try:
        text = get(f'{BUCKET}/{textkey}').decode('utf-8', 'replace'); time.sleep(PAUSE)
        skip = why_skip(text)
        if skip: row['skip'] = skip
        else:
            n = scan(pid, out, top)
            if n is None: row['skip'] = 'no figures to scan'
            else: row['tier1'] = n
    except Exception as e:
        row['error'] = repr(e)[:200]
    row['seconds'] = round(time.time() - t); return row

def rows(out):
    p = out + '/papers.jsonl'
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []

def summary(out, settings):
    """Counts over every paper in papers.jsonl, and the cards written, without the papers' text."""
    rs = rows(out); skipped = {}
    for r in rs:
        if 'skip' in r: skipped[r['skip']] = skipped.get(r['skip'], 0) + 1
    scanned = [r for r in rs if 'tier1' in r]; cards = []
    for r in scanned:
        cj = f'{out}/cards/{r["id"]}/cards.json'
        if os.path.exists(cj):
            for c in json.load(open(cj)):
                cards.append(dict(card=f'{out}/cards/{r["id"]}/card_{c["card"]:03d}.jpg', paper=r['id'], a=c.get('a'), b=c.get('b'),
                                  inliers=c.get('inliers'), scale=c.get('scale'), angle=c.get('angle'), zncc=c.get('zncc'),
                                  overlap_share=c.get('overlap_share'), moved=c.get('moved')))
    return dict(tool='run_batch.py', utc=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), **settings,
                counts=dict(seen=len(rs), skipped=skipped, scanned=len(scanned), with_tier1_pair=sum(r['tier1'] > 0 for r in scanned),
                            errors=sum('error' in r for r in rs), cards=len(cards)),
                note='A pair on a card is a lead, not a finding. Read the labels, then the legend and methods; a person compares '
                     'the full-size figure. Report counts, never a list of papers.',
                cards=cards)

def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    a.add_argument('--minutes', type=float, default=30); a.add_argument('--seed', type=int, default=None, help='omit for a seed from the clock')
    a.add_argument('--out', default='work/batch'); a.add_argument('--ids', default='40000-95000')
    a.add_argument('--jobs', type=int, default=2); a.add_argument('--top', type=int, default=8)
    a.add_argument('--max-papers', type=int, default=0, help='stop after this many papers drawn in this run (0: no limit)')
    a.add_argument('--scan', type=int, default=0, help='stop after this many papers scanned in this run (0: no limit)')
    o = a.parse_args(argv)
    lo, hi = map(int, o.ids.split('-')); out = os.path.abspath(o.out)
    for d in ('tiers', 'cards', 'work', 'data'): os.makedirs(f'{out}/{d}', exist_ok=True)
    if o.seed is None: o.seed = time.time_ns() % 10**9
    print('seed', o.seed, flush=True)
    rng = random.Random(o.seed); seen = {r['id'] for r in rows(out)}; new = 0; t0 = time.time(); misses = 0; did = [0]
    more = lambda: (time.time() - t0 < o.minutes * 60 and not (o.max_papers and new >= o.max_papers)
                    and not (o.scan and did[0] >= o.scan) and misses < 20)
    with cf.ThreadPoolExecutor(o.jobs) as ex:
        running = set()
        while more() or running:
            while len(running) < o.jobs and more():
                try:
                    x = get(f'{BUCKET}/?list-type=2&prefix=PMC{rng.randrange(lo, hi)}&max-keys=1000').decode('utf-8', 'replace')
                except Exception as e:
                    misses += 1; print('could not list the bucket:', repr(e)[:120], flush=True); time.sleep(PAUSE * 5); continue
                time.sleep(PAUSE)
                cs = [c for c in candidates(x) if c[0] not in seen]
                room = o.max_papers - new if o.max_papers else PER_DRAW
                for c in rng.sample(cs, min(PER_DRAW, room, len(cs))):
                    seen.add(c[0]); new += 1; running.add(ex.submit(one, *c, out, o.top))
            done, running = cf.wait(running, timeout=30, return_when=cf.FIRST_COMPLETED)
            for f in done:
                r = f.result(); did[0] += 'tier1' in r
                with open(out + '/papers.jsonl', 'a') as log: log.write(json.dumps(r) + '\n')
                print(r['id'], r.get('skip') or r.get('error') or f"scanned, {r['tier1']} tier-1 pairs", flush=True)
    s = summary(out, dict(seed=o.seed, ids=o.ids, minutes=o.minutes, top=o.top))
    json.dump(s, open(out + '/summary.json', 'w'), indent=1)
    c = s['counts']
    print(f"\nIn {out}: {c['seen']} papers drawn, {c['scanned']} scanned, {c['with_tier1_pair']} with a tier-1 pair, {c['cards']} cards.")
    print(f"Read {out}/summary.json. Each card is a lead, not a finding: read the labels next (skills/read-labels.md).")
    if misses >= 20: print('Stopped early: the bucket could not be listed 20 times.'); return 1
    return 0

if __name__ == '__main__': sys.exit(main())
