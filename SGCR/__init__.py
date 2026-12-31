import torch, numpy as np, cv2
from .birth_policy import SemanticFrames


class Policy(SemanticFrames):

    @staticmethod
    def demand(residual, segment, support, n):
        ix = segment.flatten().long()
        r = residual.flatten()
        active = (support.flatten() > 0) & (ix > 0)
        total = r.new_zeros(n).scatter_add_(0, ix, r * active)
        count = r.new_zeros(n).scatter_add_(0, ix, active.to(r))
        regional = total / (count + 32)
        return (r * regional[ix] * support.flatten().to(r)).reshape_as(residual)

    def __init__(self, args):
        from pathlib import Path
        import tempfile

        args.mask_dir = (
            Path(__file__).resolve().parent
            / "cache"
            / Path(args.imagedir).parent.name
            / f"{args.start}"
        )
        super().__init__(args)
        self.mode = "J3"
        self.ledger = tempfile.TemporaryFile(mode="w+")

    def sample(self, cam, full, sampled, W):
        native = len(sampled.points)
        if hasattr(cam, "f_previous"):
            sel = self.online(
                cam, np.asarray(full.points), np.asarray(sampled.points), W
            )
            if sel is not None:
                sampled = full.select_by_index(sel)
        if len(sampled.points) != native:
            raise RuntimeError("SGCR birth count changed")
        print(int(cam.tstamp), native, len(sampled.points), file=self.ledger)
        return sampled

    @torch.no_grad()
    def prepare(self, views):
        self.keys = sorted(views)
        self.index = {k: i for (i, k) in enumerate(self.keys)}
        self.info = {}
        self.history = {}
        self.batches = []
        dev = views[self.keys[0]].original_image.device
        dev = torch.device("cuda") if dev.type == "cpu" else dev
        frames = []
        for k in self.keys:
            v = views[k]
            (H, W) = (int(v.image_height), int(v.image_width))
            f = self.frame(v, "cpu")
            lab = f.segments.numpy().copy()
            lab[(f.confidence.numpy() < 0.65) | (lab <= 0)] = 0
            n = int(lab.max()) + 1
            cls = np.full(n, -1)
            cls[lab] = f.categories.numpy()
            cls[0] = -1
            rgb = v.original_image.detach().cpu().numpy().mean(0).astype("f")
            sharp = np.abs(cv2.Laplacian(rgb, cv2.CV_32F))
            depth = v.depth.detach().cpu().numpy().squeeze()
            valid = np.isfinite(depth) & (depth > 0)
            size = np.bincount(lab.ravel(), minlength=n)
            qual = np.bincount(
                lab.ravel(), weights=(sharp * valid).ravel(), minlength=n
            ) / size.clip(1)
            pose = np.eye(4)
            pose[:3, :3] = v.R.detach().cpu().numpy()
            pose[:3, 3] = v.T.detach().cpu().numpy().reshape(3)
            K = np.array(
                [
                    [float(v.fx), 0, float(v.cx)],
                    [0, float(v.fy), float(v.cy)],
                    [0, 0, 1.0],
                ]
            )
            frames.append((lab, cls, depth, qual, pose, K))
        total = sum((len(t[1]) for t in frames))
        starts = np.cumsum([0] + [len(t[1]) for t in frames])
        self.bias = torch.zeros(total, 3, device=dev)
        self.seen = torch.zeros(total, device=dev)
        self.priority = torch.full((len(views),), 0.025, device=dev)
        self.draws = [0] * len(views)
        self.probs = None
        self.activity = torch.zeros((), device=dev)
        for i, k in enumerate(self.keys):
            (lab, cls, depth, qual, pose, K) = frames[i]
            n = len(cls)
            (h, w) = lab.shape
            (y, x) = np.mgrid[1:h:4, 1:w:4].reshape(2, -1)
            g = lab[y, x]
            z = depth[y, x]
            good = (g > 0) & np.isfinite(z) & (z > 0)
            xyz = (
                np.stack([x, y, np.ones_like(x)], 1)
                @ np.linalg.inv(K).T
                * np.where(good, z, 0)[:, None]
            )
            size = np.bincount(g, minlength=n)
            links = np.zeros((n, 4), dtype=int)
            weights = np.zeros((n, 4))
            for slot, j in enumerate([i - 2, i - 1, i + 1, i + 2]):
                if not 0 <= j < len(frames):
                    continue
                (lab2, c2, d2, q2, cam, K2) = frames[j]
                tr = cam @ np.linalg.inv(pose)
                xy = (xyz @ tr[:3, :3].T + tr[:3, 3]) @ K2.T
                (u, v) = np.rint(xy[:, :2] / xy[:, 2:].clip(0.001)).astype(int).T
                keep = good & (xy[:, 2] > 0) & (u >= 0) & (u < w) & (v >= 0) & (v < h)
                u = u.clip(0, w - 1)
                v = v.clip(0, h - 1)
                g2 = lab2[v, u]
                keep &= (
                    (abs(d2[v, u] - xy[:, 2]) < 0.05 * xy[:, 2])
                    & (cls[g] == c2[g2])
                    & (g2 > 0)
                )
                mat = np.bincount(
                    g[keep] * len(c2) + g2[keep], minlength=n * len(c2)
                ).reshape(n, -1)
                match = mat.argmax(1)
                hits = mat.max(1)
                ok = (
                    (hits >= 8)
                    & (hits >= 0.2 * size)
                    & (mat.argmax(0)[match] == np.arange(n))
                )
                links[ok, slot] = starts[j] + match[ok]
                weights[ok, slot] = hits[ok] / size[ok]
            self.events["links"] += int((weights > 0).sum())
            ix = torch.as_tensor(lab, dtype=torch.int32, device=dev)
            sub = ix[1::4, 1::4].long().flatten()

            def gpu(arr):
                return torch.as_tensor(arr, device=dev, dtype=torch.float32)

            other = np.concatenate([t[3] for t in frames])[links]
            ref = (other * weights).sum(1) / weights.sum(1).clip(1e-06)
            q = np.where(weights.sum(1) > 0, (qual + 0.005) / (ref + 0.005), 1.0).clip(
                0.5, 2.0
            )
            q[0] = 1.0
            self.info[k] = (
                ix,
                sub,
                gpu(size),
                torch.as_tensor(links, device=dev),
                gpu(weights),
                gpu(q),
                slice(starts[i], starts[i + 1]),
            )
        print(
            "Mapping prepared", self.mode, len(views), self.events["links"], flush=True
        )

    @torch.no_grad()
    def correction(self, k, image, target):
        self.events["iterations"] += 1
        idx = self.index[k]
        self.draws[idx] += 1
        (ix, g, size, links, w, q, sl) = self.info[k]
        return None

    @torch.no_grad()
    def collect(self, k, v, x, y, g, pkg):
        if self.draws[self.index[k]] > 3:
            return
        (lab, _, _, _, w, _, _) = self.info[k]
        (h, b) = lab.shape
        z = v.depth.squeeze().to(x)
        good = (lab > 0) & (w.sum(1)[lab] > 0) & (z > 0.1) & (z < 10)
        r = (x - y).abs().mean(0)
        r = torch.minimum(self.history.get(k, r), r)
        self.history[k] = r.half()
        if self.draws[self.index[k]] != 3:
            return
        R = v.R.to(x)
        T = v.T.to(x).reshape(3)
        good &= r > 0.04
        support = (w.sum(1) / w.shape[1])[lab.long()] * good
        score = self.demand(r * good, lab, support, len(w))
        self.events["joint_pixels"] += int((score > 0).sum())
        peak = torch.nn.functional.max_pool2d(score[None], 5, 1, 2)[0]
        (val, ix) = (score * (score == peak)).flatten().topk(512)
        ix = ix[val > 0]
        (t, u) = (ix // b, ix % b)
        depth = z[t, u]
        p = torch.stack(
            ((u - v.cx) / v.fx * depth, (t - v.cy) / v.fy * depth, depth), 1
        )
        self.batches.append(
            (
                val[val > 0],
                (p - T) @ R,
                y[:, t, u].T,
                depth / v.fx,
                torch.full_like(t, int(k)),
                lab[t, u].long() + self.info[k][-1].start,
            )
        )
        self.activity += val.sum()

    @torch.no_grad()
    def stats(self, g, pkg):
        if not hasattr(self, "acc"):
            self.acc = g.get_xyz.new_zeros((3, len(g.get_xyz)))
        self.acc[0] += pkg["visibility_filter"]
        self.acc[1] += pkg["n_touched"].reshape(-1)
        self.acc[2] += g._xyz.grad.norm(dim=-1).nan_to_num()

    @torch.no_grad()
    def inject(self, g):
        from gaussian.utils.sh_utils import RGB2SH

        self.ledger.seek(0)
        rows = np.loadtxt(self.ledger, dtype=int, ndmin=2)
        base = int(rows[:, 1].sum())
        saved = base - int(rows[:, 2].sum())
        before = len(g.get_xyz)
        assert saved == 0 and np.array_equal(rows[:, 1], rows[:, 2])
        self.events["created_before"] = int(g.created)
        if not self.batches or not any((len(x[0]) for x in self.batches)):
            self.events.update(
                native=base, deferred=0, moved=0, before=before, after=before
            )
            return
        (val, xyz, col, scale, keys, regions) = [
            torch.cat(a) for a in zip(*self.batches)
        ]
        assert len(val) > 0
        assert saved == 0
        from scipy.spatial import cKDTree

        dist = cKDTree(g.get_xyz.cpu().numpy()).query(g.get_xyz.cpu().numpy(), k=2)[0][
            :, 1
        ]
        near = (
            torch.as_tensor(dist, device=val.device) < 2 * g.get_scaling.max(1).values
        )
        (vis, touch, grad) = self.acc
        opacity = g.get_opacity.flatten()
        cost = opacity * (touch + 1) / (vis + 1) * (1 + grad / (grad.mean() + 1e-09))
        cand = torch.where(near & (vis >= 3) & (cost <= cost.median()))[0]
        donor = cand[cost[cand].argsort()]
        ix = val.argsort(descending=True)
        n = min(len(ix), len(donor), base // 10)
        (ix, donor) = (ix[:n], donor[:n])
        gain = val[ix] / val.mean().clamp_min(1e-08)
        loss = cost[donor] / cost.mean().clamp_min(1e-08)
        (ix, donor) = (ix[gain > loss], donor[gain > loss])
        n = len(ix)
        assert n == donor.unique().numel()
        self.events.update(targets=len(val), donors=len(cand))
        pts = xyz[ix]
        ids = keys[ix].cpu().int()
        rgb = RGB2SH(col[ix])[:, None, :]
        sc = (scale[ix, None] * 1.4).log().expand(-1, g._scaling.shape[1]).contiguous()
        rot = pts.new_zeros(n, 4)
        rot[:, 0] = 1
        args = (
            pts,
            rgb,
            pts.new_zeros((n, *g._features_rest.shape[1:])),
            pts.new_full((n, 1), -1.4),
            sc,
            rot,
        )
        for p, v in zip(
            (
                g._xyz,
                g._features_dc,
                g._features_rest,
                g._opacity,
                g._scaling,
                g._rotation,
            ),
            args,
        ):
            p[donor] = v
            for a in g.optimizer.state.get(p, {}).values():
                if torch.is_tensor(a) and a.shape == p.shape:
                    a[donor] = 0
        g.unique_kfIDs[donor.cpu()] = ids
        g.n_obs[donor.cpu()] = 0
        for p in (g.xyz_gradient_accum, g.denom, g.max_radii2D):
            p[donor] = 0
        assert len(g.get_xyz) == before + saved and n <= base // 10
        self.events.update(
            native=base,
            deferred=saved,
            moved=0 if saved else n,
            before=before,
            after=len(g.get_xyz),
        )
        self.history.clear()
        self.batches.clear()
        print("Budget", self.events, flush=True)

    @torch.no_grad()
    def online(self, cam, full, sampled, W):
        m = len(sampled)
        n = len(full)
        if not m or m == n:
            return None
        dev = cam.R.device
        (f, detail, edge, weight, _) = self.maps(cam, dev)
        (h, b) = detail.shape
        X = torch.as_tensor(full.copy(), device=dev, dtype=torch.float32)

        def pixels(coords, R, T, v):
            q = coords @ R.T + T.reshape(3)
            d = q[:, 2].clamp_min(0.001)
            u = (q[:, 0] * float(v.fx) / d + float(v.cx)).round().long()
            t = (q[:, 1] * float(v.fy) / d + float(v.cy)).round().long()
            ok = (q[:, 2] > 0.1) & (u >= 0) & (u < b) & (t >= 0) & (t < h)
            return (t.clamp(0, h - 1), u.clamp(0, b - 1), d, ok)

        mat = X.new_tensor(W)
        (t, u, z, valid) = pixels(X, mat[:3, :3], mat[:3, 3], cam)
        (a, c, _, _) = pixels(X.new_tensor(sampled), mat[:3, :3], mat[:3, 3], cam)
        reverse = torch.full((h * b,), -1, dtype=torch.long, device=dev)
        reverse[t * b + u] = torch.arange(n, device=dev)
        ids = reverse[a * b + c]
        assert (ids >= 0).all() and ids.unique().numel() == m
        known = valid & (f.segments[t, u] > 0) & (f.confidence[t, u] >= 0.65)
        err = cam.f_error.to(X).squeeze().nan_to_num().clamp(0, 3)[t, u]
        evidence = torch.zeros_like(z)
        votes = torch.zeros_like(z)
        for v, prev in cam.f_previous:
            (j, i, d, inside) = pixels(X, v.R.to(X), v.T.to(X), v)
            y = self.frame(v, dev)
            dep = v.depth.squeeze().to(X)[j, i]
            consistent = (
                known
                & inside
                & (y.confidence[j, i] >= 0.65)
                & (y.segments[j, i] > 0)
                & (y.categories[j, i] == f.categories[t, u])
                & ((dep - d).abs() < 0.05 * d)
            )
            votes += consistent & (prev.to(X)[j, i] > 0)
            evidence = torch.maximum(
                evidence,
                torch.where(consistent, torch.minimum(err, prev.to(X)[j, i]), 0.0),
            )
        supported = evidence > 0
        self.events["supported"] += int(supported.sum())
        if not supported.any():
            return None
        detail1 = detail[t, u]
        high = detail1 >= torch.quantile(detail1[known], 0.6)
        score = weight[t, u] * (1 + 2 * edge[t, u].float()) * (1 + 0.3 * evidence)
        pool = supported & (edge[t, u] | high)
        group = f.segments[t, u].long().clamp_min(0)
        score = self.demand(
            evidence, group, votes / len(cam.f_previous), int(group.max()) + 1
        )
        pool &= score > 0
        pool[ids] = False
        src = ids[known[ids] & ~edge[t[ids], u[ids]] & ~high[ids]]
        k = min(round(0.4 * m), int(pool.sum()), len(src))
        if not k:
            return None
        donor = src[score[src].argsort()[:k]]
        rng = torch.Generator(device=dev).manual_seed(43 + int(cam.tstamp))
        targets = torch.multinomial(
            score * pool.float(), k, replacement=False, generator=rng
        )
        targets = targets[score[targets].argsort(descending=True)]
        ok = score[targets] > score[donor]
        keep = torch.zeros(n, device=dev, dtype=torch.bool)
        keep[ids] = True
        keep[donor[ok]] = False
        keep[targets[ok]] = True
        sel = keep.nonzero().flatten()
        assert len(sel) == m
        self.events["online_swaps"] += int(ok.sum())
        self.events["online_frames"] += 1
        self.events["boundary_targets"] += int(
            edge[t[targets[ok]], u[targets[ok]]].sum()
        )
        return sel.cpu().tolist()
