"""First stage of the panel pass: propose panel pairs worth the full RANSAC fit.

One FLANN kd-tree holds every panel's RootSIFT descriptors (a random sample of `per_panel` for big panels).
Every panel queries it with all its descriptors, plain and mirrored, so mirrored copies are found too.
For each query point, other panels are ranked by their nearest point; the two nearest panels get a vote
if their distance is below `ratio` times that of the third (`crowd`) panel. Comparing with the third
panel instead of the runner-up keeps a picture that was used three times. A picture used four or more times
(the third panel as close as the first two) gets its votes from the first gap in distance instead, so repeated
pictures are not crowded out (up to about k - 1 copies in view). Pairs with at least `votes`
votes go on to the fit; everything else is skipped. Leads can be lost here, never added.

pairs(P) takes panelscan's panel list (dicts with "f" and "ff" = (points, descriptors)).
"""
import sys, os, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2

def root(d):
    """RootSIFT: Hellinger kernel on SIFT, sharper nearest neighbours for the same cost."""
    d = d.astype(np.float32); d = d / (d.sum(1, keepdims=True) + 1e-7); return np.ascontiguousarray(np.sqrt(d), np.float32)

def tally(P, k=16, ratio=0.6, crowd=3, per_panel=1000, checks=64, seed=0, threads=0, eps=0.02):
    """{(i, j): votes} over all panel pairs with at least one vote, i < j."""
    r = np.random.default_rng(seed); N = len(P); sel = []
    for p in P:  # which points go into the index: all, or a random sample of per_panel
        n = 0 if p["f"][1] is None else len(p["f"][1])
        sel.append(np.sort(r.choice(n, per_panel, replace=False)) if n > per_panel else np.arange(n))
    own = np.repeat(np.arange(N), [len(s) for s in sel])
    if len(own) < 2: return {}   # one point in all has no neighbour in another panel
    D = np.empty((len(own), 128), np.float32); kk = min(k, len(D)); at = 0
    for p, s in zip(P, sel):
        if len(s): D[at:at + len(s)] = root(p["f"][1][s]); at += len(s)
    # with no more points than `checks` the trees would visit them all anyway, and with hardly more points than kk OpenCV's
    # tree search can end with fewer than kk neighbours and stop with an error, so such a small set is searched one by one
    fl = cv2.flann_Index(D, dict(algorithm=0) if len(D) <= checks else dict(algorithm=1, trees=4))
    def ask(n):
        V = []
        for key in ("f", "ff"):
            q = P[n][key][1]
            if q is None or len(q) == 0: continue
            idx, dist = fl.knnSearch(root(q), kk, params=dict(checks=checks))
            o = own[idx]; o[o == n] = -1; rows = np.arange(len(o))[:, None]
            kq = np.where(o < 0, -1, rows * N + o).ravel(); first = np.zeros(kq.size, bool)
            first[np.unique(kq, return_index=True)[1]] = True; first &= kq >= 0; first = first.reshape(o.shape)
            rank = np.cumsum(first, 1)  # neighbours come nearest first, so this ranks other panels by distance
            dist = np.sqrt(np.maximum(dist, 0)); th = first & (rank == crowd)
            ref = np.where(th.any(1), np.where(th, dist, np.inf).min(1), dist[:, -1])
            hit = first & (rank < crowd) & (dist < ratio * ref[:, None])
            m = o[hit]
            # A picture used four or more times: the third panel is as close as the first two, so the test above
            # gives no vote. For such points, vote for every panel before the first gap in distance at or after
            # the third panel, i.e. the first rank j >= crowd with d_j + eps < ratio * (d_(j+1) + eps).
            Dr = np.full(o.shape, np.inf); Or = np.full(o.shape, -1)
            rr, cc = np.nonzero(first); Dr[rr, rank[rr, cc] - 1] = dist[rr, cc]; Or[rr, rank[rr, cc] - 1] = o[rr, cc]
            gap = np.isfinite(Dr[:, 1:]) & (Dr[:, :-1] + eps < ratio * (Dr[:, 1:] + eps))
            gap[:, :crowd - 1] = False; gap &= ~hit.any(1)[:, None]
            J = np.where(gap.any(1), gap.argmax(1) + 1, 0)
            g = Or[np.arange(Or.shape[1])[None, :] < J[:, None]]
            m = np.concatenate([m, g[g >= 0]])
            V.append(np.minimum(m, n) * N + np.maximum(m, n))  # one vote per query point and panel
        return np.concatenate(V) if V else np.zeros(0, np.int64)
    with ThreadPoolExecutor(threads or os.cpu_count()) as ex: V = list(ex.map(ask, range(N)))
    a, c = np.unique(np.concatenate(V), return_counts=True)
    return {divmod(int(x), N): int(y) for x, y in zip(a, c)}

def pairs(P, votes=3, log=sys.stdout, **kw):
    t = time.time(); T = tally(P, **kw); C = sorted(ij for ij, v in T.items() if v >= votes); N = len(P)
    print(f"first stage: {len(C)} of {N * (N - 1) // 2} pairs kept (votes >= {votes}), {time.time() - t:.1f} s", file=log, flush=True)
    return C
