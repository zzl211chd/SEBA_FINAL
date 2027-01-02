import numpy as np, json

s = json.load(open("geo.json"))
a = np.load("labels53.npz")
assert np.array_equal(a["tstamp"], s["stamps"])
l = a["lab"].astype(int)
c = a["conf"].astype(float)
c[c < 0.35] = 0
n, h, w = l.shape
edges = list(map(tuple, s["edges"]))
old = {tuple(e) for e in s["old"] if e[0] > e[1]}
cand = sorted(set(edges) - old)


def level(k):
    out = []
    for y in range(k):
        for x in range(k):
            z = np.s_[:, y * h // k : (y + 1) * h // k, x * w // k : (x + 1) * w // k]
            hist = np.stack(
                [
                    np.bincount(t.ravel(), weights=u.ravel(), minlength=150)
                    for t, u in zip(l[z], c[z])
                ]
            )
            out.append(np.sqrt(hist / hist.sum(1, keepdims=True).clip(1e-9)))
    return np.stack(out, 1)


def sim(x):
    x = x.reshape(n, -1)
    x = x / np.linalg.norm(x, axis=1, keepdims=True).clip(1e-9)
    return x @ x.T


g, q = level(1), level(2)
X = np.concatenate([g, q], 1)
S = sim(X)


def select(m, key):
    assert np.isfinite(m).all()
    kept = set()
    for i in range(n):
        es = [e for e in cand if i in e]
        kept.update(sorted(es, key=lambda e: (-m[e], e))[:3])
    print(key, len(kept), flush=True)
    json.dump(sorted(kept), open(key + ".candidates", "w"))


# C: reciprocal distinctiveness, prefer weaker of the two standardized scores
Z = np.zeros_like(S)
for i in range(n):
    js = [sum(e) - i for e in cand if i in e]
    if js:
        v = S[i, js]
        Z[i, js] = (v - v.mean()) / (v.std() + 1e-8)
select(np.minimum(Z, Z.T), "C")
