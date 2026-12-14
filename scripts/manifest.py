"""Write manifest.json for one run, so anyone can rerun it and compare.
Records: repo commit (and whether the tree had local changes), command and parameters, Python and package
versions, poppler version, source URL, UTC time, and SHA-256 of every input file.
usage: manifest.py <work dir> --inputs <dir or file> [...] [--source URL] [--params key=value ...] [--cmd "..."]"""
import sys, os, json, hashlib, platform, subprocess, datetime, argparse
HERE = os.path.dirname(os.path.abspath(__file__))

def sha256(path, buf=1 << 20):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(buf), b''): h.update(b)
    return h.hexdigest()

def files(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            for r, _, fs in os.walk(p):
                out += [os.path.join(r, f) for f in fs if not f.startswith('.')]
        elif os.path.isfile(p): out.append(p)
    return sorted(out)

def git(*a):
    try: return subprocess.run(['git', '-C', HERE, *a], capture_output=True, text=True, timeout=10).stdout.strip()
    except Exception: return ''

def versions():
    v = {'python': platform.python_version(), 'platform': platform.platform()}
    for mod, name in [('cv2', 'opencv'), ('numpy', 'numpy'), ('PIL', 'pillow')]:
        try: v[name] = __import__(mod).__version__
        except Exception: v[name] = None
    try:
        r = subprocess.run(['pdftoppm', '-v'], capture_output=True, text=True, timeout=10)
        v['poppler'] = (r.stderr or r.stdout).split('\n')[0].split()[-1]
    except Exception: v['poppler'] = None
    return v

def build(work, inputs, source=None, params=None, cmd=None):
    fs = files(inputs)
    return {
        'tool': 'second-look',
        'commit': git('rev-parse', 'HEAD') or None,
        'dirty': bool(git('status', '--porcelain', '--untracked-files=no')),
        'command': cmd or ' '.join(sys.argv),
        'params': dict(params or {}),
        'source': source,
        'utc': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'versions': versions(),
        'inputs': [{'path': os.path.relpath(f, work), 'bytes': os.path.getsize(f), 'sha256': sha256(f)} for f in fs],
    }

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('work'); ap.add_argument('--inputs', nargs='+', required=True)
    ap.add_argument('--source'); ap.add_argument('--cmd'); ap.add_argument('--params', nargs='*', default=[])
    a = ap.parse_args()
    params = dict(p.split('=', 1) for p in a.params)
    os.makedirs(a.work, exist_ok=True)
    m = build(a.work, a.inputs, a.source, params, a.cmd)
    json.dump(m, open(os.path.join(a.work, 'manifest.json'), 'w'), indent=1)
    print(f"manifest: {len(m['inputs'])} inputs, commit {(m['commit'] or 'unknown')[:10]}{' (local changes)' if m['dirty'] else ''}")
