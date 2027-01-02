"""Validate native products and aggregate metrics only in the new run record tree."""

import csv
import sys
import json
import ast
import numpy as np
from pathlib import Path as P

r = P(sys.argv[1])
root = r.parents[4]
if not __debug__ or root.name != "ck3_final" or r.parents[2].name != "seed_43":
    raise ValueError("Expected a CK3 formal run record")
d = json.loads((r / "performance.json").read_text())
scene = d["scene"]
mode = d["mode"]
dataset = r.parents[3].name
assert d["rc"] == 0 and scene == r.parent.name and mode == r.parents[1].name
o = P("outputs") / dataset / "seed_43" / mode / scene
ev = {
    x["stage"]: x
    for x in map(json.loads, (r / "events.jsonl").read_text().splitlines())
}
m = ev["map_save"]
m["pruned"] = m["created"] - m["final"]
m["sger"] = ev.get("sger")
m["scer"] = ev.get("scer")
(r / "mechanisms.json").write_text(json.dumps(m))


def write(path, rows):
    with path.open("w") as f:
        csv.writer(f).writerows(rows)


if dataset == "Replica":
    files = [x for x in o.rglob("*") if x.is_file()] + [
        o.parent / "meshes" / (scene + ".ply")
    ]
    write(
        r / "artifacts.csv",
        [["file", "bytes"]] + [[str(x), x.stat().st_size] for x in files],
    )
    for file in [
        "intrinsics.npy",
        "traj_kf.txt",
        "traj_full.txt",
        "3dgs_final.ply",
        "log.txt",
        "ape.txt",
        "evo.zip",
        "evo/alignment_transformation_sim3.npy",
        "eval_recon_w2.0.txt",
        "tsdf_mesh_w2.0.ply",
        "tsdf_mesh_w2.0_aligned.ply",
    ]:
        assert (o / file).stat().st_size > 0, file
    traj = np.loadtxt(o / "traj_full.txt")
    gt = np.loadtxt(P("prepared/data/Replica") / scene / "traj_tum.txt")
    assert (
        np.isfinite(traj).all()
        and len(traj) == len(gt) == 2000
        and np.array_equal(traj[:, 0], gt[:, 0])
    )
    kf = set(ev["saved"]["kf"])
    views = set(ev["saved"]["views"])
    ids = {int(x.stem) for x in (o / "renders/image_after_opt").glob("*.jpg")}
    assert (
        ids
        == {int(x.stem) for x in (o / "renders/depth_after_opt").glob("*.png")}
        == set(range(0, 2000, 5)) | kf | {1999}
    )
    write(
        r / "frames.csv",
        [["index", "rgb", "kf", "render", "kf_eval"]]
        + [
            [i, f"frame{i:06d}.jpg", int(i in kf), int(i in ids), int(i in views)]
            for i in range(2000)
        ],
    )
    write(r / "matches.csv", [["gt", "estimate"]] + list(zip(gt[:, 0], traj[:, 0])))
    err = np.load(o / "evo/error_array.npy")
    assert len(err) == 2000
    assert m["native"] == m["actual"] and ev["refine"]["steps"] == 2000
    d.update(json.loads((o / "psnr/after_opt/final_result.json").read_text()))
    d["kf_metrics"] = json.loads(
        (o / "psnr/after_opt/final_result_kf.json").read_text()
    )
    d["recon"] = ast.literal_eval((o / "eval_recon_w2.0.txt").read_text())
    d.update(
        ate_cm=float(np.sqrt(np.mean(err**2)) * 100),
        keyframes=len(kf),
        render_frames=len(ids),
        created=m["created"],
        final=m["final"],
        demo_s=ev["demo_done"]["t"] - ev["demo"]["t"],
        allocated=ev["saved"]["allocated"],
        reserved=ev["saved"]["reserved"],
    )
    for k in ("evo", "tsdf", "recon"):
        d[k + "_s"] = ev[k + "_done"]["t"] - ev[k]["t"]
