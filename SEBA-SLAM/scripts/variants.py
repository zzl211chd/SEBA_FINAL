"""Shared CLI for dataset drivers. Native demo arguments remain in the drivers."""

import argparse
import json
import os
import subprocess
from pathlib import Path


class Variant:
    def __init__(self, dataset):
        p = argparse.ArgumentParser()
        trajectory = p.add_mutually_exclusive_group()
        trajectory.add_argument("--sger", action="store_true")
        trajectory.add_argument("--scer", action="store_true")
        p.add_argument("--sgcr", action="store_true")
        p.add_argument("--seed", type=int)
        p.add_argument("--scene", action="append", help="Exact folder name, repeatable")
        p.add_argument(
            "--prepare", action="store_true", help="Prepare semantic caches only"
        )
        a = self.args = p.parse_args()
        if a.prepare and not (a.sger or a.scer or a.sgcr):
            p.error("Select --sger or --scer, optionally with --sgcr, or --sgcr alone")
        if a.seed is not None and not 0 <= a.seed < 2**31:
            p.error("Seed out of range")
        self.dataset = dataset
        if a.scer:
            mode = "SEBA_SCER" if a.sgcr else "SCER"
        else:
            mode = ("baseline", "SGER", "SGCR", "SEBA_SGER")[a.sger + 2 * a.sgcr]
        self.flags = (" --scer" if a.scer else " --sger" if a.sger else "") + (
            " --sgcr" if a.sgcr else ""
        )
        seed = "seed"
        if a.seed is not None:
            seed += f"_{a.seed}"
            self.flags += f" --seed {a.seed}"
        self.out = f"outputs/{dataset}/{seed}/{mode}"

    def scenes(self, seqs):
        names = self.args.scene
        if names:
            missing = set(names) - {Path(s).name for s in seqs}
            if missing:
                raise SystemExit(f"Unknown scene(s): {missing}")
            seqs = [s for s in seqs if Path(s).name in names]
        if not seqs:
            raise SystemExit(f"No {self.dataset} scenes. Check data and preprocessing.")
        for s in seqs:
            if not all(c.isalnum() or c in "_-./" for c in s):
                raise ValueError(s)
            rgb = Path(s) / ("color" if self.dataset == "ScanNet" else "colors")
            if not rgb.is_dir():
                raise FileNotFoundError(rgb)
            if self.args.prepare:
                for module, enabled, model in [
                    ("SCER", self.args.scer, "segformer-b0-ade20k"),
                    ("SGER", self.args.sger, "segformer-b0-ade20k"),
                    ("SGCR", self.args.sgcr, "mask2former-swin-base-coco-panoptic"),
                ]:
                    if not enabled:
                        continue
                    root = Path("..") / module
                    cache = root / "cache" / Path(s).name / "0"
                    if cache.exists():
                        meta = cache / (
                            "meta.json"
                            if module in ("SGER", "SCER")
                            else "v7_metadata.json"
                        )
                        names = sorted(os.listdir(rgb))
                        if not meta.is_file():
                            raise SystemExit(
                                f"Incomplete cache: {cache}. Move it aside and rerun --prepare."
                            )
                        info = json.loads(meta.read_text())
                        expected = {
                            f"{i}.npz" if module in ("SGER", "SCER") else f"{i:06d}.npz"
                            for i in range(len(names))
                        }
                        if (
                            info["source"] != str(rgb.resolve())
                            or info.get("names", info.get("rgb_names")) != names
                            or not expected.issubset(os.listdir(cache))
                            or (
                                module in ("SGER", "SCER")
                                and info["crop"]
                                != (12 if self.dataset == "ScanNet" else 0)
                            )
                        ):
                            raise SystemExit(
                                f"Cache mismatch: {cache}. Move it aside and rerun --prepare."
                            )
                        print("Reusing", cache)
                        continue
                    cmd = [
                        "python",
                        str(root / "prepare.py"),
                        "--imagedir",
                        str(rgb),
                        "--model",
                        str(root / "models" / model),
                    ]
                    if module in ("SGER", "SCER") and self.dataset == "ScanNet":
                        cmd += ["--cropborder", "12"]
                    subprocess.run(cmd, check=True)
        if self.args.prepare:
            raise SystemExit(0)
        os.makedirs(self.out + "/meshes", exist_ok=True)
        return seqs

    def run(self, cmd):
        if cmd.startswith("python demo.py "):
            cmd = cmd.replace("python demo.py ", "python demo.py" + self.flags + " ", 1)
        subprocess.run(cmd, shell=True, check=True)
