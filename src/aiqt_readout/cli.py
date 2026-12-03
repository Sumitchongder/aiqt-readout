"""Command-line interface: ``aiqtr {data,bench,killtest,figures,report,all} CONFIG``."""

from __future__ import annotations

import argparse
import json
import logging
import math
import os
import platform
import socket
import subprocess
import sys
import time
from dataclasses import asdict

import numpy as np

from . import __version__
from .benchmark import _build, run_benchmark
from .config import ExperimentConfig, load_config, parse_override
from .datasets import load_or_build

log = logging.getLogger("aiqtr")


def _provenance() -> dict:
    def git(*a):
        try:
            return subprocess.check_output(["git", *a], stderr=subprocess.DEVNULL, text=True).strip()
        except Exception:
            return None

    import numpy
    import scipy
    import torch

    return {
        "aiqt_readout": __version__,
        "git_commit": git("rev-parse", "HEAD"),
        "git_dirty": bool(git("status", "--porcelain")),
        "python": sys.version.split()[0],
        "numpy": numpy.__version__,
        "scipy": scipy.__version__,
        "torch": torch.__version__,
        "host": socket.gethostname(),
        "platform": platform.platform(),
        "slurm_job_id": os.environ.get("SLURM_JOB_ID"),
        "time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
    }


def cmd_data(cfg: ExperimentConfig, args) -> dict:
    data = load_or_build(cfg.dataset, cfg.cache_dir, args.workers)
    for k, v in data.items():
        if not k.endswith("_params") and k != "param_names":
            log.info("%-12s %s", k, v.shape)
    return data


def cmd_bench(cfg: ExperimentConfig, args) -> dict:
    data = cmd_data(cfg, args)
    run = cfg.run_dir
    run.mkdir(parents=True, exist_ok=True)
    (run / "provenance.json").write_text(json.dumps({**_provenance(), "config": asdict(cfg.dataset)}, indent=2))
    res = run_benchmark(data, list(cfg.dataset.grid_qubits), cfg.bench, run)
    return res


def cmd_killtest(cfg: ExperimentConfig, args) -> bool:
    res = json.loads((cfg.run_dir / "benchmark.json").read_text())
    k = res["kill_test"]
    lines = [
        f"# Kill test: {cfg.name}",
        "",
        f"Candidate: **{k['candidate']}**; baselines: {', '.join(cfg.bench.kill_baselines)}; pass bar: {k['threshold']}x fewer shots.",
        "",
        "| target error | candidate shots | best baseline shots | ratio |",
        "| --- | --- | --- | --- |",
    ]
    for eps, d in k["per_target"].items():
        lines.append(f"| {eps} | {_fmt(d['candidate_shots'])} | {_fmt(d['best_baseline_shots'])} | {d['ratio']:.2f} |")
    verdict = "PASS" if k["primary"]["pass"] else "FAIL"
    lines += ["", f"**Verdict at epsilon = {k['primary']['target']}: {verdict}** (ratio {k['primary']['ratio']:.2f})."]
    if not k["primary"]["pass"]:
        lines += ["", "Per the project plan: pivot to the benchmark paper (see docs/research_plan.md, section 'Pivot')."]
    text = "\n".join(lines) + "\n"
    (cfg.run_dir / "KILL_TEST.md").write_text(text)
    print(text)
    return bool(k["primary"]["pass"])


def cmd_report(cfg: ExperimentConfig, args) -> str:
    res = json.loads((cfg.run_dir / "benchmark.json").read_text())
    targets = cfg.bench.targets
    lines = [f"# Shots to reach target error: {cfg.name}", ""]
    for split in ("test", "test_extrap"):
        if split not in next(iter(res["shots_to_target"].values())):
            continue
        lines += [f"## {split}", "", "| method | " + " | ".join(f"eps={t}" for t in targets) + " |", "| --- |" + " --- |" * len(targets)]
        for lab, d in res["shots_to_target"].items():
            lines.append(f"| {lab} | " + " | ".join(_fmt(d[split][str(t)]) for t in targets) + " |")
        lines.append("")
    lines += _learned_table(cfg)
    text = "\n".join(lines)
    (cfg.run_dir / "REPORT.md").write_text(text)
    print(text)
    return text


