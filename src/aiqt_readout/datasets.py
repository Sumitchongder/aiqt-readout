"""Parametric snapshot datasets with train / validation / test splits.

Splits are in *parameter space*: ``test`` interpolates inside the training
ranges; ``test_extrap`` (optional) samples a held-out parameter range, which
is the realistic CAE use-case of re-running an analysis at new conditions.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from . import pde

log = logging.getLogger(__name__)

SPLITS = ("train", "val", "test", "test_extrap")


@dataclass
class DatasetConfig:
    pde: str = "burgers_1d"  # burgers_1d | advection_diffusion_1d | cavity_2d | external
    grid_qubits: list[int] = field(default_factory=lambda: [8])  # per dimension
    counts: dict = field(default_factory=lambda: {"train": 60, "val": 20, "test": 30, "test_extrap": 20})
    ranges: dict = field(default_factory=dict)  # name -> [lo, hi, "log"|"lin"]
    extrap_ranges: dict = field(default_factory=dict)  # overrides for test_extrap
    fixed: dict = field(default_factory=dict)  # fixed solver kwargs
    external_path: str | None = None
    seed: int = 0

    def key(self) -> str:
        blob = json.dumps(asdict(self), sort_keys=True).encode()
        return hashlib.sha1(blob).hexdigest()[:10]


def _sample(ranges: dict, rng: np.random.Generator) -> dict:
    out = {}
    for name, (lo, hi, scale) in ranges.items():
        out[name] = float(10 ** rng.uniform(np.log10(lo), np.log10(hi))) if scale == "log" else float(rng.uniform(lo, hi))
    return out


def _solve(args) -> np.ndarray:
    kind, dims, params, fixed = args
    if kind == "burgers_1d":
        return pde.burgers_1d(2 ** dims[0], **params, **fixed)
    if kind == "advection_diffusion_1d":
        return pde.advection_diffusion_1d(2 ** dims[0], **params, **fixed)
    if kind == "cavity_2d":
        if dims[0] != dims[1]:
            raise ValueError("cavity generator needs a square grid")
        res = pde.lid_driven_cavity_2d(2 ** dims[0], **params, **fixed)
        return res.ux
    raise ValueError(f"unknown pde {kind!r}")


def build_dataset(cfg: DatasetConfig, workers: int | None = None) -> dict[str, np.ndarray]:
    """Generate all splits. Returns ``{split: snapshots, split + '_params': array}``."""
    rng = np.random.default_rng(cfg.seed)
    if cfg.pde == "external":
        x = pde.load_external(cfg.external_path)
        idx = rng.permutation(len(x))
        out, start = {}, 0
        for s in SPLITS:
            k = cfg.counts.get(s, 0)
            out[s] = x[idx[start : start + k]]
            out[s + "_params"] = idx[start : start + k].astype(float)[:, None]
            start += k
        return out
    jobs, owner = [], []
    for split in SPLITS:
        ranges = dict(cfg.ranges)
        if split == "test_extrap":
            if not cfg.extrap_ranges:
                continue
            ranges.update(cfg.extrap_ranges)
        for _ in range(cfg.counts.get(split, 0)):
            p = _sample(ranges, rng)
            jobs.append((cfg.pde, cfg.grid_qubits, p, cfg.fixed))
            owner.append((split, p))
    workers = workers or int(os.environ.get("SLURM_CPUS_PER_TASK", os.cpu_count() or 1))
    log.info("solving %d snapshots on %d workers", len(jobs), workers)
    if workers > 1:
        with ProcessPoolExecutor(workers) as ex:
            sols = list(ex.map(_solve, jobs, chunksize=1))
    else:
        sols = [_solve(j) for j in jobs]
    out: dict[str, np.ndarray] = {}
    names = sorted(cfg.ranges)
    for split in SPLITS:
        sel = [i for i, (s, _) in enumerate(owner) if s == split]
        if not sel:
            continue
        out[split] = np.stack([sols[i] for i in sel])
        out[split + "_params"] = np.array([[owner[i][1][k] for k in names] for i in sel])
    out["param_names"] = np.array(names)
    return out


def load_or_build(cfg: DatasetConfig, cache_dir: str | Path, workers: int | None = None) -> dict[str, np.ndarray]:
    cache = Path(cache_dir) / f"{cfg.pde}_{cfg.key()}.npz"
    if cache.exists():
        log.info("loading cached dataset %s", cache)
        with np.load(cache, allow_pickle=False) as z:
            return {k: z[k] for k in z.files}
    data = build_dataset(cfg, workers)
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(cache, **data)
    (cache.with_suffix(".json")).write_text(json.dumps(asdict(cfg), indent=2))
    log.info("saved dataset %s", cache)
    return data
