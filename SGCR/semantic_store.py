"""Arrival-gated RGB panoptic predictions for V29."""

from __future__ import annotations

from collections import Counter, OrderedDict
from dataclasses import dataclass
import json
import os
from pathlib import Path

import numpy as np
import torch


@dataclass(frozen=True)
class SemanticFrame:
    timestamp: int
    categories: torch.Tensor
    confidence: torch.Tensor
    resolution: tuple[int, int]
    model_name: str
    original_segment_count: int
    segments: torch.Tensor | None = (
        None  # local to THIS frame; never compare across frames
    )


def integer_timestamp(value, name="timestamp"):
    if isinstance(value, torch.Tensor):
        if value.numel() != 1:
            raise TypeError(f"{name} must have exactly one value")
        value = value.detach().cpu().item()
    if isinstance(value, (bool, np.bool_)):
        raise TypeError(f"{name}: bool is not a timestamp")
    if isinstance(value, (int, np.integer)):
        t = int(value)
    elif (
        isinstance(value, (float, np.floating))
        and np.isfinite(value)
        and float(value).is_integer()
    ):
        t = int(value)
    else:
        raise TypeError(f"{name} must be integer-like, got {value!r}")
    if t < 0:
        raise ValueError(f"{name} must be nonnegative")
    return t


def spatial_size(size):
    if not isinstance(size, (list, tuple)) or len(size) != 2:
        raise ValueError("Explicit (height,width) required")
    h, w = size
    if (
        isinstance(h, bool)
        or isinstance(w, bool)
        or not isinstance(h, (int, np.integer))
        or not isinstance(w, (int, np.integer))
        or h < 1
        or w < 1
    ):
        raise ValueError(f"Invalid spatial size {size!r}")
    return (int(h), int(w))