def _learned_table(cfg: ExperimentConfig) -> list[str]:
    """Where did training land? Distance of each learned transform from the QFT and Hadamard points."""
    rows = []
    for spec in cfg.bench.methods:
        if spec.kind != "aiqt":
            continue
        for h in spec.hyper:
            f = cfg.run_dir / "params" / f"{spec.label}_M{h}.npz"
            if not f.exists():
                continue
            z = np.load(f)
            ps = [z[k] for k in sorted(z.files) if k.startswith("p") and k[1:].isdigit()]
            d_qft = d_had = 0.0
            for p in ps:
                if spec.tier == "global":
                    d_qft = max(d_qft, abs(p[0] - 2 * math.pi) / (2 * math.pi))
                    d_had = max(d_had, abs(p[0]) / (2 * math.pi))
                else:
                    k = len(p) if spec.tier != "pair_local" else int(round((-1 + math.sqrt(1 + 8 * len(p))) / 2)) * (int(round((-1 + math.sqrt(1 + 8 * len(p))) / 2)) - 1) // 2
                    loc = np.abs(p[k:]).max() if len(p) > k else 0.0
                    d_qft = max(d_qft, float(np.abs(p[:k] - 1).max()), float(loc))
                    d_had = max(d_had, float(np.abs(p[:k]).max()), float(loc))
            near = "QFT" if d_qft < 1e-3 else ("Hadamard" if d_had < 1e-3 else "other")
            rows.append(f"| {spec.label} | {h} | {d_qft:.3g} | {d_had:.3g} | {near} | {float(z['val_loss']):.3e} |")
    if not rows:
        return []
    return [
        "",
        "## Learned transforms",
        "",
        "Max deviation of the learned multipliers from the QFT point (all 1; global: theta/2pi = 1) and from the Hadamard point (all 0).",
        "",
        "| method | M | dev. from QFT | dev. from Hadamard | lands at | val loss |",
        "| --- | --- | --- | --- | --- | --- |",
        *rows,
        "",
    ]


def cmd_figures(cfg: ExperimentConfig, args) -> None:
    from . import plotting

    plotting.all_figures(cfg.run_dir)
    # one reconstruction example (1D only)
    if len(cfg.dataset.grid_qubits) == 1:
        data = load_or_build(cfg.dataset, cfg.cache_dir, args.workers)
        res = json.loads((cfg.run_dir / "benchmark.json").read_text())
        shots = int(cfg.extra.get("example_shots", 10**4))
        f = data["test"][0]
        recon = {}
        for spec in cfg.bench.methods:
            curve = res["curves"][spec.label]["test"]
            i = int(np.argmin(np.abs(np.log(np.array(curve["shots"], float)) - math.log(shots))))
            m = _build(spec, curve["hyper"][i], list(cfg.dataset.grid_qubits), data, cfg.run_dir / "params")
            recon[spec.label] = m.readout(f, shots, np.random.default_rng(0)).f_hat
        plotting.reconstructions(f, recon, cfg.run_dir / "figures" / "reconstruction_example", shots, cfg.bench.kill_candidate)
    for p in sorted((cfg.run_dir / "figures").glob("*.pdf")):
        print(p)


def _fmt(x) -> str:
    if isinstance(x, str) or x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "not reached"
    return f"{x:.3g}"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="aiqtr", description=__doc__)
    p.add_argument("command", choices=["data", "bench", "killtest", "figures", "report", "all"])
    p.add_argument("config")
    p.add_argument("--set", nargs="*", default=[], help="overrides, e.g. bench.repeats=3")
    p.add_argument("--workers", type=int, default=None)
    p.add_argument("-v", "--verbose", action="store_true")
    args = p.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    cfg = load_config(args.config, parse_override(args.set))
    torch_threads = int(os.environ.get("OMP_NUM_THREADS", "0") or 0)
    if torch_threads:
        import torch

        torch.set_num_threads(torch_threads)
    if args.command == "data":
        cmd_data(cfg, args)
    elif args.command == "bench":
        cmd_bench(cfg, args)
    elif args.command == "killtest":
        cmd_killtest(cfg, args)
    elif args.command == "figures":
        cmd_figures(cfg, args)
    elif args.command == "report":
        cmd_report(cfg, args)
    else:
        cmd_bench(cfg, args)
        cmd_report(cfg, args)
        cmd_killtest(cfg, args)
        cmd_figures(cfg, args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
