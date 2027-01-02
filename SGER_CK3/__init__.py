from pathlib import Path
import torch, numpy as np, json, subprocess, tempfile, sys, os

ROOT = Path(__file__).resolve().parent


class Selector:
    def __init__(self, args):
        rgb = Path(args.imagedir)
        self.cache = ROOT / "cache" / rgb.parent.name / str(args.start)
        meta = json.loads((self.cache / "meta.json").read_text())
        names = sorted(os.listdir(rgb))[args.start : args.start + args.length]
        if (
            args.undistort
            or meta["source"] != str(rgb.resolve())
            or meta["crop"] != args.cropborder
            or names != meta["names"][: len(names)]
        ):
            raise ValueError("SGER_CK3 cache does not match input frames or crop")

    @torch.no_grad()
    def apply(self, g, backend, n):
        if n <= 10:
            return
        v = backend.video
        with tempfile.TemporaryDirectory(prefix="graph-", dir=self.cache) as d:
            d = Path(d)
            ids = v.tstamp[:n].long().cpu().tolist()
            lab = []
            conf = []
            for i in ids:
                with np.load(self.cache / f"{i}.npz") as x:
                    lab.append(x["lab"])
                    conf.append(x["conf"])
            assert tuple(lab[0].shape) == tuple(v.disps.shape[-2:])
            np.savez(d / "labels53.npz", tstamp=ids, lab=lab, conf=conf)
            extract(g, v, n, vars(backend), d)
            env = dict(os.environ, OPENBLAS_NUM_THREADS="2", MKL_NUM_THREADS="2")
            for task in [
                ["candidates.py"],
                ["score.py", ".", "C", "geo", "all", "C.json"],
                ["gate.py", ".", "audit", "0", "all", "unused"],
            ]:
                subprocess.run(
                    [sys.executable, str(ROOT / task[0]), *task[1:]],
                    cwd=d,
                    env=env,
                    check=True,
                )
            plan = json.loads((d / "SGER3C.json").read_text())
            replace(g, plan)


def replace(g, plan):
    before = list(zip(g.ii.tolist(), g.jj.tolist()))
    rm = set(map(tuple, plan["remove"]))
    new = [e for i, j in plan["add"] for e in ((i, j), (j, i))]
    removed = rm | {(j, i) for i, j in rm}
    assert (
        len(removed) == len(new) == len(set(new))
        and removed <= set(before)
        and not set(before).intersection(new)
    )
    if rm:
        g.rm_factors(torch.tensor([e in removed for e in before], device=g.ii.device))
        i, j = zip(*new)
        g.add_factors(list(i), list(j), remove=False)
    after = list(zip(g.ii.tolist(), g.jj.tolist()))
    assert len(before) == len(after) and set(after) == (set(before) - removed) | set(
        new
    )
    from seba_audit import event
    event('sger',variant='SGER_CK3',candidates=plan['cands'],swaps=len(rm),before=len(before),after=len(after))
    print(
        "SGER_CK3",
        plan["cands"],
        "candidates,",
        len(rm),
        "replaced pairs,",
        len(after),
        "directed edges",
    )


