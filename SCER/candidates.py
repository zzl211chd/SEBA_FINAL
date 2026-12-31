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


g, q = level(1), level(2)
X = np.concatenate([g, q], 1)


def select(m, key):
    assert np.isfinite(m).all()
    kept = set()
    for i in range(n):
        es = [e for e in cand if i in e]
        kept.update(sorted(es, key=lambda e: (-m[e], e))[:2])
    print(key, len(kept), flush=True)
    json.dump(sorted(kept), open(key + ".candidates", "w"))


# R57-A counts each undirected native edge once. Use global overlap
# for the class discount, then apply it to every spatial cell.
cover = np.zeros((n, 150))
for i, j in old:
    overlap = g[i, 0] * g[j, 0]
    cover[i] += overlap
    cover[j] += overlap
Y = X / (1 + cover[:, None, :]) ** 0.25
Y = Y.reshape(n, -1)
# Deliberately unnormalized: cosine normalization would change R57-A.
select(Y @ Y.T, "A")
