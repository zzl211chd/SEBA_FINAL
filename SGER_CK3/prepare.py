"""Cache dense ADE20K predictions on HI-SLAM2's BA lattice."""

from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'SEBA-SLAM'/'.predictor'))

import argparse, json, torch, cv2, numpy as np
from transformers import SegformerImageProcessor, SegformerForSemanticSegmentation


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--imagedir", type=Path, required=True)
    p.add_argument("--model", required=True)
    p.add_argument("--cropborder", type=int, default=0)
    p.add_argument("--start", type=int, default=0)
    p.add_argument("--length", type=int, default=100000)
    p.add_argument("--device", default="cuda")
    a = p.parse_args()
    root = (
        Path(__file__).resolve().parent
        / "cache"
        / a.imagedir.parent.name
        / str(a.start)
    )
    files = sorted(a.imagedir.iterdir())[a.start : a.start + a.length]
    if not files:
        raise ValueError("No RGB frames")
    proc = SegformerImageProcessor.from_pretrained(a.model, local_files_only=True)
    net = (
        SegformerForSemanticSegmentation.from_pretrained(a.model, local_files_only=True)
        .to(a.device)
        .eval()
    )
    root.mkdir(parents=True, exist_ok=False)
    c = a.cropborder
    with torch.no_grad():
        for t, f in enumerate(files):
            x = cv2.cvtColor(cv2.imread(str(f)), cv2.COLOR_BGR2RGB)
            if c:
                x = x[c:-c, c:-c]
            h, w = x.shape[:2]
            scale = np.sqrt(341 * 640 / (h * w))
            h, w = int(h * scale) // 8, int(w * scale) // 8
            x = cv2.resize(x, (8 * w, 8 * h))
            logits = net(**proc(images=x, return_tensors="pt").to(a.device)).logits
            conf, lab = (
                torch.nn.functional.interpolate(
                    logits, (h, w), mode="bilinear", align_corners=False
                )
                .softmax(1)
                .max(1)
            )
            np.savez(
                root / f"{t}.npz",
                lab=lab[0].byte().cpu().numpy(),
                conf=conf[0].cpu().numpy(),
            )
    (root / "meta.json").write_text(
        json.dumps(
            dict(
                model=a.model,
                source=str(a.imagedir.resolve()),
                crop=c,
                names=[p.name for p in files],
            )
        )
    )


if __name__ == "__main__":
    main()
