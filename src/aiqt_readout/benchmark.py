"""Shot-budget benchmarks and the week-5 kill test.

Protocol (fixed before any result is looked at)
-----------------------------------------------
1. For every method and every hyper-parameter value ``h`` (block size ``M``
   per dimension, or number of POD modes), build the readout; AIQT-R is
   trained on the ``train`` split only.
2. For every total shot budget ``S`` the hyper-parameter is chosen on the
   ``val`` split (lowest mean error); no test data is used for any choice.
3. The chosen configuration is evaluated on ``test`` (and ``test_extrap``)
   with fresh random seeds: ``repeats`` independent readouts per snapshot.
4. ``shots_to_target(eps)`` interpolates the monotone envelope of the mean
   test error in log-log space.
5. Kill test: ``ratio = min_baseline S(eps) / S_candidate(eps)``. Pass iff
   ``ratio >= kill_threshold`` at ``primary_target``.
"""

from __future__ import annotations

import json
import logging
import math
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from .readout import FSR, PODR, RSR, AIQTReadout, ReadoutMethod, relative_l2
from .train import TrainConfig, train_aiqt

log = logging.getLogger(__name__)


@dataclass
class MethodSpec:
    label: str
    kind: str  # rsr | fsr | aiqt | podr
    estimator: str = "difference"
    tier: str = "pair"
    reconstruction: str | None = None  # FSR only: "paper" (Eq. 4) | "lstsq"
    extend: bool | str = False  # False/"none", True/"even" (FSR), "mirror" (DCT-II); FSR uses "even" unless "mirror"
    hyper: list[int] = field(default_factory=lambda: [4, 8, 16, 32])
    train: dict = field(default_factory=dict)


@dataclass
class BenchConfig:
    shots: list[int] = field(default_factory=lambda: [10**k for k in range(2, 8)])
    repeats: int = 10
    targets: list[float] = field(default_factory=lambda: [0.05, 0.02, 0.01])
    primary_target: float = 0.02
    kill_threshold: float = 1.5
    kill_candidate: str = "AIQT-R"
    kill_baselines: list[str] = field(default_factory=lambda: ["FSR-paper", "FSR-diff"])
    methods: list[MethodSpec] = field(default_factory=list)
    seed: int = 1234


def _build(spec: MethodSpec, h: int, dims: list[int], data: dict, param_dir: Path) -> ReadoutMethod:
    m_keep = [h] * len(dims)
    if spec.kind == "rsr":
        return RSR()
    if spec.kind == "fsr":
        ext = "mirror" if spec.extend == "mirror" else "even"
        return FSR(dims, m_keep, spec.estimator, reconstruction=spec.reconstruction, extension=ext)
    if spec.kind == "podr":
        return PODR(h).fit(data["train"])
    if spec.kind == "aiqt":
        f = param_dir / f"{spec.label}_M{h}.npz"
        if f.exists():
            z = np.load(f)
            params = [z[f"p{i}"] for i in range(len(dims))]
        else:
            tc = TrainConfig(tier=spec.tier, extend=spec.extend, **spec.train)
            res = train_aiqt(data["train"], data["val"], dims, m_keep, tc)
            params = res.params
            f.parent.mkdir(parents=True, exist_ok=True)
            np.savez(
                f,
                **{f"p{i}": p for i, p in enumerate(params)},
                train_loss=res.train_loss,
                val_loss=res.val_loss,
                restart_val=np.array(res.restart_val),
                history=np.array(res.history),
                seconds=res.seconds,
            )
            log.info("trained %s M=%d: val %.3e (%.1fs)", spec.label, h, res.val_loss, res.seconds)
        return AIQTReadout(dims, m_keep, spec.tier, params, spec.extend, spec.estimator)
    raise ValueError(f"unknown method kind {spec.kind!r}")


def _mean_error(method: ReadoutMethod, xs: np.ndarray, shots: int, repeats: int, seed: tuple) -> tuple[float, float, float]:
    errs = []
    for i, f in enumerate(xs):
        for r in range(repeats):
            rng = np.random.default_rng([*seed, i, r])
            errs.append(relative_l2(f, method.readout(f, shots, rng).f_hat))
    e = np.asarray(errs)
    return float(e.mean()), float(e.std(ddof=1) / math.sqrt(len(e))) if len(e) > 1 else 0.0, float(np.median(e))