elif dataset == "ScanNet":
    files = [x for x in o.rglob("*") if x.is_file()]
    for w in ("5.0", "10.0"):
        mesh = o / f"tsdf_mesh_w{w}.ply"
        copy = o.parent / "meshes" / f"{scene}_w{w}.ply"
        assert mesh.stat().st_size == copy.stat().st_size > 0
        files.append(copy)
    write(
        r / "artifacts.csv",
        [["file", "bytes"]] + [[str(x), x.stat().st_size] for x in files],
    )
    for file in [
        "intrinsics.npy",
        "traj_kf.txt",
        "traj_full.txt",
        "3dgs_final.ply",
        "log.txt",
        "ape.txt",
    ]:
        assert (o / file).stat().st_size > 0, file
    traj = np.loadtxt(o / "traj_full.txt")
    gt = np.loadtxt(P("prepared/data/ScanNet") / scene / "traj.txt")
    rgb = sorted((P("prepared/data/ScanNet") / scene / "color").iterdir())
    n = len(rgb)
    assert (
        np.isfinite(traj).all()
        and len(traj) == n
        and np.array_equal(traj[:, 0], np.arange(n))
    )
    from evo.core.sync import matching_time_indices

    gi, ti = matching_time_indices(gt[:, 0], traj[:, 0], max_diff=0.01)
    assert (
        np.array_equal(gt[:, 0], traj[ti, 0])
        and len(gi) == len(gt)
        and (scene != "scene0059_00" or len(gi) == 1787)
    )
    d.update(matched=len(gi), input_frames=n)
    kf = set(ev["saved"]["kf"])
    views = set(ev["saved"]["views"])
    ids = {int(x.stem) for x in (o / "renders/image_after_opt").glob("*.jpg")}
    assert (
        ids
        == {int(x.stem) for x in (o / "renders/depth_after_opt").glob("*.png")}
        == set(range(0, n, 5)) | kf | {n - 1}
    )
    write(
        r / "frames.csv",
        [["index", "rgb", "kf", "render", "kf_eval"]]
        + [
            [i, rgb[i].name, int(i in kf), int(i in ids), int(i in views)]
            for i in range(n)
        ],
    )
    write(r / "matches.csv", [["gt", "estimate"]] + list(zip(gt[:, 0], traj[ti, 0])))
    err = np.array(
        [
            float(
                next(
                    l for l in (o / "ape.txt").read_text().splitlines() if "rmse" in l
                ).split()[-1]
            )
        ]
    )
    assert m["native"] == m["actual"] and ev["refine"]["steps"] == 26000
    d.update(json.loads((o / "psnr/after_opt/final_result.json").read_text()))
    d["kf_metrics"] = json.loads(
        (o / "psnr/after_opt/final_result_kf.json").read_text()
    )
    d["all_frame_metrics"] = json.loads(
        (o / "psnr/after_opt/final_result.json").read_text()
    )
    d.update(d["kf_metrics"])
    d.update(
        ate_cm=float(np.sqrt(np.mean(err**2)) * 100),
        keyframes=len(kf),
        render_frames=len(ids),
        created=m["created"],
        final=m["final"],
        demo_s=ev["demo_done"]["t"] - ev["demo"]["t"],
        allocated=ev["saved"]["allocated"],
        reserved=ev["saved"]["reserved"],
    )
    for k in ("evo", "tsdf"):
        d[k + "_s"] = ev[k + "_done"]["t"] - ev[k]["t"]
