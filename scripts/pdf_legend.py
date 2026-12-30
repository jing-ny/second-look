"""Figure legend for one PDF page, typed out for a context card. Returns (heading, text).
Two routes to the page text:
  1. pdftotext -bbox-layout: text blocks with positions, so the caption nearest the panel can be picked;
  2. plain pdftotext -layout, used when route 1 fails or prints nothing (with poppler 26.04 it aborts on some
     PDFs with std::out_of_range and empty output). It takes the first caption on the page. When the page has captions of
     more than one figure and the panel's place is known, it reads the page again in two parts, cut at the panel's bottom
     edge, and takes the first caption below the edge, else the last one above it (the same choice as route 1).
The heading says which route was used. "no text layer" is reported only when the plain call is empty too.
When neither route finds a caption on the page, the top of the next page is tried (a figure that fills its page often
has its legend there); only a caption that starts in the top NEXT_TOP share of that page is taken. The same is done when
the page's caption is only a short pointer such as "Figure 3. (See legend on next page.)": a caption from the top of the
next page replaces it, and the pointer is kept when the next page has none. A leading back-pointer such as
"(See figure on previous page.)", which some journals (BMC) print just before the legend at the top of the next page, is
dropped before a block or line is tested as a caption.
A pointer is replaced only by a caption of the same figure: the figure's identity (main, supplementary, extended data or
appendix, its number and any panel letter) is read from both, and the next page must hold exactly one caption with that
identity in its top share. Its text stops where a caption of another figure starts. With no match, more than one, or a
pointer whose figure number cannot be read, the pointer is kept: a short pointer misleads less than another figure's
legend."""
import re, html, subprocess
NEXT_TOP = 0.4  # share of the next page, from the top, where its caption must start
STUB_MAX = 120  # a pointer caption is at most this many characters long
STUB = re.compile(r'(see|legend|caption)\b.{0,40}\b(next|following|facing|overleaf)\b|\boverleaf\b', re.I)
BACK = re.compile(r'^\(?\s*(see\s+)?(the\s+)?fig(ure)?\.?\s+(on\s+)?(the\s+)?previous\s+page\.?\s*\)?\s*', re.I)
CAP = re.compile(r'^(supplementary |suppl\.? |extended data |appendix )?(fig(ure)?\.?|fig)\s*s?\d+|^s\d+ fig', re.I)
FIG_ID = re.compile(r'^(?:(supplementary|suppl\.?|extended data|appendix)\s+)?fig(?:ure)?\.?\s*(s)?\s*(\d+)([a-z](?![a-z]))?'
                    r'|^s(\d+)([a-z](?![a-z]))?\s+fig', re.I)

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

def figure_id(t):
    """(namespace, number, panel letter) of the caption that starts t, or None. Figure 4 and Fig. 4 are ("main", 4, "");
    Fig. S4, S4 Fig and Suppl. Fig. 4 are ("supplementary", 4, ""); Extended Data Fig. 4 is ("extended data", 4, "")."""
    m = FIG_ID.match(unback(t).strip())
    if not m: return None
    if m.group(5): return ('supplementary', int(m.group(5)), (m.group(6) or '').lower())
    pre = (m.group(1) or '').lower().rstrip('.')
    ns = 'supplementary' if pre in ('supplementary', 'suppl') or m.group(2) else (pre or 'main')
    return (ns, int(m.group(3)), (m.group(4) or '').lower())

def same_figure(texts, target):
    """Index of the one text that starts a caption of the target figure, or None when there is none or more than one."""
    hits = [k for k, t in enumerate(texts) if CAP.match(unback(t)) and figure_id(t) == target]
    return hits[0] if len(hits) == 1 else None

def until_other(texts, target):
    """texts from the first up to (not including) the next one that starts a caption of another figure. A line that
    names a panel of the same figure ("Fig. 4B shows ...") does not end it."""
    out = [unback(texts[0])]
    for t in texts[1:]:
        if CAP.match(unback(t)) and (figure_id(t) or ())[:2] != target[:2]: break
        out.append(t)
    return out

def page_height(pdf, pg):
    """Height of the page in points as pdftoppm draws it (media box, after rotation), or None."""
    code, x, _ = run(['pdfinfo', '-box', '-f', str(pg), '-l', str(pg), pdf])
    m = re.search(r'^Page\s+\d+\s+MediaBox:\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)', x or '', re.M)
    if code != 0 or not m: return None
    x0, y0, x1, y1 = map(float, m.groups()); r = re.search(r'^Page\s+\d+\s+rot:\s+(\d+)', x, re.M)
    return (abs(x1 - x0) if r and int(r.group(1)) % 180 else abs(y1 - y0)) or None