def extract(g, v, n, params, d):
    def pairs(g):
        return list(zip(g.ii.tolist(), g.jj.tolist()))

    from modules.corr import AltCorrBlock
    from geom.projective_ops import projective_transform
    from lietorch import SE3
    import torch.nn.functional as F

    h, w = v.disps.shape[-2:]
    old = pairs(g)
    native = {(i, j) for i, j in old if i > j}
    assert len(old) == 2 * len(native) and set(old) == native | {
        (j, i) for i, j in native
    }
    ii, jj = torch.meshgrid(torch.arange(n), torch.arange(n), indexing="ij")
    dist = v.distance(ii.flatten(), jj.flatten(), beta=0.3).cpu().numpy().reshape(n, n)
    proposed = {
        (i, j)
        for i in range(10, n)
        for j in range(i - 9)
        if (i, j) not in native and np.isfinite(dist[i, j]) and dist[i, j] <= 100
    }
    rem = sorted(
        (i, j)
        for i, j in native
        if i - j >= 10 and i - j > params["backend_radius"] + 1
    )
    corr = AltCorrBlock(v.fmaps[:n].view(1, n, 128, h, w))
    grid = g.coords0

    def predict(pp):
        es = [e for i, j in pp for e in ((i, j), (j, i))]
        i = torch.tensor([p[0] for p in es], device=g.ii.device)
        j = torch.tensor([p[1] for p in es], device=g.ii.device)
        q, valid = v.reproject(i, j)
        motion = (
            torch.cat([q - grid, torch.zeros_like(q)], -1)
            .permute(0, 1, 4, 2, 3)
            .clamp(-64, 64)
        )
        c = corr(q, i, j)
        with torch.cuda.amp.autocast(enabled=True):
            _, delta, wt = g.update_op(v.nets[None, i], v.inps[None, i], c, motion)
        t = q[0] + delta[0].float()
        wgt = wt[0].float()
        valid = valid[0, ..., 0] > 0
        inside = (
            valid
            & (t[..., 0] >= 0)
            & (t[..., 0] < w - 1)
            & (t[..., 1] >= 0)
            & (t[..., 1] < h - 1)
        )
        quality = inside & (wgt.mean(-1) >= 0.1)
        # Reciprocal sampling in BA lattice, same validity for all groups.
        rev = torch.arange(len(es), device=i.device) ^ 1
        xy = t.clone()
        xy[..., 0] = 2 * xy[..., 0] / (w - 1) - 1
        xy[..., 1] = 2 * xy[..., 1] / (h - 1) - 1
        xy = xy.nan_to_num(nan=2, posinf=2, neginf=-2)
        back = F.grid_sample(
            t[rev].permute(0, 3, 1, 2), xy, align_corners=True
        ).permute(0, 2, 3, 1)
        support = F.grid_sample(quality[rev, None].float(), xy, align_corners=True)[
            :, 0
        ]
        good = quality & (support > 0.999) & ((back - grid).norm(dim=-1) <= 1)
        return i, j, t, good, wgt, delta[0].float(), inside

    pp = sorted(native | proposed)
    es = []
    arrays = []
    wt = []
    ok = []
    dest = []
    vis=[]
    qual = []

    def sub(t):
        return t[:, 1::4, 1::4].flatten(1, 2).contiguous().cpu().numpy()

    for a in range(0, len(pp), 8):
        batch = pp[a : a + 8]
        i, j, t, good, wgt, delta, inside = predict(batch)
        q = good.float().mean((1, 2)).view(-1, 2).min(1).values
        wq = wgt.reshape(len(batch), -1).mean(1)
        keep = [k for k, p in enumerate(batch) if p in native or q[k].item() >= 0.15]
        if not keep:
            continue
        es.extend(batch[k] for k in keep)
        qual.extend((q[k].item(), wq[k].item()) for k in keep)
        take = [2 * k + z for k in keep for z in (0, 1)]
        _, valid, (ji, jj, jz) = projective_transform(
            SE3(v.poses[None]), v.disps[None], v.intrinsics[None], i, j, jacobian=True
        )
        J = torch.cat([ji[0], jj[0], jz[0], delta[..., None]], -1)
        geo = (
            good
            & (valid[0, ..., 0] > 0)
            & torch.isfinite(J).all(-1).all(-1)
            & torch.isfinite(wgt).all(-1)
        )
        arrays.append(sub(J.nan_to_num(0.0, 0.0, 0.0))[take])
        wt.append(sub(wgt.nan_to_num(0.0, 0.0, 0.0).clamp_min(0))[take])
        vis.append(sub(inside)[take])
        ok.append(sub(geo)[take])
        u = t[..., 0].nan_to_num().round().long().clamp(0, w - 1)
        y = t[..., 1].nan_to_num().round().long().clamp(0, h - 1)
        dest.append(sub((y * w + u).int())[take])
    out = dict(
        n=n,
        old=old,
        edges=es,
        pool=rem,
        quality=qual,
        outside=[p for p in es if p in proposed and dist[p] > params["backend_thresh"]],
        shape=[h, w],
        stamps=v.tstamp[:n].tolist(),
    )
    np.save(d / "vis.npy",np.concatenate(vis))
    (d / "geo.json").write_text(json.dumps(out, default=int))
    for name, x in zip(("jac", "match", "valid", "target"), (arrays, wt, ok, dest)):
        np.save(d / name, np.concatenate(x))
    print(
        "native",
        len(native),
        "pool",
        len(rem),
        "proposed",
        len(proposed),
        "eligible",
        len(es) - len(native),
        flush=True,
    )