def resize_category_nearest(categories, confidence, size):
    """Integer-index nearest resize; category IDs never rounded via floating point."""
    h2, w2 = spatial_size(size)
    if (
        categories.ndim != 2
        or confidence.ndim != 2
        or categories.shape != confidence.shape
        or not categories.numel()
    ):
        raise ValueError("Invalid category/confidence arrays")
    h1, w1 = categories.shape
    ys = (torch.arange(h2, device=categories.device) * h1 // h2).clamp(max=h1 - 1)
    xs = (torch.arange(w2, device=categories.device) * w1 // w2).clamp(max=w1 - 1)
    return (categories[ys[:, None], xs[None, :]], confidence[ys[:, None], xs[None, :]])


class OnlineSemanticStore:
    """Strict arrival gating; no future prediction CONTENT is ever opened.

    Constructing reads metadata and RGB filenames only. observe_frame MUST be
    called by the real frame-consuming main thread in Hi2.track, not by a
    process prefetching future frames. lookup always checks arrival first.
    """

    def __init__(
        self,
        mask_dir,
        rgb_dir,
        *,
        start=0,
        length=2000,
        cache_size=8,
        require_cache_complete=False,
        undistort=False,
        cropborder=0,
    ):
        self.mask_dir = Path(mask_dir)
        self.rgb_dir = Path(rgb_dir)
        self.start = integer_timestamp(start, "start")
        if isinstance(length, bool) or not isinstance(length, int) or length < 1:
            raise ValueError("length must be a positive integer")
        self.length = length
        if (
            isinstance(cache_size, bool)
            or not isinstance(cache_size, int)
            or cache_size < 1
        ):
            raise ValueError("cache_size must be positive")
        if undistort:
            raise ValueError("V29 undistort alignment is not validated")
        self.cropborder = integer_timestamp(cropborder, "cropborder")
        self.cache_size = cache_size
        if not self.rgb_dir.is_dir() or not self.mask_dir.is_dir():
            raise FileNotFoundError("Input RGB or predicted semantic cache not found")
        metadata_path = self.mask_dir / "v7_metadata.json"
        if not metadata_path.is_file():
            raise FileNotFoundError(f"Prediction metadata not found: {metadata_path}")
        self.metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if (
            Path(str(self.metadata.get("source", ""))).resolve()
            != self.rgb_dir.resolve()
            or self.metadata.get("start") != self.start
            or not isinstance(self.metadata.get("length"), int)
            or self.metadata["length"] < length
        ):
            raise ValueError("RGB prediction provenance/source/length mismatch")
        if (
            not isinstance(self.metadata.get("model"), str)
            or not self.metadata["model"]
        ):
            raise ValueError("Prediction model name missing")
        names = sorted(os.listdir(self.rgb_dir))
        self.rgb_names = tuple(names[self.start : self.start + length])
        if len(self.rgb_names) != length:
            raise ValueError(f"Only {len(self.rgb_names)} RGB frames available")
        if require_cache_complete:
            # Checking file existence does not read future frame mask CONTENT.
            missing = [
                i
                for i in range(length)
                if not (self.mask_dir / f"{i:06d}.npz").is_file()
            ]
            if missing:
                raise FileNotFoundError(
                    f"Missing prediction files, first {missing[:10]}"
                )
        self._observed = set()
        self._next_timestamp = 0
        self._cache = OrderedDict()
        self.events = Counter()

    @property
    def arrived_count(self):
        return self._next_timestamp

    def observe_frame(self, timestamp, *, source_name=None):
        """Record actual arrival; strictly sequential demo.py tstamp values."""
        t = integer_timestamp(timestamp)
        if t >= self.length or t != self._next_timestamp:
            self.events["rejected_arrival"] += 1
            raise ValueError(
                f"Out-of-order/future arrival {t}; expected {self._next_timestamp}"
            )
        if source_name is not None and Path(source_name).name != self.rgb_names[t]:
            self.events["source_mismatch"] += 1
            raise ValueError(f"Wrong source RGB name at frame {t}")
        self._observed.add(t)
        self._next_timestamp += 1
        self.events["arrived"] += 1

    def _load(self, t, size, device):
        from PIL import Image

        mask_file = self.mask_dir / f"{t:06d}.npz"
        if not mask_file.is_file():
            raise FileNotFoundError(mask_file)
        with np.load(mask_file, allow_pickle=False) as data:
            if not {"segment_ids", "segment_scores", "category_ids"} <= set(data.files):
                raise ValueError("Predicted mask missing required V7 fields")
            seg = np.asarray(data["segment_ids"])
            score = np.asarray(data["segment_scores"])
            cat = np.asarray(data["category_ids"])
        if (
            seg.ndim != 2
            or not seg.size
            or not np.issubdtype(seg.dtype, np.integer)
            or score.ndim != 1
            or cat.ndim != 1
            or len(score) != len(cat)
            or not len(cat)
            or not np.issubdtype(cat.dtype, np.integer)
            or not np.issubdtype(score.dtype, np.floating)
            or not np.isfinite(score).all()
            or (score < 0).any()
            or (score > 1).any()
            or int(seg.min()) < 0
            or int(seg.max()) >= len(cat)
        ):
            raise ValueError(f"Invalid prediction array: {mask_file}")
        with Image.open(self.rgb_dir / self.rgb_names[t]) as rgb:
            width, height = rgb.size
        if seg.shape != (height, width):
            raise ValueError("Raw RGB and predicted mask resolutions differ")
        # Native mono_stream crops raw RGB before resizing; apply the same crop
        # to raw predictions, with no change to the frozen no-crop path.
        b = self.cropborder
        if b:
            if 2 * b >= height or 2 * b >= width:
                raise ValueError("Crop exceeds raw image size")
            seg = seg[b:-b, b:-b]
        ids = torch.from_numpy(seg.astype(np.int64, copy=False))
        cats = torch.from_numpy(cat.astype(np.int64, copy=False))[ids]
        conf = torch.from_numpy(score.astype(np.float32, copy=False))[ids]
        known = (ids > 0) & (cats >= 0) & (conf > 0)
        cats = torch.where(known, cats, torch.full_like(cats, -1))
        conf = torch.where(known, conf, torch.zeros_like(conf))
        local_ids = torch.where(known, ids, torch.full_like(ids, -1))
        local_ids, _ = resize_category_nearest(local_ids, conf, size)
        cats, conf = resize_category_nearest(cats, conf, size)
        return SemanticFrame(
            t,
            cats.to(device),
            conf.to(device),
            size,
            self.metadata["model"],
            len(cat),
            local_ids.to(device),
        )

    def lookup(self, timestamp, output_size, device="cpu"):
        """Returns None if missing/invalid, but NEVER accesses unobserved frames."""
        t = integer_timestamp(timestamp)
        if t not in self._observed:
            self.events["rejected_future_lookup"] += 1
            raise PermissionError(f"Cannot read frame {t} before arrival")
        size = spatial_size(output_size)
        key = (t, size, str(device))
        if key in self._cache:
            self._cache.move_to_end(key)
            self.events["cache_hit"] += 1
            return self._cache[key]
        try:
            frame = self._load(t, size, device)
        except (FileNotFoundError, OSError, ValueError, KeyError):
            self.events["invalid_or_missing_fallback"] += 1
            return None
        self._cache[key] = frame
        if len(self._cache) > self.cache_size:
            self._cache.popitem(last=False)
        self.events["loaded"] += 1
        return frame

    def audit(self):
        return {
            "module": "V29-causal-store",
            "cropborder": self.cropborder,
            "observation_count": len(self._observed),
            "next_expected_timestamp": self._next_timestamp,
            "cache_size": len(self._cache),
            "model": self.metadata["model"],
            "rgb_source": str(self.rgb_dir.resolve()),
            "events": dict(self.events),
            "note": "Causal guarantee holds only when observe_frame is called on actual Hi2.track arrival",
        }