def paragraph(lines, i):
    """The caption that starts on line i, up to the next empty line."""
    j = i
    while j < len(lines) and lines[j]: j += 1
    return ' '.join([unback(lines[i])] + lines[i + 1:j])

def nearest_plain(pdf, pg, y_frac):
    """Plain route, several figures on the page: the first caption below the panel's bottom edge, else the last one above
    it. Line numbers say little about height (a picture may leave no lines), so pdftotext cuts the page. None: not known."""
    ph = page_height(pdf, pg)
    if not ph: return None
    cut = min(max(round(y_frac * ph), 1), int(ph) - 1)
    for y, h, pick in ((cut, int(ph) - cut + 1, 0), (0, cut, -1)):
        code, x, _ = run(['pdftotext', '-layout', '-f', str(pg), '-l', str(pg), '-x', '0', '-y', str(y), '-W', '20000', '-H', str(h), pdf, '-'])
        if code != 0: return None
        lines = [re.sub(r'\s+', ' ', l).strip() for l in (x or '').splitlines()]
        at = [i for i, l in enumerate(lines) if CAP.match(unback(l))]
        if at: return paragraph(lines, at[pick])
    return None

def caption(pdf, pg, y_frac=None, top=None, target=None):
    """(heading, text, found) for one page. top: only a caption starting in the top share of the page counts.
    target: a figure identity; then only a caption of that figure counts, it must be the only one, and its text stops
    where a caption of another figure starts."""
    flows, ph = bbox_flows(pdf, pg)
    if flows and target is not None:
        cands = [(fl, j) for fl in flows for j, (y, t) in enumerate(fl) if (top is None or y < top * ph)
                 and CAP.match(unback(t)) and figure_id(t) == target]
        if len(cands) != 1: return f'page {pg} text (PDF text layer; no single caption of that figure)', '', False
        fl, j = cands[0]
        return f'legend, page {pg} (PDF text layer)', ' '.join(until_other([t for _, t in fl[j:]], target)), True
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
    if target is not None:
        n = len(lines) if top is None else int(-(-top * len(lines) // 1))
        k = same_figure(lines[:n], target)
        if k is None: return f'page {pg} text (PDF text layer, plain route; no single caption of that figure)', '', False
        j = k
        while j < len(lines) and lines[j]: j += 1
        return (f'legend, page {pg} (PDF text layer, plain route: caption of the same figure)',
                ' '.join(until_other(lines[k:j], target)), True)
    figures = {(figure_id(l) or ())[:2] for l in lines if CAP.match(unback(l))}
    if y_frac is not None and top is None and len(figures) > 1:
        t = nearest_plain(pdf, pg, y_frac)
        if t: return f'legend, page {pg} (PDF text layer, plain route: caption nearest the panel)', t, True
    for i, l in enumerate(lines):
        if top is not None and i >= top * len(lines): break
        if CAP.match(unback(l)):
            return f'legend, page {pg} (PDF text layer, plain route: first caption on the page)', paragraph(lines, i), True
    return f'page {pg} text (PDF text layer, plain route; no caption found)', ' '.join(l for l in lines if l), False

def legend(pdf, pg, y_frac=None):
    """y_frac: the panel's bottom edge as a share of the page height, when the panel's place on the page is known."""
    h, t, found = caption(pdf, pg, y_frac)
    stub = found and len(t) <= STUB_MAX and bool(STUB.search(t))  # "Figure 3. (See legend on next page.)"
    if (found and not stub) or not t: return h, t        # full caption found, or no text layer: next page not read
    target = figure_id(t) if stub else None
    if stub and target is None: return h, t             # a pointer whose figure cannot be read: keep it
    nh, nt, nfound = caption(pdf, pg + 1, top=NEXT_TOP, target=target)
    if not nfound or (stub and len(nt) <= STUB_MAX and STUB.search(nt)): return h, t
    why = 'page {} points there'.format(pg) if stub else 'none on page {}'.format(pg)
    return nh.replace(f'legend, page {pg + 1}', f'legend, top of next page {pg + 1} ({why})', 1), nt
