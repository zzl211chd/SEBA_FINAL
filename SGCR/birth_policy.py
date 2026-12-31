"""Frozen V29 native Gaussian birth selection; no pose or loss changes.

Numerical core copied from frozen source 49c6de44da253ed70f2e3c8a5ac5026b5cdb97d5.
No dataset-specific weights or future-frame access.
"""

from collections import Counter, OrderedDict
import json
import os
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import torch
import torch.nn.functional as F
from .semantic_store import OnlineSemanticStore


def project(xyz, view, pixel_offset=0.5):
    R = view.R.detach().to(xyz)
    T = view.T.detach().to(xyz)
    cam = xyz @ R.T + T
    z = cam[:, 2]
    u = cam[:, 0] / z.clamp_min(0.01) * float(view.fx) + float(view.cx) - pixel_offset
    v = cam[:, 1] / z.clamp_min(0.01) * float(view.fy) + float(view.cy) - pixel_offset
    (h, w) = (int(view.image_height), int(view.image_width))
    valid = (
        torch.isfinite(cam).all(1)
        & (z > 0.01)
        & (u >= 1)
        & (u < w - 2)
        & (v >= 1)
        & (v < h - 2)
    )
    ix = torch.nan_to_num(u).clamp(1, w - 2).round().long()
    iy = torch.nan_to_num(v).clamp(1, h - 2).round().long()
    return (ix, iy, z, valid)


def trusted_boundary(frame):
    seg = frame.segments
    known = (seg > 0) & (frame.confidence >= 0.65)
    edge = torch.zeros_like(known)
    dx = (seg[:, 1:] != seg[:, :-1]) & known[:, 1:] & known[:, :-1]
    dy = (seg[1:] != seg[:-1]) & known[1:] & known[:-1]
    edge[:, 1:] |= dx
    edge[:, :-1] |= dx
    edge[1:] |= dy
    edge[:-1] |= dy
    return F.max_pool2d(edge.float()[None, None], 7, 1, 3)[0, 0].bool() & known


def image_detail(rgb):
    gray = rgb.mean(0)
    dx = F.pad((gray[:, 1:] - gray[:, :-1]).abs()[None, None], (0, 1, 0, 0))[0, 0]
    dy = F.pad((gray[1:] - gray[:-1]).abs()[None, None], (0, 0, 0, 1))[0, 0]
    return F.avg_pool2d((dx + dy)[None, None], 5, 1, 2)[0, 0]


def region_weights(frame, detail):
    """Relative detail demand and inverse region-size weight, mass normalized.

    Unknown regions retain neutral raw weight. Local IDs only group pixels
    within one RGB observation; no cross-frame instance-ID comparisons.
    """
    seg = frame.segments
    known = (seg > 0) & (frame.confidence >= 0.65)
    out = torch.ones_like(detail)
    if not bool(known.any()):
        return (out, 0)
    ids = seg[known].long()
    n = int(ids.max()) + 1
    count = torch.bincount(ids, minlength=n).float()
    total = torch.bincount(ids, weights=detail[known], minlength=n)
    area = count / count.sum().clamp_min(1)
    avg = total / count.clamp_min(1)
    reference = detail[known].mean().clamp_min(0.005)
    raw = (
        (avg / reference).clamp(0.5, 3.0).sqrt() * (0.12 / area.clamp_min(0.005)).sqrt()
    ).clamp(0.65, 3.0)
    out[known] = raw[ids]
    out = out / out.mean().clamp_min(1e-06)
    return (out, int(known.sum()))


class SemanticFrames:

    def __init__(self, args):
        self.observation_count = 0
        self.geom_mode = False
        self.store = OnlineSemanticStore(
            args.mask_dir,
            args.imagedir,
            start=args.start,
            length=min(args.length, len(self._names(args.imagedir)) - args.start),
            cache_size=12,
            require_cache_complete=True,
            undistort=args.undistort,
            cropborder=args.cropborder,
        )
        self.events = Counter()
        self.region_cache = OrderedDict()
        self.output = Path(args.output)

    @staticmethod
    def _names(path):
        return sorted(Path(path).iterdir())

    def observe(self, t):
        self.observation_count += 1
        if self.store is not None:
            self.store.observe_frame(t)

    def frame(self, view, device):
        f = self.store.lookup(
            view.tstamp, (int(view.image_height), int(view.image_width)), device=device
        )
        if f is None:
            raise RuntimeError("Invalid or missing causal semantic prediction")
        return f

    @torch.no_grad()
    def maps(self, view, device):
        key = (int(view.tstamp), str(device))
        if key in self.region_cache:
            self.region_cache.move_to_end(key)
            return self.region_cache[key]
        f = self.frame(view, device)
        rgb = view.original_image.detach().to(device=device, dtype=torch.float32)
        detail = image_detail(rgb)
        boundary = trusted_boundary(f)
        (weight, known) = region_weights(f, detail)
        out = (f, detail, boundary, weight, known)
        self.region_cache[key] = out
        if len(self.region_cache) > 12:
            self.region_cache.popitem(last=False)
        return out
