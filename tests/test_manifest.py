"""The run manifest records the fields METHOD.md asks for, and its hashes match the inputs. No network.
run: python tests/test_manifest.py"""
import os, sys, json, hashlib, subprocess, tempfile
S = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts')

def main():
    d = tempfile.mkdtemp(); src = os.path.join(d, 'oa'); os.makedirs(os.path.join(src, 'sub'))
    blobs = {'a.pdf': b'%PDF-1.4 fake', 'sub/b.png': bytes(range(256)) * 10}
    for k, v in blobs.items(): open(os.path.join(src, k), 'wb').write(v)
    open(os.path.join(src, '.hidden'), 'w').write('x')
    w = os.path.join(d, 'work')
    subprocess.run([sys.executable, os.path.join(S, 'manifest.py'), w, '--inputs', src, '--source', 'https://example.org/x',
                    '--params', 'min_points=10', 'hp_min=0.90', '--cmd', 'run_paper.sh X'], check=True, capture_output=True, text=True)
    m = json.load(open(os.path.join(w, 'manifest.json')))
    for k in ('tool', 'commit', 'dirty', 'command', 'params', 'source', 'utc', 'versions', 'inputs'): assert k in m, f'missing {k}'
    assert m['params'] == {'min_points': '10', 'hp_min': '0.90'}, m['params']
    assert m['source'] == 'https://example.org/x' and m['command'] == 'run_paper.sh X'
    assert m['versions']['python'] and 'opencv' in m['versions'] and 'numpy' in m['versions']
    got = {os.path.basename(i['path']): i['sha256'] for i in m['inputs']}
    want = {os.path.basename(k): hashlib.sha256(v).hexdigest() for k, v in blobs.items()}
    assert got == want, (got, want)
    assert m['utc'].endswith('Z') and len(m['utc']) == 20
    print('ok: manifest has', len(m['inputs']), 'inputs with matching hashes, commit', (m['commit'] or 'unknown')[:10])

if __name__ == '__main__': main()
