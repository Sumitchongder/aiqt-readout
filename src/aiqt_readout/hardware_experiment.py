"""Hardware study in one submission: every circuit in a single Runtime job, run back to back.

Experiments
-----------
A. Energy compaction: magnitude circuits for the QFT, the Hadamard transform and a
   learned AIQT; probability inside the readout block, ideal vs measured.
B. Estimators head to head: for several test snapshots, RSR and FSR with the mirror
   (DCT-II) extension, read out with the published sign rule ("paper"), the
   two-outcome estimator ("difference") and the hybrid estimator. Every shot is
   stored, so error-vs-shots curves come from subsampling one run; the same
   estimators applied to noiseless simulated draws give the ideal curves.
C. Resources: transpiled two-qubit-gate counts of the even (FSR) and mirror
   extensions on the target backend. Transpiled only, never executed.

Usage: ``python scripts/run_qpu.py --mode simulate`` (free, noisy fake backend) or
``python scripts/run_qpu.py --mode qpu [--backend ibm_fez]``. A submitted job can be
picked up again with ``--resume <job id>``.
"""

from __future__ import annotations

import json
import logging
import math
import platform
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np

from . import __version__
from .pde import burgers_1d, cell_average
from .readout import FSR, RSR, relative_l2, transformed_state
from .train import TrainConfig, train_aiqt
from .transforms import hadamard_params, qft_params

log = logging.getLogger(__name__)


@dataclass
class HWConfig:
    mode: str = "simulate"  # "simulate" | "qpu"
    backend: str | None = None  # None -> least busy (qpu mode)
    fake_backend: str = "FakeFez"  # simulate mode
    shots: int = 20_000  # per circuit (capped by the backend's maximum); 30 circuits x 20k fits an Open-plan job
    max_execution_time: int = 540  # seconds of QPU time the job may use (Open plan: 10 min per month)
    twirl_randomizations: int = 8  # fewer randomizations = smaller payload and less overhead
    seed: int = 2026
    compaction_qubits: list[int] = field(default_factory=lambda: [4, 5, 6, 7])
    compaction_block: int = 8
    readout_qubits: list[int] = field(default_factory=lambda: [2, 3])
    readout_block: int = 4
    n_snapshots: int = 3
    shot_grid: list[int] = field(default_factory=lambda: [1000, 3000, 10_000, 20_000])
    subsample_repeats: int = 50
    resource_qubits: list[int] = field(default_factory=lambda: [2, 3, 4])
    dynamical_decoupling: bool = True
    twirling: bool = True
    optimization_level: int = 3
    out_root: str = "results/qpu"


