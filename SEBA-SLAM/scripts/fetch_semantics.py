"""Download only the pinned RGB predictors, outside the baseline tree."""

from pathlib import Path
import argparse, hashlib, urllib.request

p = argparse.ArgumentParser()
p.add_argument("--scer", action="store_true")
p.add_argument("--sger-ck3", action="store_true")
p.add_argument("--sger", action="store_true")
p.add_argument("--sgcr", action="store_true")
args = p.parse_args()
if not (args.sger_ck3 or args.sger or args.scer or args.sgcr):
    p.error("Specify --sger-ck3, --scer, --sger or --sgcr")
for enabled, module, name, revision, checks in [
    (
        args.scer,
        "SCER",
        "segformer-b0-ade20k",
        "nvidia/segformer-b0-finetuned-ade-512-512/resolve/489d5cd81a0b59fab9b7ea758d3548ebe99677da",
        [
            "209caa9091e4632f7c8883c11170cd08ad29af68b23c09590aa4a5befb1a2a7f",
            "8039d1d210abaa7117ad78e58cdfd6141a2ec72c03dae891b3cd76737e422c6c",
            "6ae39addd01de6b1b8bde2cf677d43a5cd733424b8d186de3f95d1c51fee23f9",
        ],
    ),
    (
        args.sger_ck3,
        "SGER_CK3",
        "segformer-b0-ade20k",
        "nvidia/segformer-b0-finetuned-ade-512-512/resolve/489d5cd81a0b59fab9b7ea758d3548ebe99677da",
        [
            "209caa9091e4632f7c8883c11170cd08ad29af68b23c09590aa4a5befb1a2a7f",
            "8039d1d210abaa7117ad78e58cdfd6141a2ec72c03dae891b3cd76737e422c6c",
            "6ae39addd01de6b1b8bde2cf677d43a5cd733424b8d186de3f95d1c51fee23f9",
        ],
    ),
    (
        args.sger,
        "SGER",
        "segformer-b0-ade20k",
        "nvidia/segformer-b0-finetuned-ade-512-512/resolve/489d5cd81a0b59fab9b7ea758d3548ebe99677da",
        [
            "209caa9091e4632f7c8883c11170cd08ad29af68b23c09590aa4a5befb1a2a7f",
            "8039d1d210abaa7117ad78e58cdfd6141a2ec72c03dae891b3cd76737e422c6c",
            "6ae39addd01de6b1b8bde2cf677d43a5cd733424b8d186de3f95d1c51fee23f9",
        ],
    ),
    (
        args.sgcr,
        "SGCR",
        "mask2former-swin-base-coco-panoptic",
        "facebook/mask2former-swin-base-coco-panoptic/resolve/8351ef9576a965d65196da91a5015dcaf6c6b5d2",
        [
            "9c1ead3fd1060fbbf30a48b05b0f5b3abd2aed615e99351bc4c6a4a8d9cc1ce0",
            "c25764d27c09d4cd2dcb0100f54221c00c7169446425cc70b2b40481157c3e5c",
            "a80a6dde34d8a4bc6a46c0cba2f1f2439975007750abd8df8141e11831fa54f7",
        ],
    ),
]:
    if not enabled:
        continue
    root = Path(__file__).resolve().parents[2] / module / "models" / name
    root.mkdir(parents=True, exist_ok=True)
    for file, expected in zip(
        ["config.json", "preprocessor_config.json", "model.safetensors"], checks
    ):
        dest = root / file
        tmp = dest if dest.exists() else root / (file + ".part")
        if tmp != dest:
            urllib.request.urlretrieve(f"https://huggingface.co/{revision}/{file}", tmp)
        digest = hashlib.sha256()
        with tmp.open("rb") as stream:
            for piece in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(piece)
        if digest.hexdigest() != expected:
            raise ValueError(f"SHA256 mismatch: {tmp}")
        if tmp != dest:
            tmp.rename(dest)
        print("Verified", dest)
