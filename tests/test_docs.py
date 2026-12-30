"""Checks on the repository's text before anyone reads it. No network.
1. Every relative link in the Markdown files, issue templates and the public page points to a file that exists.
2. No paper is named by PMCID or DOI except the few allowed below, each with its reason. CONTRIBUTING.md: "No names of
   papers, authors or labs unless a correction or retraction notice is public." A new name needs a line here, in review.
run: python tests/test_docs.py"""
import os, re, subprocess, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')

ALLOWED = {
    'PMC0000000': 'placeholder in the quick start',
    'PMC0000001': 'placeholder in a test',
    'PMC3853142': 'docs/DEMO.md: paper whose correction notice is public (E9)',
    '10.1186/1476-4598-12-123': 'docs/DEMO.md: that paper',
    'PMC12908383': 'docs/DEMO.md: the correction notice itself',
    '10.1186/s12943-026-02595-9': 'docs/DEMO.md: the correction notice itself',
    '10.1128/mBio.00809-16': 'docs/WHY.md: Bik et al. 2016, the cited prevalence study',
}
IDS = re.compile(r'PMC\d{5,}|\b10\.\d{4,9}/[^\s)\]"\'<>`,;]+')
TEXT = ('.md', '.yml', '.yaml', '.html', '.py', '.sh', '.json', '.txt', '.css', '')


def tracked():
    out = subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True, text=True).stdout.split('\n')
    return [f for f in out if f and os.path.splitext(f)[1] in TEXT and os.path.isfile(os.path.join(ROOT, f))]


def main():
    files = tracked()
    if not files:
        print('skipped: not a git checkout'); return
    broken = []
    for f in files:
        if not f.endswith(('.md', '.html')) and not f.startswith('.github/ISSUE_TEMPLATE'): continue
        text = open(os.path.join(ROOT, f), encoding='utf-8').read()
        for m in re.finditer(r'\]\(([^)\s]+)\)|href="([^"]+)"', text):
            u = m.group(1) or m.group(2)
            if u.startswith(('http:', 'https:', 'mailto:', '#')): continue
            target = os.path.normpath(os.path.join(ROOT, os.path.dirname(f), u.split('#')[0]))
            if not os.path.exists(target): broken.append(f'{f}: {u}')
    assert not broken, 'broken relative links:\n' + '\n'.join(broken)

    named = {}
    for f in files:
        if f == 'tests/test_docs.py': continue
        for m in IDS.finditer(open(os.path.join(ROOT, f), encoding='utf-8', errors='replace').read()):
            named.setdefault(m.group().rstrip('.'), set()).add(f)
    extra = {k: sorted(v) for k, v in named.items() if k not in ALLOWED}
    assert not extra, 'paper identifiers not on the allowed list (see the docstring):\n' + '\n'.join(f'{k}: {v}' for k, v in extra.items())
    print(f'ok: relative links resolve in {len(files)} tracked text files; {len(named)} paper identifiers, all allowed')


if __name__ == '__main__': main()
