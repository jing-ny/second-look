"""Checks for the public site in site/. No network, no real papers.
1. Nothing loads from another server: every picture, font, stylesheet and script a page uses is a file in site/ that exists.
2. The scripts send nothing and store nothing, and none comes from a file.
3. Each font the stylesheet names is there, with its licence text.
4. The pages link to each other, start with a link that skips to the content, and close their tags in order.
5. The example is real: scanning site/img/example-figure.jpg again gives one pair, panels B and F, and the numbers the pages
   quote are the ones in site/img/example.json, which site/make_figures.py wrote from that scan. The lines of the report
   that the home page shows are in the example report word for word.
6. Every number on testing.html is in docs/STATUS.md, docs/LESSONS.md or docs/METHOD.md. When one of those changes,
   this fails until the page says the same.
run: python tests/test_site.py"""
import json, os, re, subprocess, sys, tempfile
from html.parser import HTMLParser
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); SITE = os.path.join(ROOT, 'site')
PAGES = ('index.html', 'authors.html', 'readers.html', 'found.html', 'testing.html', 'roadmap.html')
# what testing.html says, and the words of the note it comes from (compared with runs of blanks made one)
MEASURED = (
    ('20<small>of 20</small>', 'METHOD.md', '20 planted copies rotated, rescaled, mirrored or partly overlapping): all 20 kept'),
    ('a made-up set of 1,000 panels', 'METHOD.md', '1,000 panels'),
    ('two lost nothing and three lost 2, 3 and 68 matches, one of which', 'METHOD.md', 'Two papers lost no hits; with the gap rule the other three lost 2, 3 and 68. Of those, one was tier 1'),
    ('Of 1,315 papers drawn at random, 328', 'LESSONS.md', '1,315 papers drawn, 328 scanned'),
    ('13 pairs in 10 papers', 'LESSONS.md', '13 pairs in 10 papers were left for a person'),
    ('10<small>of 328</small>', 'LESSONS.md', '13 pairs in 10 papers were left for a person'),
    ('A sample of 60 papers is drawn', 'STATUS.md', '60 random open-access papers picked'),
    ('is not written up', 'STATUS.md', 'pairs per paper is not written yet'),
    ('21<small>of 35</small>', 'STATUS.md', 'Of the 35, the named pair was on the list for a person in 21'),
    ('21 of 35 named pairs came up', 'STATUS.md', 'Of the 35, the named pair was on the list for a person in 21'),
    ('79 papers were scanned whose notice names two panels', 'STATUS.md', 'Of 86 such papers, 79 were scanned'),
    ('In 24 the collection already held the corrected figure, in 3 it held the original', 'STATUS.md', 'in 24 the bucket already held the corrected figure; in 3 it still held the original'),
    ('it would be 21 of 38, or 55%', 'STATUS.md', 'would be 21 of 38 (55%, 95% interval 40% to 70%)'),
    ('counted strictly by the first, it would be 20 of 35', 'STATUS.md', 'counted strictly by the first, it would be 20 of 35'),
    ('Fourteen pairs. Seven were never compared', 'STATUS.md', 'Seven were never compared, because a named panel was not cut out as a panel of'),
    ('anywhere from 44% to 74%', 'STATUS.md', '60% (95% interval 44% to'),
    ('On 5 pairs with a published answer', 'LESSONS.md', 'On 5 pairs with a published answer, the scan plus label reading dismissed none'),
    ('<p class="num">23</p>', 'STATUS.md', '23 cards scored'),
    ('on 12 of 23 cards', 'LESSONS.md', 'for 12 of 23 cards'),
    ('on 2 of 23', 'LESSONS.md', 'it was 2 of 23'),
    ('<p class="num">2</p>', 'OUTCOMES.md', '| The authors replied that a picture had been placed by mistake | 2 |'),
    ('<p class="num">2</p>', 'LESSONS.md', 'Two groups of authors, each asked about a pair that these scripts listed, replied'),
)
BAD = ('fetch(', 'XMLHttpRequest', 'localStorage', 'sessionStorage', 'indexedDB', 'document.cookie', 'sendBeacon', 'WebSocket',
       'EventSource', 'import(', 'new Image', '.src = "http', ".src = 'http")
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr'}
read = lambda *p: open(os.path.join(SITE, *p), encoding='utf-8').read()