# ---------------------------------------------------------------------------
# data
# ---------------------------------------------------------------------------
def make_snapshots(seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """48 Burgers snapshots on a 512-cell grid: 36 train, 8 validation, 4 test."""
    rng = np.random.default_rng(seed)
    fine = np.array(
        [
            burgers_1d(512, rng.uniform(0.3, 0.7), nu=10 ** rng.uniform(math.log10(4e-3), -2), amplitude=rng.uniform(0.3, 0.6), n_fine=512)
            for _ in range(48)
        ]
    )
    return fine[:36], fine[36:44], fine[44:]


def at(n: int, arr: np.ndarray) -> np.ndarray:
    return cell_average(arr, 2**n)


# ---------------------------------------------------------------------------
# circuits
# ---------------------------------------------------------------------------
def build_items(cfg: HWConfig, train, val, test) -> tuple[list[dict], list[dict]]:
    """Return (executed items, resource-only items). Each item has 'qc' and metadata."""
    from qiskit import QuantumCircuit

    from .circuits import magnitude_circuit, prep_circuit, shift_circuit

    items: list[dict] = []
    for n in cfg.compaction_qubits:
        res = train_aiqt(
            at(n, train), at(n, val), [n], [cfg.compaction_block],
            TrainConfig(tier="pair", extend=False, steps=200, restarts=4, shots_ref=float(cfg.shots), seed=cfg.seed),
        )
        f = at(n, test[0])
        psi = f / np.linalg.norm(f)
        for name, p in (("QFT", qft_params(n, "pair")), ("Hadamard", hadamard_params(n, "pair")), ("AIQT (learned)", res.params[0])):
            items.append(dict(exp="A", n=n, m=cfg.compaction_block, transform=name, params=np.asarray(p).tolist(),
                              qc=magnitude_circuit(psi, "pair", p, False)))
    if cfg.n_snapshots > len(test):
        raise ValueError(f"n_snapshots <= {len(test)}")
    for n in cfg.readout_qubits:
        p = qft_params(n + 1, "global")
        for s in range(cfg.n_snapshots):
            f = at(n, test[s])
            psi = f / np.linalg.norm(f)
            rsr = QuantumCircuit(n)
            rsr.compose(prep_circuit(psi), inplace=True)
            rsr.measure_all()
            base = dict(exp="B", n=n, m=cfg.readout_block, snapshot=s)
            items.append({**base, "circuit": "rsr", "qc": rsr})
            items.append({**base, "circuit": "magnitude", "qc": magnitude_circuit(psi, "global", p, "mirror")})
            items.append({**base, "circuit": "shift", "qc": shift_circuit(psi, "global", p, "mirror", cfg.readout_block)})
    resources = []
    for n in cfg.resource_qubits:
        f = at(n, test[0])
        psi = f / np.linalg.norm(f)
        p = qft_params(n + 1, "global")
        for ext in ("even", "mirror"):
            resources.append(dict(exp="C", n=n, extension=ext, circuit="magnitude", qc=magnitude_circuit(psi, "global", p, ext)))
            resources.append(dict(exp="C", n=n, extension=ext, circuit="shift", qc=shift_circuit(psi, "global", p, ext, min(cfg.readout_block, 2**n))))
    return items, resources


def _two_qubit(qc) -> int:
    return int(sum(v for k, v in qc.count_ops().items() if k in ("cz", "ecr", "cx", "rzz")))


# ---------------------------------------------------------------------------
# execution
# ---------------------------------------------------------------------------
def get_backend(cfg: HWConfig):
    if cfg.mode == "qpu":
        from qiskit_ibm_runtime import QiskitRuntimeService

        service = QiskitRuntimeService()
        backend = service.backend(cfg.backend) if cfg.backend else service.least_busy(operational=True, simulator=False)
        return backend, service
    from qiskit_ibm_runtime import fake_provider

    return getattr(fake_provider, cfg.fake_backend)(), None


def max_shots(backend, wanted: int) -> int:
    for getter in (lambda b: b.max_shots, lambda b: b.configuration().max_shots):
        try:
            v = getter(backend)
            if v:
                return int(min(wanted, v))
        except Exception:
            pass
    return wanted


def _bits_to_ints(bitstrings: list[str]) -> np.ndarray:
    return np.fromiter((int(b, 2) for b in bitstrings), dtype=np.int64, count=len(bitstrings))


def run(cfg: HWConfig, resume_job: str | None = None, out: Path | None = None) -> dict:
    """Build, transpile and submit everything as one job; analyse; save. Returns the summary."""
    from qiskit import qpy, transpile
    from qiskit_ibm_runtime import SamplerV2

    t0 = time.time()
    stamp = time.strftime("%Y%m%d-%H%M%S")
    out = Path(out or Path(cfg.out_root) / f"{stamp}_{cfg.mode}")
    out.mkdir(parents=True, exist_ok=True)
    (out / "config.json").write_text(json.dumps(asdict(cfg), indent=1))

    train, val, test = make_snapshots(cfg.seed)
    items, resources = build_items(cfg, train, val, test)
    backend, service = get_backend(cfg)
    shots = max_shots(backend, cfg.shots)
    log.info("backend %s, %d circuits x %d shots in one job", backend.name, len(items), shots)

    isa = transpile([it["qc"] for it in items], backend=backend, optimization_level=cfg.optimization_level, seed_transpiler=cfg.seed)
    isa_res = transpile([r["qc"] for r in resources], backend=backend, optimization_level=cfg.optimization_level, seed_transpiler=cfg.seed)
    with open(out / "isa_circuits.qpy", "wb") as fh:
        qpy.dump(isa, fh)
    meta = []
    for it, c in zip(items, isa):
        m = {k: v for k, v in it.items() if k != "qc"}
        m.update(two_qubit=_two_qubit(c), depth=c.depth())
        try:
            m["physical_qubits"] = list(c.layout.final_index_layout())
        except Exception:
            pass
        meta.append(m)
    res_rows = [dict(n=r["n"], extension=r["extension"], circuit=r["circuit"], two_qubit=_two_qubit(c), depth=c.depth()) for r, c in zip(resources, isa_res)]

    est = len(isa) * (shots * 4.0e-4 + 3.0) + 10.0
    log.info("estimated QPU time ~%.0f s (%d circuits x %d shots; conservative: 0.4 ms per shot + 3 s per circuit); cap %d s",
             est, len(isa), shots, cfg.max_execution_time)
    if cfg.mode == "qpu" and not resume_job and est > cfg.max_execution_time:
        raise SystemExit(
            f"Estimated {est:.0f} s exceeds the cap of {cfg.max_execution_time} s. Use fewer shots "
            f"(e.g. --shots {int(max(1000, (cfg.max_execution_time - 10) / len(isa) - 3) / 4.0e-4) // 1000 * 1000}) "
            "or raise --max-seconds if your plan allows longer jobs."
        )
    if resume_job:
        job = service.job(resume_job)
    else:
        sampler = SamplerV2(mode=backend)
        if cfg.mode == "qpu":
            sampler.options.max_execution_time = cfg.max_execution_time
            sampler.options.dynamical_decoupling.enable = cfg.dynamical_decoupling
            if cfg.dynamical_decoupling:
                sampler.options.dynamical_decoupling.sequence_type = "XpXm"
            sampler.options.twirling.enable_gates = cfg.twirling
            sampler.options.twirling.enable_measure = cfg.twirling
            if cfg.twirling:
                sampler.options.twirling.num_randomizations = cfg.twirl_randomizations
        job = sampler.run(isa, shots=shots)
    job_id = job.job_id()
    (out / "job.json").write_text(json.dumps(dict(job_id=job_id, backend=backend.name, shots=shots, submitted_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())), indent=1))
    log.info("job %s submitted; waiting for results (resume later with --resume %s)", job_id, job_id)
    try:
        result = job.result()
    except Exception as exc:
        (out / "job.json").write_text(json.dumps(dict(job_id=job_id, backend=backend.name, shots=shots, error=repr(exc)), indent=1))
        raise SystemExit(
            f"Job {job_id} did not complete: {exc}\nNothing was analysed. Check its status and usage on quantum.cloud.ibm.com; "
            "if it timed out, rerun with fewer --shots."
        ) from exc
    shot_arrays = {f"pub{i}": _bits_to_ints(r.data.meas.get_bitstrings()) for i, r in enumerate(result)}
    np.savez_compressed(out / "shots.npz", **shot_arrays)

    record = dict(job_id=job_id, backend=backend.name, mode=cfg.mode, shots=shots, circuits=meta, resources=res_rows,
                  versions=_versions(), time_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    try:
        record["usage"] = job.usage()
    except Exception as exc:  # local mode has no usage
        record["usage"] = repr(exc)
    try:
        props = backend.properties()
        record["calibration_time"] = str(props.last_update_date)
        (out / "backend_properties.json").write_text(json.dumps(props.to_dict(), default=str))
    except Exception as exc:
        record["calibration_time"] = repr(exc)
    (out / "raw.json").write_text(json.dumps(record, indent=1, default=str))

    summary = analyse(cfg, items, meta, shot_arrays, test, shots, out)
    summary.update(out=str(out), job_id=job_id, backend=backend.name, mode=cfg.mode, shots=shots, resources=res_rows, seconds=time.time() - t0,
                   calibration_time=record["calibration_time"], usage=record["usage"])
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    write_report(summary, out)
    log.info("done in %.0f s -> %s", time.time() - t0, out)
    return summary


def _versions() -> dict:
    import qiskit
    import qiskit_ibm_runtime

    return dict(aiqt_readout=__version__, qiskit=qiskit.__version__, qiskit_ibm_runtime=qiskit_ibm_runtime.__version__, python=platform.python_version())


# ---------------------------------------------------------------------------
# analysis
# ---------------------------------------------------------------------------
def _est(name: str, cm: np.ndarray | None, cs: np.ndarray | None, m: int, nd: int) -> np.ndarray:
    """Block-coefficient estimate from counts. cm: magnitude counts (2**nd), cs: shift counts (2**(nd+1))."""
    if name in ("paper", "hybrid"):
        d = np.sqrt(cm[:m] / cm.sum())
    if name in ("difference", "hybrid", "paper"):
        s = cs.sum()
        p0, p1 = cs[:m] / s, cs[2**nd : 2**nd + m] / s
    if name == "difference":
        return math.sqrt(m) * (p0 - p1)
    if name == "hybrid":
        return np.where(p0 - p1 >= 0, 1.0, -1.0) * d
    if name == "paper":
        e = np.sqrt(p0)
        g = 2 * e - d - 1 / math.sqrt(m)
        delta = 2.0 / math.sqrt(max(int(cs[:m].sum()), 1))
        return np.where(g + delta > 0, 1.0, -1.0) * d
    raise ValueError(name)


def analyse(cfg: HWConfig, items, meta, shot_arrays, test, shots, out: Path) -> dict:
    rng = np.random.default_rng(cfg.seed + 1)
    # ---- A: compaction
    rows_a = []
    for i, (it, mt) in enumerate(zip(items, meta)):
        if it["exp"] != "A":
            continue
        n, m = it["n"], it["m"]
        f = at(n, test[0])
        ideal = np.abs(transformed_state(f, [n], "pair", np.array(it["params"]), False)) ** 2
        meas = np.bincount(shot_arrays[f"pub{i}"], minlength=2**n) / len(shot_arrays[f"pub{i}"])
        tvd = 0.5 * np.abs(meas[:m] / max(meas[:m].sum(), 1e-12) - ideal[:m] / ideal[:m].sum()).sum()
        rows_a.append(dict(n=n, transform=it["transform"], ideal_mass=float(ideal[:m].sum()), measured_mass=float(meas[:m].sum()),
                           block_tvd=float(tvd), two_qubit=mt["two_qubit"]))
    # ---- B: estimators
    grid = [s for s in cfg.shot_grid if s <= shots]
    methods = ("RSR", "paper", "hybrid", "difference")
    curves: dict = {}
    for n in cfg.readout_qubits:
        m = cfg.readout_block
        fsr = {e: FSR([n], [m], e, extension="mirror") for e in ("paper", "hybrid", "difference")}
        recon = fsr["difference"].recon
        acc = {k: {meth: [] for meth in methods} for k in ("hardware", "hardware_rescaled", "ideal")}
        for s in range(cfg.n_snapshots):
            f = at(n, test[s])
            norm = float(np.linalg.norm(f))
            trunc = fsr["difference"].truncation_error(f)
            idx = {it["circuit"]: i for i, it in enumerate(items) if it["exp"] == "B" and it["n"] == n and it["snapshot"] == s}
            arr = {k: shot_arrays[f"pub{i}"] for k, i in idx.items()}
            for meth in methods:
                hw, hwr, idl = [], [], []
                for S in grid:
                    e_hw, e_hwr, e_id = [], [], []
                    for _ in range(cfg.subsample_repeats):
                        if meth == "RSR":
                            c = np.bincount(rng.choice(arr["rsr"], S, replace=False), minlength=2**n)
                            fh = norm * np.sqrt(c / S)
                            fid = RSR().readout(f, S, rng).f_hat
                        else:
                            if meth == "difference":
                                cm, cs = None, np.bincount(rng.choice(arr["shift"], S, replace=False), minlength=2 ** (n + 2))
                            else:
                                cm = np.bincount(rng.choice(arr["magnitude"], S // 2, replace=False), minlength=2 ** (n + 1))
                                cs = np.bincount(rng.choice(arr["shift"], S - S // 2, replace=False), minlength=2 ** (n + 2))
                            fh = norm * (recon @ _est(meth, cm, cs, m, n + 1))
                            fid = fsr[meth].readout(f, S, rng).f_hat
                        scale = norm * math.sqrt(max(1 - trunc**2, 0)) / max(np.linalg.norm(fh), 1e-12) if meth != "RSR" else norm / max(np.linalg.norm(fh), 1e-12)
                        e_hw.append(relative_l2(f, fh))
                        e_hwr.append(relative_l2(f, fh * scale))
                        e_id.append(relative_l2(f, fid))
                    hw.append(float(np.mean(e_hw)))
                    hwr.append(float(np.mean(e_hwr)))
                    idl.append(float(np.mean(e_id)))
                acc["hardware"][meth].append(hw)
                acc["hardware_rescaled"][meth].append(hwr)
                acc["ideal"][meth].append(idl)
        curves[str(n)] = {k: {meth: np.mean(v[meth], axis=0).tolist() for meth in methods} for k, v in acc.items()}
        curves[str(n)]["shots"] = grid
    summary = dict(compaction=rows_a, readout_curves=curves)
    _figures(summary, cfg, out)
    return summary


# ---------------------------------------------------------------------------
# outputs
# ---------------------------------------------------------------------------
def _figures(summary: dict, cfg: HWConfig, out: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from .plotting import ACCENT, GREYS

    rows = summary["compaction"]
    if rows:
        fig, ax = plt.subplots(figsize=(5.0, 2.6))
        x = np.arange(len(rows))
        ax.bar(x - 0.2, [r["ideal_mass"] for r in rows], 0.4, color=GREYS[2], label="ideal")
        ax.bar(x + 0.2, [r["measured_mass"] for r in rows], 0.4, color=ACCENT, label=cfg.mode)
        ax.set_xticks(x, [f"{r['transform'].split()[0]}\nn={r['n']}" for r in rows], fontsize=6)
        ax.set_ylabel(f"probability in block (M={cfg.compaction_block})")
        ax.legend(frameon=False, fontsize=7, ncol=2, loc="lower left", bbox_to_anchor=(0.0, 1.0))
        fig.savefig(out / "A_compaction.pdf", bbox_inches="tight")
        fig.savefig(out / "A_compaction.png", dpi=200, bbox_inches="tight")
        plt.close(fig)
    style = {"RSR": dict(color="#111111", marker="o"), "paper": dict(color=GREYS[0], marker="s"),
             "hybrid": dict(color="#7fa6dd", marker="^"), "difference": dict(color=ACCENT, marker="D")}
    label = {"RSR": "RSR", "paper": "FSR-mirror, sign rule", "hybrid": "FSR-mirror, hybrid", "difference": "FSR-mirror, two-outcome"}
    for kind in ("hardware", "hardware_rescaled"):
        ncol = len(summary["readout_curves"])
        if not ncol:
            continue
        fig, axes = plt.subplots(1, ncol, figsize=(3.3 * ncol, 2.7), squeeze=False)
        for ax, (n, c) in zip(axes[0], summary["readout_curves"].items()):
            for meth, st in style.items():
                ax.loglog(c["shots"], c[kind][meth], ls="-", lw=1.4, label=f"{label[meth]} ({cfg.mode})", **st)
                ax.loglog(c["shots"], c["ideal"][meth], ls="--", lw=0.8, color=st["color"])
            ax.set_title(f"{n} data qubits ({'norm-rescaled' if kind.endswith('rescaled') else 'raw'}); dashed = noiseless", fontsize=7)
            ax.set_xlabel("total shots")
            ax.set_ylabel("relative $L^2$ error")
        axes[0][-1].legend(frameon=False, fontsize=6, loc="upper left", bbox_to_anchor=(1.02, 1))
        fig.savefig(out / f"B_{kind}.pdf", bbox_inches="tight")
        fig.savefig(out / f"B_{kind}.png", dpi=200, bbox_inches="tight")
        plt.close(fig)


def write_report(summary: dict, out: Path) -> None:
    L = [f"# Hardware study: {summary['backend']} ({summary['mode']})", "",
         f"Job `{summary['job_id']}`, {summary['shots']} shots per circuit, calibration {summary.get('calibration_time')}, usage {summary.get('usage')}.", "",
         "## A. Energy compaction", "", "| n | transform | ideal block mass | measured | block TVD | 2q gates |", "| --- | --- | --- | --- | --- | --- |"]
    for r in summary["compaction"]:
        L.append(f"| {r['n']} | {r['transform']} | {r['ideal_mass']:.3f} | {r['measured_mass']:.3f} | {r['block_tvd']:.3f} | {r['two_qubit']} |")
    L += ["", "## B. Readout error (mean over snapshots and subsamples)", ""]
    for n, c in summary["readout_curves"].items():
        L += [f"### {n} data qubits", "", "| method | " + " | ".join(f"S={s}" for s in c["shots"]) + " |", "| --- |" + " --- |" * len(c["shots"])]
        for kind in ("hardware", "hardware_rescaled", "ideal"):
            for meth, v in c[kind].items():
                L.append(f"| {meth} ({kind}) | " + " | ".join(f"{x:.3f}" for x in v) + " |")
        L.append("")
    L += ["## C. Two-qubit gates after transpilation (even vs mirror extension)", "", "| n | circuit | even | mirror |", "| --- | --- | --- | --- |"]
    res = summary["resources"]
    for n in sorted({r["n"] for r in res}):
        for circ in ("magnitude", "shift"):
            e = next(r for r in res if r["n"] == n and r["circuit"] == circ and r["extension"] == "even")
            m = next(r for r in res if r["n"] == n and r["circuit"] == circ and r["extension"] == "mirror")
            L.append(f"| {n} | {circ} | {e['two_qubit']} | {m['two_qubit']} |")
    (out / "REPORT_QPU.md").write_text("\n".join(L) + "\n")
