import numpy as np, json, sys, os, time
from pathlib import Path

scene = Path(sys.argv[1]).resolve()
cand_mode, weight_mode, pool_mode = "all", "geo", "all"
out_path = sys.argv[5]
os.chdir(scene)
spec = json.load(open("geo.json"))
N = spec["n"]
dim = 6 * (N - 10)
old = list(map(tuple, spec["old"]))
native = {(i, j) for i, j in old if i > j}
edges = list(map(tuple, spec["edges"]))
q = dict(zip(edges, spec["quality"]))
allcands = sorted(set(edges) - native)
pool_all = sorted(map(tuple, spec["pool"]))
outside = set(map(tuple, spec["outside"]))
held = set(sorted(native - set(pool_all))[::10])
pairs = [u for e in edges for u in (e, e[::-1])]
J0 = np.load("jac.npy", mmap_mode="r")
valid0 = np.load("valid.npy")
W0 = np.ones((*valid0.shape, 2), np.float32)
W0 *= valid0[..., None]

cand_mode = sys.argv[2]
cands = list(map(tuple, json.load(open(cand_mode + ".candidates"))))
assert set(cands) <= set(allcands)
pool = pool_all
print(
    "mode",
    cand_mode,
    weight_mode,
    pool_mode,
    "cands",
    len(cands),
    "pool",
    len(pool),
    "native",
    len(native),
    flush=True,
)

D = {"data": {z: (J0[k], W0[k]) for k, z in enumerate(pairs)}}
data = {}
for ij, (a, w) in D["data"].items():
    a = a.astype(float)
    w = w.astype(float)
    J = a[:, :, :12]
    z = a[:, :, 12]
    r = a[:, :, 13]
    F = np.concatenate([J, r[..., None]], axis=-1)
    G = F.reshape(-1, 13)
    data[ij] = (
        G.T @ (w.reshape(-1, 1) * G),
        ((z * w)[:, :, None] * F).sum(1),
        (w * z * z).sum(1),
    )
m = len(next(iter(data.values()))[1])


def neighbours(edges_):
    nb = [set() for _ in range(N)]
    for i, j in edges_:
        nb[i].add(j)
        nb[j].add(i)
    return nb


def block(i, js, schur, need_depth=False):
    js = sorted(js)
    nodes = [i] + js
    idx = np.array([6 * (u - 10) + k for u in nodes for k in range(6)] + [dim])
    H = np.zeros((len(idx), len(idx)))
    B = np.zeros((m, len(idx)))
    C = np.full(m, 0.01)
    for k, j in enumerate(js, 1):
        h, b, c = data[i, j]
        cols = list(range(6)) + list(range(6 * k, 6 * k + 6)) + [len(idx) - 1]
        H[np.ix_(cols, cols)] += h
        B[:, cols] += b
        C += c
    keep = idx >= 0
    if schur:
        H -= B.T @ (B / C[:, None])
    return idx[keep], H[np.ix_(keep, keep)], (B[:, keep], C) if need_depth else None


def build(edges_, schur, depth=False):
    H = np.zeros((dim + 1, dim + 1))
    blocks = []
    for i, js in enumerate(neighbours(edges_)):
        ix, hh, d = block(i, js, schur, depth)
        H[np.ix_(ix, ix)] += hh
        blocks.append((ix, hh, d))
    return H, blocks


H0, _ = build(native - held, False)
reg = np.maximum(1e-6, H0.diagonal()[:dim] * 1e-4)


def modified(H, blocks, nb, changes, schur):
    new = H.copy()
    edits = {}
    for (i, j), add in changes:
        for a, b in [(i, j), (j, i)]:
            js = edits.setdefault(a, nb[a].copy())
            (js.add if add else js.remove)(b)
    repl = {}
    for i, js in edits.items():
        ix, hh, _ = blocks[i]
        new[np.ix_(ix, ix)] -= hh
        ix, hh, d = block(i, js, schur)
        new[np.ix_(ix, ix)] += hh
        repl[i] = (ix, hh, d)
    return new, repl, edits


def eligible(p, r):
    return all(a >= b for a, b in zip(q[p], q[r]))


zero = {r for r in pool if all(not np.any(D["data"][z][1]) for z in [r, r[::-1]])}
H, blocks = build(native, True)
nb = neighbours(native)
from scipy.linalg import cholesky


def ld(H_):
    M_ = H_[:dim, :dim].copy(order="F")
    M_.flat[:: dim + 1] += reg
    return (
        2
        * np.log(
            cholesky(M_, lower=True, overwrite_a=True, check_finite=False).diagonal()
        ).sum()
        / dim
    )


def trial(hh, b, nn, p=None, r=None):
    return modified(
        hh, b, nn, ([(p, True)] if p else []) + ([(r, False)] if r else []), True
    )


base = ld(H)
ad = {p: ld(trial(H, blocks, nb, p)[0]) - base for p in cands}
loss = {
    r: 0 if r in zero else max(0, base - ld(trial(H, blocks, nb, None, r)[0]))
    for r in pool
}
ranking = sorted([(ad[p] - loss[r], p, r) for p in ad for r in pool], reverse=True)
key = "C"
h_, b_, n_, cur = H, blocks.copy(), nb.copy(), base
ax = set()
rx = set()
no = 0
hist = []
cache = {}
for _, p, r in ranking:
    if (
        cache.get(("skip", p))
        or p in ax
        or r in rx
        or (p in outside and no >= max(6, (len(ax) + 1) // 4))
    ):
        continue
    if r in zero:
        dl = 0.0
    else:
        if r not in cache:
            cache[r] = max(0, cur - ld(trial(h_, b_, n_, None, r)[0]))
        dl = cache[r]
    if dl > 0:
        if p not in cache:
            cache[p] = ld(trial(h_, b_, n_, p)[0]) - cur
        if dl > 0.1 * cache[p]:
            continue
    M_, repl, edits = trial(h_, b_, n_, p, r)
    score = ld(M_)
    if score <= cur + 1e-12:
        if r in zero:
            cache["skip", p] = True
        continue
    for i in edits:
        n_[i] = edits[i]
        b_[i] = repl[i]
    hist.append(
        dict(
            add=list(map(int, p)),
            remove=list(map(int, r)),
            loss=float(dl),
            net=float(score - cur),
        )
    )
    h_ = M_
    cur = score
    ax.add(p)
    rx.add(r)
    no += int(p in outside)
    cache.clear()
    if len(ax) == len(cands) or len(rx) == len(zero):
        break
out = {
    "mode": [cand_mode, weight_mode, pool_mode],
    "cands": len(cands),
    "pool": len(pool),
    "add": [t["add"] for t in hist],
    "remove": [t["remove"] for t in hist],
    "hist": hist,
}
Path(out_path).write_text(json.dumps(out))
print("done", len(hist), "zero", len(zero), flush=True)