def shots_to_target(shots: list[int], err: list[float], eps: float) -> float:
    """Smallest shot budget whose (monotone-envelope) mean error is <= eps."""
    s = np.asarray(shots, float)
    e = np.minimum.accumulate(np.asarray(err, float))
    if e[0] <= eps:
        return float(s[0])
    for i in range(1, len(s)):
        if e[i] <= eps:
            x0, x1 = math.log(s[i - 1]), math.log(s[i])
            y0, y1 = math.log(e[i - 1]), math.log(e[i])
            if y1 == y0:
                return float(s[i])
            return float(math.exp(x0 + (math.log(eps) - y0) * (x1 - x0) / (y1 - y0)))
    return math.inf


def run_benchmark(data: dict, dims: list[int], cfg: BenchConfig, outdir: str | Path) -> dict:
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    rows, curves, trunc = [], {}, {}
    splits = [s for s in ("test", "test_extrap") if s in data]
    for mi, spec in enumerate(cfg.methods):
        built = {h: _build(spec, h, dims, data, out / "params") for h in spec.hyper}
        trunc[spec.label] = {
            str(h): {s: float(np.mean([m.truncation_error(f) for f in data[s]])) for s in splits}
            for h, m in built.items()
            if hasattr(m, "truncation_error")
        }
        curves[spec.label] = {s: {"shots": [], "mean": [], "sem": [], "median": [], "hyper": []} for s in splits}
        for si, shots in enumerate(cfg.shots):
            val = {h: _mean_error(m, data["val"], shots, max(1, cfg.repeats // 2), (cfg.seed, mi, si, 0))[0] for h, m in built.items()}
            h_best = min(val, key=val.get)
            for k, split in enumerate(splits):
                mean, sem, med = _mean_error(built[h_best], data[split], shots, cfg.repeats, (cfg.seed, mi, si, 1 + k))
                c = curves[spec.label][split]
                for key, v in zip(("shots", "mean", "sem", "median", "hyper"), (shots, mean, sem, med, h_best)):
                    c[key].append(v)
                pred = None
                if hasattr(built[h_best], "predicted_error") and built[h_best].estimator == "difference":
                    pred = float(np.mean([built[h_best].predicted_error(f, shots) for f in data[split]]))
                rows.append(dict(method=spec.label, split=split, shots=shots, hyper=h_best, mean=mean, sem=sem, median=med, predicted=pred))
            log.info("%-18s S=%.0e h*=%-3d test err %.3e", spec.label, shots, h_best, curves[spec.label]["test"]["mean"][-1])

    s2t = {
        lab: {split: {str(eps): shots_to_target(c[split]["shots"], c[split]["mean"], eps) for eps in cfg.targets} for split in splits}
        for lab, c in curves.items()
    }
    kill = kill_test(s2t, cfg)
    result = dict(
        config=asdict(cfg),
        dims=dims,
        curves=curves,
        truncation=trunc,
        shots_to_target=s2t,
        kill_test=kill,
        seconds=time.time() - t0,
    )
    (out / "benchmark.json").write_text(json.dumps(result, indent=2, default=_json_default))
    _write_csv(rows, out / "benchmark.csv")
    log.info("kill test: %s", json.dumps(kill["primary"], default=_json_default))
    return result


def kill_test(s2t: dict, cfg: BenchConfig) -> dict:
    """Ratio of the best baseline's shots to the candidate's shots for each target."""
    out = {"threshold": cfg.kill_threshold, "candidate": cfg.kill_candidate, "per_target": {}}
    cand = s2t.get(cfg.kill_candidate, {}).get("test", {})
    for eps in cfg.targets:
        base = [s2t[b]["test"][str(eps)] for b in cfg.kill_baselines if b in s2t]
        best_base = min(base) if base else math.inf
        c = cand.get(str(eps), math.inf)
        ratio = (best_base / c) if (c and math.isfinite(c)) else 0.0
        out["per_target"][str(eps)] = {"candidate_shots": c, "best_baseline_shots": best_base, "ratio": ratio}
    p = out["per_target"].get(str(cfg.primary_target), {"ratio": 0.0})
    out["primary"] = {"target": cfg.primary_target, **p, "pass": bool(p["ratio"] >= cfg.kill_threshold)}
    return out


def _write_csv(rows: list[dict], path: Path) -> None:
    if not rows:
        return
    keys = list(rows[0])
    lines = [",".join(keys)] + [",".join("" if r[k] is None else str(r[k]) for k in keys) for r in rows]
    path.write_text("\n".join(lines) + "\n")


def _json_default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, float) and math.isinf(o):
        return "inf"
    raise TypeError(type(o))
