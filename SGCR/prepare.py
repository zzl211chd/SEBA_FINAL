#!/usr/bin/env python3
"""Generate panoptic predictions for SGCR from the SAME RGB stream used by demo.py.

No semantic ground truth or SLAM output is used. The 0-based frame index follows
sorted(os.listdir(imagedir))[start:start+length], matching demo.mono_stream().
Run once, before HI-SLAM2 mapping, in a separate process.
"""
import argparse
import json
import os
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'SEBA-SLAM'/'.predictor'))


import numpy as np
from PIL import Image
import torch


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--imagedir", required=True, help="RGB images passed to demo.py"
    )
    parser.add_argument(
        "--output",
        required=False,
        help="New output directory outside the source RGB data",
    )
    parser.add_argument("--start", type=int, default=0, help="Same --start as demo.py")
    parser.add_argument(
        "--length", type=int, default=100000, help="Same --length as demo.py"
    )
    parser.add_argument(
        "--max_frames",
        type=int,
        default=0,
        help="0 means all; otherwise smoke test count",
    )
    parser.add_argument(
        "--model",
        required=True,
        help="Pretrained RGB panoptic prediction checkpoint",
    )
    parser.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    parser.add_argument("--threshold", type=float, default=0.5)
    args = parser.parse_args()
    if args.start < 0 or args.length <= 0 or args.max_frames < 0:
        parser.error("start must be >= 0, length > 0, max_frames >= 0")
    if not (0 < args.threshold < 1):
        parser.error("threshold must be between 0 and 1")

    root = Path(__file__).resolve().parent
    args.output = args.output or str(
        root / "cache" / Path(args.imagedir).parent.name / str(args.start)
    )
    resolved_output = Path(args.output).resolve()
    if root / "cache" not in resolved_output.parents:
        parser.error("output must be inside this version cache directory")

    # Validate the input BEFORE importing a network or downloading weights.
    # The README example may not match a user's actual Replica layout.
    source = Path(args.imagedir)
    if not source.is_dir():
        parser.error(
            f"RGB input directory does not exist: {source}. "
            "Use the exact --imagedir of your successful HI-SLAM2 baseline. "
            "To locate it: find -L data -maxdepth 5 -type d "
            "\\( -name colors -o -name rgb -o -name images \\) -print"
        )
    names = sorted(os.listdir(source))
    if not all(
        (source / name).is_file()
        and Path(name).suffix.lower() in (".jpg", ".jpeg", ".png")
        for name in names
    ):
        parser.error("RGB directory must contain only images")
    images = names[args.start : args.start + args.length]
    if args.max_frames:
        images = images[: args.max_frames]
    if not images:
        parser.error(f"No frames selected from {source}; check --start and --length.")

    # Lazy import: the predictor may run in a separate Python environment.
    try:
        from transformers import AutoImageProcessor, Mask2FormerForUniversalSegmentation
    except ModuleNotFoundError as exc:
        if exc.name == "transformers":
            parser.error(
                "transformers not available in this Python environment. "
                "Activate a predictor environment containing transformers "
                "before generating masks."
            )
        raise

    processor = AutoImageProcessor.from_pretrained(args.model, local_files_only=True)
    model = (
        Mask2FormerForUniversalSegmentation.from_pretrained(
            args.model, local_files_only=True
        )
        .to(args.device)
        .eval()
    )

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)

    metadata = {
        "model": args.model,
        "threshold": args.threshold,
        "source": str(Path(args.imagedir).resolve()),
        "start": args.start,
        "length": len(images),
        "rgb_names": images,
        "note": "Prediction cache from RGB, not dataset ground truth. Frame IDs are local to selected stream.",
    }
    (output / "v7_metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )

    for frame_id, name in enumerate(images):
        dest = output / f"{frame_id:06d}.npz"
        if dest.is_file():
            print(f"[SKIP] {dest.name}", flush=True)
            continue
        with Image.open(Path(args.imagedir) / name) as im:
            rgb = im.convert("RGB")
        inputs = processor(images=rgb, return_tensors="pt")
        inputs = {key: val.to(args.device) for key, val in inputs.items()}
        with torch.inference_mode():
            outputs = model(**inputs)
        pred = processor.post_process_panoptic_segmentation(
            outputs,
            threshold=args.threshold,
            target_sizes=[(rgb.height, rgb.width)],
        )[0]
        ids = pred["segmentation"].cpu().numpy().astype(np.int32)
        if np.any(ids < 0):
            ids = np.maximum(ids, 0)
        # Zero is reserved for no/uncertain prediction. IDs are frame-local.
        scores = np.zeros(int(ids.max()) + 1, dtype=np.float32)
        categories = np.full(int(ids.max()) + 1, -1, dtype=np.int32)
        for info in pred.get("segments_info", []):
            segment_id = int(info["id"])
            if 0 < segment_id < len(scores):
                scores[segment_id] = float(info.get("score", 0))
                categories[segment_id] = int(info.get("label_id", -1))
        tmp = output / f"{frame_id:06d}.partial.npz"
        np.savez_compressed(
            tmp,
            segment_ids=ids,
            segment_scores=scores,
            category_ids=categories,
        )
        tmp.replace(dest)
        print(
            f"[{frame_id + 1}/{len(images)}] {name}: {len(pred.get('segments_info', []))} segments",
            flush=True,
        )

    print("Prediction cache ready:", output)
    print("Do not enable SGCR until all requested frames are cached.")


if __name__ == "__main__":
    main()
