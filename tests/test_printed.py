"""Printed words are not left for a person (issue #76). Made-up pictures, no network, no real papers.
Two "papers" hold a drawing each, scanned together with scan_together.py. The two drawings share one printed word in a shaded box:
matched, sorted "print", not listed. Then the same with a photograph of the same size in place of the box: still listed.
Beside that, printed() itself on words, and on things that are not words: textures, blot bands, bright spots on black.
run: python tests/test_printed.py"""
import os, sys, json, subprocess, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); S = os.path.join(HERE, '..', 'scripts'); sys.path.insert(0, HERE); sys.path.insert(0, S)
from test_triage import texture, jpeg
from printed import printed
from tiers import tier

def word(text, size=(92, 50), ground=(235, 205, 150), ink=(20, 20, 20), scale=0.6, quality=80):
    """A word in a box with a light-to-dark ground, as drawing programs shade them, drawn large, made small and saved as JPEG."""
    k = 4; w, h = size; im = np.full((h * k, w * k, 3), ground, np.float32) + np.linspace(14, -14, h * k)[:, None, None]
    im = im.clip(0, 255).astype(np.uint8); f = cv2.FONT_HERSHEY_DUPLEX; (tw, th), _ = cv2.getTextSize(text, f, scale * k, k)
    cv2.putText(im, text, ((w * k - tw) // 2, (h * k + th) // 2), f, scale * k, ink, k, cv2.LINE_AA)
    return jpeg(cv2.resize(im, size, interpolation=cv2.INTER_AREA), quality)

def bands(seed, n=5, size=(230, 60)):
    """A blot strip: soft dark bands of unequal strength in a row, on a light ground with grain."""
    r = np.random.default_rng(seed); w, h = size; im = np.full((h, w), 200, np.float32) + np.linspace(-25, 25, w)[None, :]
    for i in range(n):
        x, y = int(w * (i + 0.5) / n + r.integers(-3, 4)), int(h / 2 + r.integers(-3, 4)); m = np.zeros((h, w), np.float32)
        cv2.ellipse(m, (x, y), (int(w / n * 0.36), int(r.integers(5, 9))), 0, 0, 360, 1, -1); im -= cv2.GaussianBlur(m, (0, 0), 2) * float(r.uniform(90, 180))
    return cv2.cvtColor(np.clip(im + r.normal(0, 7, im.shape), 0, 255).astype(np.uint8), cv2.COLOR_GRAY2BGR)

def spots(seed, size=(160, 120)):
    """Bright round spots on black, as in fluorescence."""
    r = np.random.default_rng(seed); im = np.zeros((size[1], size[0], 3), np.uint8)
    for _ in range(14): cv2.circle(im, (int(r.integers(0, size[0])), int(r.integers(0, size[1]))), int(r.integers(4, 9)), (40, 230, 60), -1)
    return cv2.GaussianBlur(im, (0, 0), 1)

def drawing(shared, seed, at):
    """A figure with one shared piece, and beside it a picture of its own."""
    fig = np.full((330, 520, 3), 255, np.uint8); fig[60:260, 280:480] = texture(seed)[:200, :200]
    h, w = shared.shape[:2]; x, y = at; fig[y:y + h, x:x + w] = shared
    return fig

def together(a, b):
    d = tempfile.mkdtemp()
    for name, fig in (('one', a), ('two', b)):
        os.makedirs(os.path.join(d, 'papers', name)); cv2.imwrite(os.path.join(d, 'papers', name, 'fig.png'), fig)
    r = subprocess.run([sys.executable, os.path.join(S, 'scan_together.py'), os.path.join(d, 'papers'), os.path.join(d, 'out')], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-600:]
    j = json.load(open(os.path.join(d, 'out', 'across.json')))
    t = json.load(open(os.path.join(d, 'out', 'POOL', 'triage', 'triage.json'))) if j['matches_across_papers'] else []
    return j['pairs_for_a_person'], sorted((tier(x) for x in t), key=lambda k: k != 'print')

def main():
    words = ['PI3K', 'NF-kB', 'Apoptosis', 'GLY143', 'mTORC1', 'EGFR']
    for w in words: assert printed(word(w)), f'{w}: a printed word was not recognised'
    assert printed(word('mTORC1', ground=(190, 120, 40), ink=(255, 255, 255))), 'white letters on a blue box were not recognised'
    for n in range(12):
        for what, im in (('texture', texture(60 + n)), ('texture of the size of a word', texture(60 + n)[:50, :92]), ('blot strip', bands(n)),
                         ('blot strip saved as JPEG', jpeg(bands(n), 50)), ('blot strip on its side', cv2.rotate(bands(n), cv2.ROTATE_90_CLOCKWISE)), ('spots on black', spots(n))):
            assert not printed(im), f'{what} {n} was called printed'
    for w in words:
        listed, kinds = together(drawing(word(w), 71, (60, 70)), drawing(word(w), 72, (110, 150)))
        assert kinds and kinds[0] == 'print', f'{w}: the word must be matched and sorted "print", got {kinds}'
        assert listed == 0, f'{w}: a printed word was left for a person'
    for n in range(3):
        p = texture(80 + n)[60:110, 60:152]                                    # 92 x 50, as the box
        listed, kinds = together(drawing(p, 73, (60, 70)), drawing(jpeg(p, 80), 74, (110, 150)))
        assert listed == 1, f'a photograph of the size of a word must still be left for a person, got {kinds}'
    listed, kinds = together(drawing(bands(5), 75, (20, 70)), drawing(jpeg(bands(5), 80), 76, (30, 150)))
    assert listed == 1, f'a repeated blot strip must still be left for a person, got {kinds}'
    print(f'ok: {len(words)} printed words shared by two drawings are sorted "print"; 3 photographs of the same size and a blot strip are still listed; '
          f'textures, blot strips and spots on black are not called printed')

if __name__ == '__main__': main()
