"""Attach read-only inputs by symlink. Never overwrite an existing path."""

from pathlib import Path
import argparse
import hashlib

p = argparse.ArgumentParser()
p.add_argument("hislam", type=Path, nargs="?", default=Path("../HI-SLAM2"))
src = p.parse_args().hislam.resolve(strict=True)
dst = Path(__file__).resolve().parents[1]
if src == dst:
    raise SystemExit("Pass the original HI-SLAM2 directory")
files = [
    "data",
    "pretrained_models/omnidata_dpt_depth_v2.ckpt",
    "pretrained_models/omnidata_dpt_normal_v2.ckpt",
]
for q in src.glob("droid_backends*.so"):
    files.append(q.name)
for f in files:
    source = (src / f).resolve(strict=True)
    target = dst / f
    if target.is_symlink() or target.exists():
        if target.resolve() != source:
            raise FileExistsError(f"Will not overwrite {target}")
for f in files:
    target = dst / f
    if not target.exists():
        target.symlink_to((src / f).resolve(strict=True))
    print(target, "->", target.resolve())
for name in ("Replica", "ScanNet", "TUM"):
    (dst / "outputs" / name).mkdir(parents=True, exist_ok=True)
droid = Path("pretrained_models/droid.pth")
if (src / droid).exists() and hashlib.sha256(
    (src / droid).read_bytes()
).digest() != hashlib.sha256((dst / droid).read_bytes()).digest():
    raise SystemExit(
        "Original droid.pth differs from bundled upstream weight. Resolve before comparisons."
    )
