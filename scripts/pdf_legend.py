"""Figure legend for one PDF page, typed out for a context card. Returns (heading, text).
Two routes to the page text:
  1. pdftotext -bbox-layout: text blocks with positions, so the caption nearest the panel can be picked;
  2. plain pdftotext -layout, used when route 1 fails or prints nothing (with poppler 26.04 it aborts on some
     PDFs with std::out_of_range and empty output). It takes the first caption on the page.
The heading says which route was used. "no text layer" is reported only when the plain call is empty too.
When neither route finds a caption on the page, the top of the next page is tried (a figure that fills its page often
has its legend there); only a caption that starts in the top NEXT_TOP share of that page is taken. The same is done when
the page's caption is only a short pointer such as "Figure 3. (See legend on next page.)": a caption from the top of the
next page replaces it, and the pointer is kept when the next page has none. A leading back-pointer such as
"(See figure on previous page.)", which some journals (BMC) print just before the legend at the top of the next page, is
dropped before a block or line is tested as a caption."""
import re, html, subprocess
NEXT_TOP = 0.4  # share of the next page, from the top, where its caption must start
STUB_MAX = 120  # a pointer caption is at most this many characters long
STUB = re.compile(r'(see|legend|caption)\b.{0,40}\b(next|following|facing|overleaf)\b|\boverleaf\b', re.I)
BACK = re.compile(r'^\(?\s*(see\s+)?(the\s+)?fig(ure)?\.?\s+(on\s+)?(the\s+)?previous\s+page\.?\s*\)?\s*', re.I)
CAP = re.compile(r'^(supplementary |suppl\.? |extended data |appendix )?(fig(ure)?\.?|fig)\s*s?\d+|^s\d+ fig', re.I)

def run(cmd):
    """(exit code, stdout, stderr); a missing program counts as a failed call. Tests replace this."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout, r.stderr
    except (OSError, subprocess.TimeoutExpired) as e:
        return 127, '', str(e)

def bbox_flows(pdf, pg):
    """Route 1: ([flow: [(block yMin, block text)]], page height), or (None, None) when the call failed or gave no words."""
    code, x, _ = run(['pdftotext', '-bbox-layout', '-f', str(pg), '-l', str(pg), pdf, '-'])
    ph = re.search(r'<page width="[\d.]+" height="([\d.]+)"', x or '')
    if code != 0 or not ph: return None, None
    flows = []
    for fl in re.findall(r'<flow>(.*?)</flow>', x, re.S):
        bl = [(float(m.group(1)), ' '.join(html.unescape(w) for w in re.findall(r'<word[^>]*>(.*?)</word>', m.group(2))))
              for m in re.finditer(r'<block xMin="[\d.]+" yMin="([\d.]+)"[^>]*>(.*?)</block>', fl, re.S)]
        flows.append([b for b in bl if b[1]])
    return (flows, float(ph.group(1))) if any(flows) else (None, None)

def unback(t):
    """Text without a leading "(See figure on previous page.)"; unchanged when there is none."""
    return BACK.sub('', t, count=1)

def caption(pdf, pg, y_frac=None, top=None):
    """(heading, text, found) for one page. top: only a caption starting in the top share of the page counts."""
    flows, ph = bbox_flows(pdf, pg)
    if flows:
        caps = [(y, ' '.join([unback(t)] + [u for _, u in fl[j + 1:]])) for fl in flows for j, (y, t) in enumerate(fl)
                if CAP.match(unback(t))]
        if top is not None: caps = sorted(c for c in caps if c[0] < top * ph)
        if not caps: return f'page {pg} text (PDF text layer; no caption found)', ' '.join(t for fl in flows for _, t in fl), False
        if y_frac is not None and top is None:
            y1 = y_frac * ph; caps.sort(key=lambda c: abs(c[0] - y1) + (0 if c[0] >= y1 else 1000))
        return f'legend, page {pg} (PDF text layer)', caps[0][1], True
    code, x, _ = run(['pdftotext', '-layout', '-f', str(pg), '-l', str(pg), pdf, '-'])
    lines = [re.sub(r'\s+', ' ', l).strip() for l in (x or '').splitlines()] if code == 0 else []
    if not any(lines): return f'legend: page {pg} has no text layer', '', False
    for i, l in enumerate(lines):
        if top is not None and i >= top * len(lines): break
        if CAP.match(unback(l)):
            j = i
            while j < len(lines) and lines[j]: j += 1
            return (f'legend, page {pg} (PDF text layer, plain route: first caption on the page)',
                    ' '.join([unback(l)] + lines[i + 1:j]), True)
    return f'page {pg} text (PDF text layer, plain route; no caption found)', ' '.join(l for l in lines if l), False

def legend(pdf, pg, y_frac=None):
    """y_frac: the panel's bottom edge as a share of the page height, when the panel's place on the page is known."""
    h, t, found = caption(pdf, pg, y_frac)
    stub = found and len(t) <= STUB_MAX and bool(STUB.search(t))  # "Figure 3. (See legend on next page.)"
    if (found and not stub) or not t: return h, t        # full caption found, or no text layer: next page not read
    nh, nt, nfound = caption(pdf, pg + 1, top=NEXT_TOP)
    if not nfound: return h, t
    why = 'page {} points there'.format(pg) if stub else 'none on page {}'.format(pg)
    return nh.replace(f'legend, page {pg + 1}', f'legend, top of next page {pg + 1} ({why})', 1), nt