class Page(HTMLParser):
    """Collects what a page loads, and checks that tags close in the order they opened."""
    def __init__(self):
        super().__init__(); self.loads, self.links, self.open, self.errors = [], [], [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ('img', 'script', 'source', 'video', 'audio', 'iframe', 'embed') and a.get('src'): self.loads.append(a['src'])
        if tag == 'link' and a.get('href'): self.loads.append(a['href'])
        if tag == 'a' and a.get('href'): self.links.append(a['href'])
        if a.get('srcset'): self.loads += [s.split()[0] for s in a['srcset'].split(',')]
        if tag in ('iframe', 'object', 'embed', 'form'): self.errors.append(f'<{tag}> is not used on this site')
        if tag not in VOID: self.open.append(tag)

    def handle_startendtag(self, tag, attrs):            # <use .../> and the like
        self.handle_starttag(tag, attrs)
        if tag not in VOID: self.open.pop()

    def handle_endtag(self, tag):
        if tag in VOID: return
        if not self.open or self.open[-1] != tag: self.errors.append(f'</{tag}> closes <{self.open[-1] if self.open else "nothing"}>')
        else: self.open.pop()


def local(url, page):
    assert not re.match(r'[a-z][a-z0-9+.-]*:|//', url, re.I), f'{page} loads {url} from elsewhere'
    assert os.path.exists(os.path.join(SITE, url.split('#')[0].split('?')[0])), f'{page} names {url}, which is not in site/'


def main():
    css = read('style.css')
    for u in re.findall(r'url\(\s*["\']?([^"\')]+)', css): local(u, 'style.css')
    assert '@import' not in css
    bare = re.sub(r'/\*.*?\*/', '', css, flags=re.S); assert bare.count('{') == bare.count('}'), 'style.css: braces do not match'
    fonts = set(re.findall(r'url\(fonts/([A-Za-z0-9]+?)(?:-\d+)?\.woff2\)', css))
    assert fonts, 'style.css names no font file'
    for f in fonts: assert os.path.exists(os.path.join(SITE, 'fonts', f'OFL-{f}.txt')), f'no licence text for {f}'

    for name in PAGES:
        html = read(name); p = Page(); p.feed(html)
        assert not p.errors and not p.open, f'{name}: {p.errors or p.open}'
        for u in p.loads: local(u, name)
        for u in re.findall(r'url\(\s*["\']?([^"\')]+)', html):
            if not u.startswith('#'): local(u, name)
        assert not re.search(r'<script[^>]+src=', html), f'{name}: scripts are written in the page, not loaded'
        code = ''.join(re.findall(r'<script>(.*?)</script>', html, re.S))
        for bad in BAD: assert bad not in code, f'{name}: {bad}'
        assert not re.search(r'\son[a-z]+\s*=', re.sub(r'<script.*?</script>', '', html, flags=re.S)), f'{name}: inline event handler'
        for other in PAGES: assert other in p.links, f'{name} does not link {other}'
        assert p.links[0] == '#main' and '<main id="main"' in html, f'{name}: the first link does not skip to the content'
        assert '<meta name="viewport"' in html and '<title>SecondLook' in html and 'lang="en"' in html, name

    n = json.loads(read('img', 'example.json')); index = read('index.html'); report = read('example-report.html')
    quoted = (f"{n['matched_points']} matched points", f"about {n['matched_area_percent']}% of the smaller panel",
              f"correlation there {n['correlation']:.2f}", '<b>First panel (red box):</b> example-figure.jpg',
              '<b>Second panel (blue box):</b> example-figure.jpg',
              'To lay the first onto the second it is only shifted, not turned, mirrored or resized.')
    for s in quoted: assert s in index and s in report, f'pages and example-report.html disagree on: {s}'
    for back in ('index.html', 'authors.html', 'readers.html'):
        assert f'href="{back}"' in report, f'example-report.html has no link to {back}'
    assert index.count(f"{n['matched_points']} matched points") == 2, 'the figure at the top and the report preview quote the same count'
    assert n['shared_percent'] == 45 and n['shift_percent'] == 55 and 'width: 45%' in css and 'translateX(22.5%)' in css, \
        'style.css lays B onto F for panels that share 45%: change both together'
    assert '<script' not in report and '://' not in re.sub(r'data:[^"]+', '', report), 'the example report loads nothing'

    testing = read('testing.html'); notes = {}
    for said, name, source in MEASURED:
        if name not in notes: notes[name] = ' '.join(open(os.path.join(ROOT, 'docs', name), encoding='utf-8').read().split())
        assert said in testing, f'testing.html no longer says: {said}'
        assert source in notes[name], f'docs/{name} no longer says "{source}": bring testing.html ("{said}") in step, then this list'

    home, outcomes = read('index.html'), open(os.path.join(ROOT, 'docs', 'OUTCOMES.md'), encoding='utf-8').read()
    for count, row in ((432, 'Papers scanned, in the runs that kept count'), (17, 'Papers raised with the authors or in public (one comment each; a few cover more than one pair)'),
                   (2, 'The authors replied that a picture had been placed by mistake'), (13, 'No reply from the authors or the journal yet')):   # testing.html says the same in words, checked below
        assert f'<p class="num">{count}</p>' in home and f'| {row} | {count} |' in outcomes, f'{row}: the home page and docs/OUTCOMES.md no longer give the same count'
    words = 'two were confirmed, for one the journal has opened a case, thirteen have no reply yet and one comment was refused'
    assert words in testing and '| No reply from the authors or the journal yet | 13 |' in outcomes and '| The journal replied that it has opened a case; no reply from the authors yet | 1 |' in outcomes and 'ten of those eleven have not replied' in testing, \
        'site/testing.html ("What it does not show") and docs/OUTCOMES.md no longer give the same counts: change both, then this line'
    found, nxt = read('found.html'), open(os.path.join(ROOT, 'docs', 'NEXT.md'), encoding='utf-8').read()
    said = 'Of 17 questions we raised, the authors confirmed a mistake in 2, a journal opened a case for 1, a moderator refused 1, and 13 are still without a reply.'
    rows = ('| Papers raised with the authors or in public (one comment each; a few cover more than one pair) | 17 |', '| The authors replied that a picture had been placed by mistake | 2 |',
            '| The journal replied that it has opened a case; no reply from the authors yet | 1 |', '| A public comment was refused by the site\'s moderator, so the question was never shown | 1 |',
            '| No reply from the authors or the journal yet | 13 |')
    assert said in found and all(r in outcomes for r in rows), 'found.html (step 6) and docs/OUTCOMES.md no longer give the same counts: change both, then this line'
    for s in ('Describe, do not accuse', 'Stopping is a fair choice', 'Same label, same picture is not enough', 'Do not start with social media, the authors\' employer or their funders', 'A thank-you in public costs a moderator\'s time'):
        assert s in found and s in nxt, f'found.html and docs/NEXT.md no longer both say: {s}'
    assert "$('f-gate').checked = false" in found and "if (!$('f-leg').checked) return [false" in found and found.count('spellcheck="false"') == found.count('type="text"'), \
        'found.html: another panel clears the tick, no message before the legends are read, and no text box is spell-checked'
    assert 'id="f-gate"' in found and "if (!$('f-gate').checked) return [false" in found and '<noscript' not in found and 'id="sample"' in found, \
        'found.html: no message without the tick that the journal\'s figure was compared; the sample message stays for readers without scripts'
    names = [r.split('|')[1].strip() for r in outcomes.split('## Contributors')[1].split('## Add yours')[0].splitlines() if r.startswith('| ') and '---' not in r][1:]
    shown = home.split('<p class="by">')[1].split('</p>')[0]
    assert names and all(f'<span>{x}</span>' in shown for x in names) and shown.count('<span>') == len(names), \
        'the contributors on the home page are not those in docs/OUTCOMES.md'
    assert 'So far: 17 papers raised, 2 confirmed as a mix-up by the authors' in home, \
        'the home page and docs/OUTCOMES.md no longer give the same count: change both'

    try: import cv2  # noqa: F401
    except ImportError: print('skipped the rescan: OpenCV is not installed'); return
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, 'out')
        r = subprocess.run(['sh', os.path.join(ROOT, 'scripts', 'run_local.sh'), os.path.join(SITE, 'img', 'example-figure.jpg'), out],
                           capture_output=True, text=True, env={**os.environ, 'PYTHON': sys.executable})
        assert r.returncode == 0 and '1 pair to look at' in r.stdout, r.stdout + r.stderr
        j = json.load(open(os.path.join(out, 'report.json'))); q = j['pairs'][0]
    assert j['pairs_total'] == 1 and abs(q['scale'] - 1) < .02 and abs(q['angle']) < 1 and not q['flip'], q
    assert q['inliers'] > .5 * n['matched_points'] and q['zncc'] > .95, q            # other OpenCV builds find other points
    xs = sorted((q['box_a'][0], q['box_b'][0])); ys = sorted((q['box_a'][1], q['box_b'][1]))
    assert xs[1] - xs[0] > 300 and ys[1] - ys[0] > 300, 'the pair is not B (top row, middle) and F (bottom row, right)'
    # The message for an AI assistant names the repository and AGENTS.md; the one for a draft tells it not to open the figures.
    for name in ('authors.html', 'readers.html'):
        msg = re.search(r'id="agent".*?<span class="c">(.*?)</span>', open(os.path.join(SITE, name)).read(), re.S).group(1)
        assert 'github.com/jing-ny/second-look' in msg and 'AGENTS.md' in msg, f'{name}: the message names the repository and AGENTS.md'
        if name == 'authors.html': assert 'not published: do not open the figures' in msg, 'the draft message keeps the figures closed'
    assert os.path.exists(os.path.join(ROOT, 'AGENTS.md'))
    print(f"ok: {len(PAGES)} pages load nothing from elsewhere; scripts send and store nothing; {len(MEASURED)} numbers on testing.html match the notes; "
          f"the example figure gives 1 pair ({q['inliers']} matched points here, {n['matched_points']} quoted)")


if __name__ == '__main__': main()
