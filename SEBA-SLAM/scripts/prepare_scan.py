import csv
import json
import hashlib
import sys
from pathlib import Path as P

counts = {
    "0059": (1807, 20),
    "0207": (1988, 0),
    "0169": (2034, 14),
    "0106": (2324, 0),
    "0181": (2349, 11),
    "0000": (5578, 0),
    "0054": (6629, 9),
    "0233": (7643, 3),
}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def link(src, dst):
    if not dst.is_symlink():
        dst.symlink_to(src.resolve(strict=True))
    assert dst.samefile(src)


def prepare(k, verify):
    import numpy as np
    import cv2
    from scipy.spatial.transform import Rotation

    n, bad = counts[k]
    src = P("data/ScanNet") / ("scene" + k + "_00")
    pics = sorted(
        [x for x in (src / "color").glob("*.jpg") if x.stem.isdigit()],
        key=lambda x: int(x.stem),
    )
    assert [int(x.stem) for x in pics] == list(range(n))
    I = np.loadtxt(src / "intrinsic/intrinsic_color.txt")
    assert np.allclose(
        np.loadtxt(src / "calib.txt").flatten(), [I[0, 0], I[1, 1], I[0, 2], I[1, 2]]
    )
    out = P("prepared") / src
    if verify:
        (out / "color").mkdir(parents=True, exist_ok=True)
        link(src / "calib.txt", out / "calib.txt")
    gt = []
    rows = []
    invalid = []
    for i, x in enumerate(pics):
        dest = out / "color" / f"{i:06d}.jpg"
        if verify:
            link(x, dest)

        pose = np.loadtxt(src / "pose" / f"{i}.txt")
        assert pose.shape == (4, 4)
        valid = np.isfinite(pose).all()
        if valid:
            R = pose[:3, :3]
            assert (
                np.allclose(pose[3], [0, 0, 0, 1])
                and abs(np.linalg.det(R) - 1) < 1e-4
                and np.abs(R.T @ R - np.eye(3)).max() < 1e-4
            ), (i, x)
            gt.append([i, *pose[:3, 3], *Rotation.from_matrix(R).as_quat()])
        else:
            invalid.append((i, "nonfinite"))
        rows.append([i, i, str(x.resolve()), dest.name, int(valid), i])
    assert len(invalid) == bad, (k, len(invalid))
    if verify:
        from concurrent.futures import ThreadPoolExecutor

        cv2.setNumThreads(1)

        def decode(name):
            assert cv2.imread(str(out / "color" / name)) is not None, name

        with ThreadPoolExecutor(12) as pool:
            list(pool.map(decode, [z[3] for z in rows]))
        assert sorted(x.name for x in (out / "color").iterdir()) == [z[3] for z in rows]
        np.savetxt(out / "gt_valid_tum.txt", gt, fmt=["%d"] + ["%.15g"] * 7)
        link(out / "gt_valid_tum.txt", out / "traj.txt")
        with (out / "frames.csv").open("w") as f:
            csv.writer(f).writerows(
                [["index", "id", "source", "rgb", "valid", "cache"]] + rows
            )
        (out / "invalid.json").write_text(json.dumps(invalid))
        (out / "hashes.json").write_text(
            json.dumps(
                {x: sha(out / x) for x in ["frames.csv", "traj.txt", "calib.txt"]}
            )
        )
    print(k, n, len(gt), flush=True)


if __name__ == "__main__":
    for k in counts:
        prepare(k, "--verify" in sys.argv)
