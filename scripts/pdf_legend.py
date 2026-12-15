"""Figure legend for one PDF page, typed out for a context card. Returns (heading, text).
Two routes to the page text:
  1. pdftotext -bbox-layout: text blocks with positions, so the caption nearest the panel can be picked;
  2. plain pdftotext -layout, used when route 1 fails or prints nothing (with poppler 26.04 it aborts on some
     PDFs with std::out_of_range and empty output). It takes the first caption on the page.
The heading says which route was used. "no text layer" is reported only when the plain call is empty too."""
import re, html, subprocess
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

def legend(pdf, pg, y_frac=None):
    """y_frac: the panel's bottom edge as a share of the page height, when the panel's place on the page is known."""
    flows, ph = bbox_flows(pdf, pg)
    if flows:
        caps = [(y, ' '.join(t for _, t in fl[j:])) for fl in flows for j, (y, t) in enumerate(fl) if CAP.match(t)]
        if not caps: return f'page {pg} text (PDF text layer; no caption found)', ' '.join(t for fl in flows for _, t in fl)
        if y_frac is not None:
            y1 = y_frac * ph; caps.sort(key=lambda c: abs(c[0] - y1) + (0 if c[0] >= y1 else 1000))
        return f'legend, page {pg} (PDF text layer)', caps[0][1]
    code, x, _ = run(['pdftotext', '-layout', '-f', str(pg), '-l', str(pg), pdf, '-'])
    lines = [re.sub(r'\s+', ' ', l).strip() for l in (x or '').splitlines()] if code == 0 else []
    if not any(lines): return f'legend: page {pg} has no text layer', ''
    for i, l in enumerate(lines):
        if CAP.match(l):
            j = i
            while j < len(lines) and lines[j]: j += 1
            return f'legend, page {pg} (PDF text layer, plain route: first caption on the page)', ' '.join(lines[i:j])
    return f'page {pg} text (PDF text layer, plain route; no caption found)', ' '.join(l for l in lines if l)
