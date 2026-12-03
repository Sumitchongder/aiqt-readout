"""Publication figures (PDF + PNG, 300 dpi, single-column width 3.4 in).

Style: baselines in shades of grey, the candidate method in one accent colour,
so that the figure's point is visible at a glance.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ACCENT = "#1f5fbf"
GREYS = ["#4d4d4d", "#7a7a7a", "#a6a6a6", "#c4c4c4"]
BLUES = ["#7fa6dd", "#a9c4ea", "#4f7fc4"]
ORANGE = "#d08a3a"
MARKERS = ["o", "s", "^", "v", "D", "P", "X"]

plt.rcParams.update(
    {
        "font.size": 8,
        "axes.labelsize": 8,
        "legend.fontsize": 6.5,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "savefig.bbox": "tight",
        "savefig.dpi": 300,
        "lines.linewidth": 1.2,
        "lines.markersize": 3.5,
    }
)


def _style(labels: list[str], candidate: str) -> dict:
    """Colour families: RSR black dashed, FSR greys, AIQT blues (candidate accented), PODR orange."""
    out = {}
    fsr = [lab for lab in labels if lab.startswith("FSR")]
    aiqt = [lab for lab in labels if lab.startswith("AIQT") and lab != candidate]
    for i, lab in enumerate(labels):
        mk = MARKERS[i % len(MARKERS)]
        if lab == candidate:
            out[lab] = dict(color=ACCENT, marker=mk, zorder=6, lw=2.0)
        elif lab.startswith("RSR"):
            out[lab] = dict(color="#111111", marker=mk, ls="--", zorder=3)
        elif lab in fsr:
            out[lab] = dict(color=GREYS[min(fsr.index(lab), len(GREYS) - 1)], marker=mk, zorder=4)
        elif lab in aiqt:
            out[lab] = dict(color=BLUES[aiqt.index(lab) % len(BLUES)], marker=mk, zorder=5, lw=1.0)
        elif lab.startswith("PODR"):
            out[lab] = dict(color=ORANGE, marker=mk, zorder=3)
        else:
            out[lab] = dict(color=GREYS[-1], marker=mk, zorder=2)
    return out


def _legend_outside(ax) -> None:
    ax.legend(frameon=False, loc="upper left", bbox_to_anchor=(1.02, 1.0), borderaxespad=0.0)


def _save(fig, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path.with_suffix(".pdf"))
    fig.savefig(path.with_suffix(".png"))
    plt.close(fig)


def error_vs_shots(result: dict, path: Path, split: str = "test") -> None:
    cand = result["kill_test"]["candidate"]
    labels = list(result["curves"])
    st = _style(labels, cand)
    fig, ax = plt.subplots(figsize=(3.4, 2.6))
    for lab in labels:
        c = result["curves"][lab].get(split)
        if not c:
            continue
        ax.errorbar(c["shots"], c["mean"], yerr=c["sem"], label=lab, capsize=1.5, **st[lab])
    ax.set_title("test split" if split == "test" else "extrapolation split", fontsize=7.5)
    for eps in result["config"]["targets"]:
        ax.axhline(eps, color="#bbbbbb", lw=0.6, ls="--", zorder=1)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("total shots per readout")
    ax.set_ylabel(r"relative $L^2$ error  $\|f-\hat f\|/\|f\|$")
    _legend_outside(ax)
    _save(fig, path)


def truncation_vs_block(result: dict, path: Path, split: str = "test") -> None:
    cand = result["kill_test"]["candidate"]
    tr = {k: v for k, v in result["truncation"].items() if v}
    st = _style(list(tr), cand)
    fig, ax = plt.subplots(figsize=(3.4, 2.4))
    for lab, d in tr.items():
        hs = sorted(int(h) for h in d)
        ax.plot(hs, [d[str(h)][split] for h in hs], label=lab, **st[lab])
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlabel("block size $M$ (or POD modes)")
    ax.set_ylabel("truncation error (infinite shots)")
    _legend_outside(ax)
    _save(fig, path)


def kill_test_bars(result: dict, path: Path) -> None:
    k = result["kill_test"]
    eps = list(k["per_target"])
    ratios = [k["per_target"][e]["ratio"] for e in eps]
    fig, ax = plt.subplots(figsize=(3.0, 2.0))
    colors = [ACCENT if r >= k["threshold"] else GREYS[2] for r in ratios]
    ax.bar(range(len(eps)), ratios, color=colors)
    ax.axhline(k["threshold"], color=GREYS[0], ls="--", lw=0.8)
    ax.axhline(1.0, color=GREYS[3], lw=0.6)
    ax.text(len(eps) - 0.5, k["threshold"], f" pass bar {k['threshold']}x", va="bottom", ha="right", fontsize=6.5)
    ax.set_xticks(range(len(eps)), [f"$\\epsilon$={e}" for e in eps])
    ax.set_ylabel("shot reduction vs best FSR")
    ax.set_title(f"{k['candidate']}: {'PASS' if k['primary']['pass'] else 'FAIL'} at $\\epsilon$={k['primary']['target']}", fontsize=7.5)
    _save(fig, path)


def predicted_vs_measured(csv_path: Path, path: Path) -> None:
    rows = [r for r in csv.DictReader(open(csv_path)) if r["predicted"]]
    if not rows:
        return
    x = np.array([float(r["predicted"]) for r in rows])
    y = np.array([float(r["mean"]) for r in rows])
    fig, ax = plt.subplots(figsize=(2.6, 2.6))
    ax.loglog(x, y, "o", color=ACCENT, ms=2.5, alpha=0.8)
    lo, hi = min(x.min(), y.min()) * 0.8, max(x.max(), y.max()) * 1.2
    ax.plot([lo, hi], [lo, hi], color=GREYS[2], lw=0.8)
    rel = np.median(np.abs(y / x - 1))
    ax.set_title(f"median |MC/model - 1| = {100 * rel:.1f}%", fontsize=7.5)
    ax.set_xlabel("analytic error model")
    ax.set_ylabel("Monte Carlo mean error")
    ax.minorticks_off()
    _save(fig, path)


def phase_multipliers(params: np.ndarray, n: int, path: Path, title: str = "") -> None:
    """Heatmap of learned ``alpha_{j,m}`` (pair tiers); QFT is all ones."""
    k = n * (n - 1) // 2
    if params.size < k:
        return
    mat = np.full((n, n), np.nan)
    idx = 0
    for j in range(n - 1, -1, -1):
        for m in range(j - 1, -1, -1):
            mat[j, m] = params[idx]
            idx += 1
    dev = float(np.nanmax(np.abs(mat - 1)))
    fig, ax = plt.subplots(figsize=(2.6, 2.2))
    im = ax.imshow(mat, cmap="RdBu_r", vmin=0.0, vmax=2.0)
    fig.colorbar(im, ax=ax, label=r"$\alpha_{j,m}$ (QFT = 1, Hadamard = 0)")
    ax.set_xlabel("control qubit $m$")
    ax.set_ylabel("target qubit $j$")
    if dev < 1e-6:
        msg = "learned = QFT exactly" if dev == 0 else f"learned = QFT\n(max $|\\alpha-1|$ = {dev:.0e})"
        ax.text(0.95, 0.05, msg, transform=ax.transAxes, ha="right", va="bottom", fontsize=6.5)
    ax.set_title(title, fontsize=7.5)
    _save(fig, path)


def reconstructions(f: np.ndarray, recon: dict[str, np.ndarray], path: Path, shots: int, candidate: str) -> None:
    st = _style(list(recon), candidate)
    x = (np.arange(f.size) + 0.5) / f.size
    fig, ax = plt.subplots(figsize=(3.4, 2.3))
    ax.plot(x, f, color="black", lw=2.2, alpha=0.25, label="exact")
    for lab, fh in recon.items():
        ax.plot(x, fh, lw=0.9, label=lab, color=st[lab]["color"])
    ax.set_xlabel("$x$")
    ax.set_ylabel("$u$")
    ax.set_title(f"one readout at {shots:.0e} shots", fontsize=7.5)
    _legend_outside(ax)
    _save(fig, path)


def all_figures(run_dir: Path) -> list[Path]:
    run_dir = Path(run_dir)
    res = json.loads((run_dir / "benchmark.json").read_text())
    fig_dir = run_dir / "figures"
    error_vs_shots(res, fig_dir / "error_vs_shots")
    if "test_extrap" in next(iter(res["curves"].values())):
        error_vs_shots(res, fig_dir / "error_vs_shots_extrap", split="test_extrap")
    truncation_vs_block(res, fig_dir / "truncation_vs_block")
    kill_test_bars(res, fig_dir / "kill_test")
    predicted_vs_measured(run_dir / "benchmark.csv", fig_dir / "predicted_vs_measured")
    n = res["dims"][0] if len(res["dims"]) == 1 else None
    for f in sorted((run_dir / "params").glob("*.npz")):
        z = np.load(f)
        p = z["p0"]
        nn = (n or 0) + (1 if ("ext" in f.name or "mirror" in f.name) else 0)
        for cand in (nn, nn + 1, nn - 1):
            if cand > 1 and p.size in (cand * (cand - 1) // 2, cand * (cand - 1) // 2 + cand):
                phase_multipliers(p, cand, fig_dir / f"phases_{f.stem}", f.stem)
                break
    return sorted(fig_dir.glob("*.pdf"))


def math_safe(x: float) -> str:
    return "inf" if not math.isfinite(x) else f"{x:.3g}"