elif dataset == "TUM":
    files = [x for x in o.rglob("*") if x.is_file()]
    write(
        r / "artifacts.csv",
        [["file", "bytes"]] + [[str(x), x.stat().st_size] for x in files],
    )
    for file in [
        "intrinsics.npy",
        "traj_kf.txt",
        "traj_full.txt",
        "3dgs_final.ply",
        "log.txt",
        "ape.txt",
    ]:
        assert (o / file).stat().st_size > 0, file
    traj = np.loadtxt(o / "traj_full.txt")
    gt = np.loadtxt(P("data/TUM_RGBD/processed") / scene / "traj_tum.txt")
    rgb = sorted((P("data/TUM_RGBD/processed") / scene / "colors").iterdir())
    n = len(rgb)
    assert (
        np.isfinite(traj).all()
        and len(traj) == len(gt) == n
        and np.max(abs(traj[:, 0] - gt[:, 0])) < 0.01
    )
    kf = set(ev["saved"]["kf"])
    views = set(ev["saved"]["views"])
    ids = {int(x.stem) for x in (o / "renders/image_after_opt").glob("*.jpg")}
    assert (
        ids
        == {int(x.stem) for x in (o / "renders/depth_after_opt").glob("*.png")}
        == set(range(0, n, 5)) | kf | {n - 1}
    )
    write(
        r / "frames.csv",
        [["index", "rgb", "kf", "render", "kf_eval"]]
        + [
            [i, rgb[i].name, int(i in kf), int(i in ids), int(i in views)]
            for i in range(n)
        ],
    )
    write(r / "matches.csv", [["gt", "estimate"]] + list(zip(gt[:, 0], traj[:, 0])))
    err = np.array(
        [
            float(
                next(
                    l for l in (o / "ape.txt").read_text().splitlines() if "rmse" in l
                ).split()[-1]
            )
        ]
    )
    assert m["native"] == m["actual"] and ev["refine"]["steps"] == 8000
    d.update(json.loads((o / "psnr/after_opt/final_result.json").read_text()))
    d["kf_metrics"] = json.loads(
        (o / "psnr/after_opt/final_result_kf.json").read_text()
    )
    d.update(
        ate_cm=float(np.sqrt(np.mean(err**2)) * 100),
        keyframes=len(kf),
        render_frames=len(ids),
        created=m["created"],
        final=m["final"],
        demo_s=ev["demo_done"]["t"] - ev["demo"]["t"],
        allocated=ev["saved"]["allocated"],
        reserved=ev["saved"]["reserved"],
    )
    for k in ("evo",):
        d[k + "_s"] = ev[k + "_done"]["t"] - ev[k]["t"]

else:
    raise ValueError(dataset)
with (o / "3dgs_final.ply").open("rb") as f:
    assert (
        int(next(x for x in f if x.startswith(b"element vertex")).split()[-1])
        == m["final"]
    )
targets = []
for name in ("SGER", "SCER", "SGER_CK3"):
    if mode in (name, "SEBA_" + name):
        event = ev["scer" if name == "SCER" else "sger"]
        assert event["before"] == event["after"]
        if name == "SGER_CK3":
            assert event["variant"] == name
        targets.append(name)
if mode == "SGCR" or mode.startswith("SEBA_"):
    assert m["sgcr"]["before"] == m["sgcr"]["after"]
    targets.append("SGCR")
d["cold_est_s"] = d["seconds"]
for target in targets:
    stats = sorted(
        (r.parents[2] / ("prepare_" + target) / scene).glob("*/performance.json")
    )
    if not stats:
        d["cold_est_s"] = None
        break
    stat = json.loads(stats[-1].read_text())
    if stat["rc"]:
        d["cold_est_s"] = None
        break
    d["cold_est_s"] += stat["seconds"]
assert np.isfinite(
    [d[x] for x in ("ate_cm", "mean_ssim", "mean_lpips", "mean_psnr")]
).all()
(r / "summary.json").write_text(json.dumps(d, indent=2))
rows = [
    json.loads(x.read_text())
    for x in sorted((root / dataset).glob("seed_43/*/*/*/summary.json"))
]
keys = list(d)
write(
    root / (dataset + "_results.csv"),
    [keys] + [[row.get(k) for k in keys] for row in rows],
)
