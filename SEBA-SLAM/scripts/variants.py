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
        trajectory.add_argument("--sger-ck3", action="store_true")
        trajectory.add_argument("--sger", action="store_true")
        trajectory.add_argument("--scer", action="store_true")
        p.add_argument("--sgcr", action="store_true")
        p.add_argument("--seed", type=int)
        p.add_argument("--scene", action="append", help="Exact folder name, repeatable")
        p.add_argument(
            "--prepare", action="store_true", help="Prepare semantic caches only"
        )
        a = self.args = p.parse_args()
        if a.prepare and not (a.sger_ck3 or a.sger or a.scer or a.sgcr):
            p.error(
                "Select --sger-ck3, --sger or --scer, optionally with --sgcr, or --sgcr alone"
            )
        if a.seed is not None and not 0 <= a.seed < 2**31:
            p.error("Seed out of range")
        self.dataset = dataset
        self.edge = (
            "SGER_CK3"
            if a.sger_ck3
            else "SCER"
            if a.scer
            else "SGER"
            if a.sger
            else None
        )
        mode = self.edge or ("SGCR" if a.sgcr else "baseline")
        if self.edge and a.sgcr:
            mode = "SEBA_" + self.edge
        self.mode = mode
        self.flags = " --" + self.edge.lower().replace("_", "-") if self.edge else ""
        if a.sgcr:
            self.flags += " --sgcr"
        seed = "seed"
        if a.seed is not None:
            seed += f"_{a.seed}"
            self.flags += f" --seed {a.seed}"
        self.out = f"outputs/{dataset}/{seed}/{mode}"

    def scenes(self, seqs):
        if self.dataset == "Replica" and Path("prepared/data/Replica").is_dir():
            seqs = [str(Path("prepared") / s) for s in seqs if Path(s).is_dir()]
        if self.dataset == "ScanNet" and Path("prepared/data/ScanNet").is_dir():
            seqs = [
                str(Path("prepared") / s) if s.startswith("data/ScanNet/") else s
                for s in seqs
            ]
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
            if self.dataset == "ScanNet":
                files = sorted(os.listdir(rgb))
                if not files or [int(Path(f).stem) for f in files] != list(
                    range(len(files))
                ):
                    raise SystemExit(
                        f"Unexpected ScanNet RGB order: {rgb}. Use scripts/prepare_scan.py --verify"
                    )
            if self.args.prepare:
                for module, enabled, model in [
                    ("SGER_CK3", self.args.sger_ck3, "segformer-b0-ade20k"),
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
                            if module in ("SGER", "SCER", "SGER_CK3")
                            else "v7_metadata.json"
                        )
                        names = sorted(os.listdir(rgb))
                        if not meta.is_file():
                            raise SystemExit(
                                f"Incomplete cache: {cache}. Move it aside and rerun --prepare."
                            )
                        info = json.loads(meta.read_text())
                        expected = {
                            f"{i}.npz"
                            if module in ("SGER", "SCER", "SGER_CK3")
                            else f"{i:06d}.npz"
                            for i in range(len(names))
                        }
                        if (
                            info["source"] != str(rgb.resolve())
                            or info.get("names", info.get("rgb_names")) != names
                            or not expected.issubset(os.listdir(cache))
                            or (
                                module in ("SGER", "SCER", "SGER_CK3")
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
                    if (
                        module in ("SGER", "SCER", "SGER_CK3")
                        and self.dataset == "ScanNet"
                    ):
                        cmd += ["--cropborder", "12"]
                    subprocess.run(cmd, check=True)
        if self.args.prepare:
            raise SystemExit(0)
        os.makedirs(self.out + "/meshes", exist_ok=True)
        return seqs

    def run(self, cmd):
        if cmd.startswith("python demo.py "):
            cmd = cmd.replace("python demo.py ", "python demo.py" + self.flags + " ", 1)
        if self.dataset == "Replica" and Path("prepared/data/Replica").is_dir():
            cmd = cmd.replace(
                " data/Replica/gt_mesh_culled/",
                " prepared/data/Replica/gt_mesh_culled/",
            )
        if "SEBA_RECORD" in os.environ:
            import sys

            sys.path.insert(0, str(Path.cwd()))
            from seba_audit import event

            label = (
                "demo"
                if cmd.startswith("python demo")
                else "evo"
                if cmd.startswith("evo_")
                else "tsdf"
                if "tsdf_integrate.py" in cmd
                else "recon"
                if "eval_recon.py" in cmd
                else "unzip"
            )
            event(label, cmd=cmd)
            subprocess.run(cmd, shell=True, check=True)
            event(label + "_done")
        else:
            subprocess.run(cmd, shell=True, check=True)
