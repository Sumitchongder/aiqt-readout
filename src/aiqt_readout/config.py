"""YAML experiment configuration -> typed dataclasses."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .benchmark import BenchConfig, MethodSpec
from .datasets import DatasetConfig


@dataclass
class ExperimentConfig:
    name: str
    dataset: DatasetConfig
    bench: BenchConfig
    output_dir: str = "results"
    cache_dir: str = "data"
    notes: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def run_dir(self) -> Path:
        return Path(self.output_dir) / self.name


def load_config(path: str | Path, overrides: dict | None = None) -> ExperimentConfig:
    raw = yaml.safe_load(Path(path).read_text())
    if overrides:
        _deep_update(raw, overrides)
    ds = DatasetConfig(**raw["dataset"])
    b = dict(raw["bench"])
    b["methods"] = [MethodSpec(**m) for m in b.get("methods", [])]
    bench = BenchConfig(**b)
    return ExperimentConfig(
        name=raw["name"],
        dataset=ds,
        bench=bench,
        output_dir=raw.get("output_dir", "results"),
        cache_dir=raw.get("cache_dir", "data"),
        notes=raw.get("notes", ""),
        extra=raw.get("extra", {}),
    )


def _deep_update(base: dict, upd: dict) -> None:
    for k, v in upd.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _deep_update(base[k], v)
        else:
            base[k] = v


def parse_override(items: list[str]) -> dict:
    """``["bench.repeats=3", "dataset.counts.train=10"]`` -> nested dict."""
    out: dict = {}
    for it in items:
        key, _, val = it.partition("=")
        cur = out
        parts = key.split(".")
        for p in parts[:-1]:
            cur = cur.setdefault(p, {})
        cur[parts[-1]] = yaml.safe_load(val)
    return out
