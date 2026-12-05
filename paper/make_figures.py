"""Build every figure, table and number of the paper from the result files in paper/data.

    python paper/make_figures.py

Writes paper/figures/*.pdf, paper/numbers.tex (LaTeX macros used in the text) and
paper/tab_*.tex (tables). Nothing in the manuscript is typed by hand: re-running this
script after new runs updates the paper.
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

HERE = Path(__file__).resolve().parent
D = HERE / "data"
FIG = HERE / "figures"
FIG.mkdir(exist_ok=True)

ACCENT, LIGHT, ORANGE, BLACK = "#1f5fbf", "#7fa6dd", "#c9822f", "#111111"
GREY, GREY2 = "#6e6e6e", "#a6a6a6"
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["STIXGeneral", "DejaVu Serif"], "mathtext.fontset": "stix",
    "font.size": 8, "axes.labelsize": 8, "legend.fontsize": 6.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.spines.top": False, "axes.spines.right": False, "lines.linewidth": 1.2, "lines.markersize": 3.5,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})
COL, DCOL = 3.4, 7.0
SEEDS = [f"burgers_1d_killtest_seed{i}" for i in range(5)]
NUM: dict[str, str] = {}


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def bench(run: str) -> dict:
    return json.loads((D / "hpc" / run / "benchmark.json").read_text())


def s2t(run: str, lab: str, eps: float, split: str = "test") -> float:
    return float(bench(run)["shots_to_target"][lab][split][str(eps)])


def sci(x: float, digits: int = 3) -> str:
    """LaTeX scientific notation for math mode; 'not reached' for inf."""
    if not math.isfinite(x):
        return r"\text{n.r.}"
    e = int(math.floor(math.log10(abs(x))))
    m = x / 10**e
    if round(m, digits - 1) >= 10:
        m, e = m / 10, e + 1
    return rf"{m:.{digits - 1}f}\times10^{{{e}}}"


def num(name: str, value: str) -> None:
    assert name.isalpha(), name
    NUM[name] = value


def ratio(n: float, d: float) -> float:
    if math.isinf(n) and math.isinf(d):
        return math.nan
    return n / d


def save(fig, name: str) -> None:
    fig.savefig(FIG / f"{name}.pdf")
    fig.savefig(FIG / f"{name}.png", dpi=250)
    plt.close(fig)


def mark_unreached(ax, xs, ys, top, **kw):
    """Draw unreached (inf) points as open triangles on the top edge."""
    for x, y in zip(xs, ys):
        if not math.isfinite(y):
            ax.plot([x], [top], marker="^", mfc="none", ms=5, ls="none", clip_on=False, **kw)


STYLE = {
    "RSR": dict(color=BLACK, ls="--", marker="o", label="RSR"),
    "FSR-paper": dict(color=GREY, marker="s", label="FSR, original estimator"),
    "FSR-diff": dict(color=ACCENT, marker="D", lw=1.8, label="FSR, two-outcome estimator"),
    "FSR-mirror": dict(color=ACCENT, marker="D", ls=":", mfc="none", label="FSR-mirror, two-outcome"),
    "AIQT-R(pair+ext)": dict(color=LIGHT, marker="^", mfc="none", lw=1.0, label="learned AIQT (pair, even ext.)"),
    "PODR": dict(color=ORANGE, marker="v", label="PODR (ideal mode encoding)"),
}


# ---------------------------------------------------------------------------
# Fig. 2: error vs shots, Burgers N = 256
# ---------------------------------------------------------------------------
def fig_error_vs_shots() -> None:
    r = bench("burgers_1d_killtest")
    rows = [x for x in csv.DictReader(open(D / "hpc" / "burgers_1d_killtest" / "benchmark.csv")) if x["method"] == "FSR-diff"]
    fig, axes = plt.subplots(1, 2, figsize=(DCOL, 2.55), sharey=True)
    for ax, split, title in zip(axes, ("test", "test_extrap"), ("(a) interpolation test split", "(b) extrapolation split (lower viscosity)")):
        for lab in ("RSR", "FSR-paper", "FSR-diff", "AIQT-R(pair+ext)", "PODR"):
            c = r["curves"][lab][split]
            st = dict(STYLE[lab])
            ax.errorbar(c["shots"], c["mean"], yerr=c["sem"], capsize=1.2, **st)
        pr = [x for x in rows if x["split"] == split]
        ax.plot([float(x["shots"]) for x in pr], [float(x["predicted"]) for x in pr], color=ACCENT, lw=0.8, ls=(0, (1, 1.5)),
                label="analytic error model")
        for eps in r["config"]["targets"]:
            ax.axhline(eps, color="#d0d0d0", lw=0.5, zorder=0)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlabel("total shots per readout $S$")
        ax.set_title(title, fontsize=8, loc="left")
    axes[0].set_ylabel(r"relative error $\|f-\hat f\|/\|f\|$")
    axes[1].legend(frameon=False, loc="upper left", bbox_to_anchor=(1.01, 1.0))
    save(fig, "fig2_error_vs_shots")


# ---------------------------------------------------------------------------
# Fig. 3: grid scaling
# ---------------------------------------------------------------------------
def fig_grid_scaling() -> None:
    runs = [("burgers_1d_killtest", 256), ("burgers_1d_n10", 1024), ("burgers_1d_n12", 4096)]
    Ns = [n for _, n in runs]
    fig, axes = plt.subplots(1, 2, figsize=(DCOL * 0.72, 2.4), sharey=True)
    top = 2.2e7
    for ax, eps, tag in zip(axes, (0.02, 0.01), ("(a)", "(b)")):
        for k, lab in enumerate(("RSR", "FSR-paper", "FSR-diff", "FSR-mirror", "PODR")):
            ys = [s2t(run, lab, eps) for run, _ in runs]
            st = dict(STYLE[lab])
            ax.plot([n for n, y in zip(Ns, ys) if math.isfinite(y)], [y for y in ys if math.isfinite(y)], **st)
            shift = 2 ** ((k - 2) * 0.09)  # small horizontal offset so unreached markers do not overlap
            mark_unreached(ax, [n * shift for n in Ns], ys, top, color=st["color"])
        y0 = s2t("burgers_1d_killtest", "RSR", eps)
        ax.plot(Ns, [y0 * n / Ns[0] for n in Ns], color="#c0c0c0", lw=0.8, zorder=0)
        ax.text(Ns[-1] * 0.62, y0 * Ns[-1] / Ns[0] * 1.6, r"$\propto N$", color=GREY2, fontsize=7, ha="right")
        ax.set_xscale("log", base=2)
        ax.set_yscale("log")
        ax.set_ylim(5e3, top * 1.05)
        ax.set_xticks(Ns, [str(n) for n in Ns])
        ax.set_xlabel("grid points $N$")
        ax.set_title(f"{tag} target error {int(eps * 100)}%", fontsize=8, loc="left")
    axes[0].set_ylabel("shots to reach target")
    axes[1].legend(frameon=False, loc="upper left", bbox_to_anchor=(1.01, 1.0))
    axes[1].text(1.02, 0.02, "open triangles at the top:\nnot reached within $10^7$ shots", transform=axes[1].transAxes, fontsize=5.5,
                 color=GREY, va="bottom")
    save(fig, "fig3_grid_scaling")


# ---------------------------------------------------------------------------
# Fig. 4: estimator gain
# ---------------------------------------------------------------------------
def fig_estimator_gain() -> None:
    groups = [("Burgers\n$N=256$, 5 seeds", SEEDS), ("Burgers\n$N=1024$", ["burgers_1d_n10"]), ("Burgers\n$N=4096$", ["burgers_1d_n12"]),
              ("adv.-diff.\n$N=256$", ["advdiff_1d"])]
    targets = (0.05, 0.02, 0.01)
    shades = {0.05: "#a9c4ea", 0.02: "#4f7fc4", 0.01: "#163f80"}
    fig, ax = plt.subplots(figsize=(COL, 2.3))
    top = 60
    for gi, (name, runs) in enumerate(groups):
        for ti, eps in enumerate(targets):
            x = gi + (ti - 1) * 0.24
            vals = [ratio(s2t(r, "FSR-paper", eps), s2t(r, "FSR-diff", eps)) for r in runs]
            fin = [v for v in vals if math.isfinite(v)]
            if fin:
                ax.plot([x] * len(fin), fin, "o", color=shades[eps], ms=3, alpha=0.9, label=f"{int(eps * 100)}%" if gi == 0 else None)
            inf = sum(1 for v in vals if math.isinf(v))
            if inf:
                ax.plot([x], [top], marker="^", mfc="none", color=shades[eps], ms=5, clip_on=False)
                if inf > 1:
                    ax.text(x, top * 1.12, f"{inf}x", ha="center", fontsize=5.5, color=shades[eps])
            if len(runs) > 1 and fin:
                ax.plot([x - 0.08, x + 0.08], [np.median(vals)] * 2, color="k", lw=1.0)
    ax.axhline(1, color="#c0c0c0", lw=0.8, zorder=0)
    ax.set_yscale("log")
    ax.set_ylim(0.8, top * 1.05)
    ax.set_xticks(range(len(groups)), [g for g, _ in groups], fontsize=6.5)
    ax.set_ylabel("shot ratio, original / two-outcome")
    ax.legend(title="target error", frameon=False, fontsize=6, title_fontsize=6, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    ax.text(1.02, 0.35, "open triangle:\noriginal estimator\nnever reached the\ntarget ($\\leq 10^7$ shots)", transform=ax.transAxes,
            fontsize=5.5, color=GREY, va="top")
    save(fig, "fig4_estimator_gain")


# ---------------------------------------------------------------------------
# Fig. 5: learned transforms
# ---------------------------------------------------------------------------
def _deviation(p: np.ndarray, tier: str) -> float:
    if tier == "global":
        return abs(p[0] - 2 * math.pi) / (2 * math.pi)
    if tier == "pair_local":
        n = int(round((-1 + math.sqrt(1 + 8 * len(p))) / 2))
        k = n * (n - 1) // 2
        return float(max(np.abs(p[:k] - 1).max(), np.abs(p[k:]).max()))
    return float(np.abs(p - 1).max())


def fig_learned() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(DCOL * 0.8, 2.3), gridspec_kw={"wspace": 1.05})
    ax = axes[0]
    targets = (0.05, 0.02, 0.01, 0.005)
    for split, mk, off in (("test", "o", -0.08), ("test_extrap", "s", 0.08)):
        for ti, eps in enumerate(targets):
            vals = []
            for r in SEEDS:
                base = min(s2t(r, b, eps, split) for b in ("FSR-paper", "FSR-paper-lstsq", "FSR-diff"))
                vals.append(ratio(base, s2t(r, "AIQT-R(pair+ext)", eps, split)))
            fin = [v for v in vals if math.isfinite(v)]
            ax.plot([ti + off] * len(fin), fin, mk, color=ACCENT if split == "test" else LIGHT, ms=3,
                    label=("test" if split == "test" else "extrapolation") if ti == 0 else None)
    ax.axhline(1.5, color=BLACK, lw=0.8, ls="--")
    ax.text(-0.3, 1.52, "pass bar 1.5", ha="left", va="bottom", fontsize=6)
    ax.axhline(1.0, color="#c0c0c0", lw=0.8, zorder=0)
    ax.set_xticks(range(4), [f"{e * 100:g}%" for e in targets])
    ax.set_ylim(0.6, 1.7)
    ax.set_xlabel("target error")
    ax.set_ylabel("best FSR shots / learned-AIQT shots")
    ax.set_title("(a) pre-registered test, 5 seeds", fontsize=8, loc="left")
    ax.legend(frameon=False, fontsize=6, loc="lower left")
    ax = axes[1]
    tiers = [("AIQT-R(global)", "global", "global (1 par.), no ext."), ("AIQT-R(distance+ext)", "distance", "distance, even ext."),
             ("AIQT-R(pair+ext)", "pair", "pair, even ext."), ("AIQT-R(pair_local)", "pair_local", "pair + RY, no ext."),
             ("AIQT-R(pair+mirror)", "pair", "pair, mirror ext.")]
    Ms = (4, 8, 16, 32, 64)
    for yi, (lab, tier, name) in enumerate(tiers):
        for xi, h in enumerate(Ms):
            f = D / "hpc" / "burgers_1d_killtest" / "params" / f"{lab}_M{h}.npz"
            if not f.exists():
                continue
            p = np.load(f)["p0"]
            d_qft = _deviation(p, tier)
            d_had = abs(p[0]) / (2 * math.pi) if tier == "global" else float(np.abs(p).max())
            if d_qft < 1e-2:  # within 1% of the QFT multipliers
                ax.plot(xi, yi, "o", color=ACCENT, ms=7)
            elif d_had < 1e-2:
                ax.plot(xi, yi, "s", color=ORANGE, ms=7)
            else:
                ax.plot(xi, yi, "o", mfc="white", mec=GREY, ms=7)
                ax.text(xi, yi - 0.36, f"{d_qft:.2f}", ha="center", fontsize=5, color=GREY)
    ax.plot([], [], "o", color=ACCENT, label="QFT point ($<1\\%$)")
    ax.plot([], [], "s", color=ORANGE, label="Hadamard point ($<1\\%$)")
    ax.plot([], [], "o", mfc="white", mec=GREY, label="elsewhere (max. dev.)")
    ax.set_xticks(range(len(Ms)), [str(m) for m in Ms])
    ax.set_yticks(range(len(tiers)), [t[2] for t in tiers], fontsize=6)
    ax.set_xlim(-0.6, len(Ms) - 0.4)
    ax.set_ylim(len(tiers) - 0.4, -0.7)
    ax.set_xlabel("block size $M$")
    ax.set_title("(b) where training lands", fontsize=8, loc="left")
    ax.legend(frameon=False, fontsize=5.5, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    for sp in ("left", "bottom"):
        ax.spines[sp].set_visible(False)
    ax.tick_params(length=0)
    save(fig, "fig5_learned")


# ---------------------------------------------------------------------------
# Fig. 6: error model validation
# ---------------------------------------------------------------------------
def fig_error_model() -> tuple[float, int]:
    xs, ys = [], []
    fig, ax = plt.subplots(figsize=(COL * 0.72, 2.3))
    names = {"burgers_1d_killtest": ("Burgers 256", ACCENT), "burgers_1d_n10": ("Burgers 1024", LIGHT), "burgers_1d_n12": ("Burgers 4096", GREY),
             "advdiff_1d": ("adv.-diff.", ORANGE), "cavity_2d": ("cavity 32$^2$", BLACK), "cavity_2d_64": ("cavity 64$^2$", GREY2)}
    for run, (name, c) in names.items():
        rows = [x for x in csv.DictReader(open(D / "hpc" / run / "benchmark.csv")) if x["predicted"]]
        x = np.array([float(r["predicted"]) for r in rows])
        y = np.array([float(r["mean"]) for r in rows])
        xs += list(x)
        ys += list(y)
        ax.loglog(x, y, "o", ms=2, color=c, alpha=0.7, label=name)
    xs, ys = np.array(xs), np.array(ys)
    dev = float(np.median(np.abs(ys / xs - 1)))
    lo, hi = min(xs.min(), ys.min()) * 0.8, max(xs.max(), ys.max()) * 1.2
    ax.plot([lo, hi], [lo, hi], color="#b0b0b0", lw=0.8, zorder=0)
    ax.set_xlabel("analytic error model")
    ax.set_ylabel("Monte Carlo mean error")
    ax.minorticks_off()
    ax.legend(frameon=False, fontsize=5.5, loc="upper left")
    save(fig, "fig6_error_model")
    return dev, len(xs)


# ---------------------------------------------------------------------------
# Fig. 7: wall-bounded flow (cavity)
# ---------------------------------------------------------------------------
def fig_cavity() -> dict:
    out = {}
    fig, axes = plt.subplots(1, 2, figsize=(DCOL * 0.72, 2.3))
    ax = axes[0]
    for run, ls, tag in (("cavity_2d", "-", "32$^2$"), ("cavity_2d_64", "--", "64$^2$")):
        tr = bench(run)["truncation"]
        for lab, c, name in (("FSR-diff", GREY, "even ext. (FSR)"), ("FSR-mirror", ACCENT, "mirror ext."), ("AIQT-R(pair+mirror)", LIGHT, "learned + mirror"),
                             ("PODR", ORANGE, "POD modes")):
            if lab not in tr or not tr[lab]:
                continue
            hs = sorted(int(h) for h in tr[lab])
            coeffs = [h if lab == "PODR" else h * h for h in hs]
            vals = [tr[lab][str(h)]["test"] for h in hs]
            ax.plot(coeffs, [max(v, 1e-5) for v in vals], ls=ls, marker="o", ms=2.5, color=c, label=name if run == "cavity_2d" else None)
            out[(run, lab)] = dict(zip(hs, vals))
    ax.axhline(0.05, color="#d0d0d0", lw=0.6, zorder=0)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_ylim(8e-5, 1.2)
    ax.set_xlim(1.5, 4096)
    ax.set_xlabel("retained real coefficients")
    ax.set_ylabel("truncation error (no shot noise)")
    ax.set_title("(a) truncation, lid-driven cavity $u_x$", fontsize=8, loc="left")
    ax.plot([], [], color=GREY, ls="-", label="solid: $32^2$ grid")
    ax.plot([], [], color=GREY, ls="--", label="dashed: $64^2$ grid")
    ax.legend(frameon=False, fontsize=5, loc="lower right", ncol=1)
    ax = axes[1]
    r = bench("cavity_2d_64")
    for lab in ("RSR", "FSR-diff", "FSR-mirror", "PODR"):
        c = r["curves"][lab]["test"]
        st = dict(STYLE[lab])
        if lab == "FSR-diff":
            st.update(color=GREY, label="FSR (even ext.), two-outcome")
        ax.plot(c["shots"], c["mean"], **st)
    ax.axhline(0.05, color="#d0d0d0", lw=0.6, zorder=0)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("total shots $S$")
    ax.set_ylabel("relative error")
    ax.set_title("(b) $64^2$ cavity, test split", fontsize=8, loc="left")
    ax.legend(frameon=False, fontsize=5.5, loc="lower left")
    save(fig, "fig7_cavity")
    return out


# ---------------------------------------------------------------------------
# Fig. 8: hardware
# ---------------------------------------------------------------------------
def qpu(backend: str) -> dict:
    return json.loads((D / "qpu" / backend / "summary.json").read_text())


def fig_hardware() -> None:
    backends = [b.name for b in sorted((D / "qpu").iterdir())]
    fig, axes = plt.subplots(len(backends), 2, figsize=(DCOL * 0.78, 2.15 * len(backends)), sharex=True, sharey=True, squeeze=False)
    curves = [("RSR", "hardware", dict(color=BLACK, marker="o", ls="--"), "RSR"),
              ("paper", "hardware", dict(color=GREY, marker="s"), "original sign rule"),
              ("hybrid", "hardware", dict(color=ORANGE, marker="v"), "difference sign (FSR2)"),
              ("difference", "hardware", dict(color=LIGHT, marker="D", mfc="none"), "two-outcome, raw"),
              ("difference", "hardware_rescaled", dict(color=ACCENT, marker="D", lw=1.8), "two-outcome, norm-rescaled")]
    for bi, be in enumerate(backends):
        s = qpu(be)
        for ni, n in enumerate(sorted(s["readout_curves"])):
            ax = axes[bi][ni]
            c = s["readout_curves"][n]
            for meth, kind, st, name in curves:
                ax.plot(c["shots"], c[kind][meth], label=name, **st)
            ax.plot(c["shots"], c["ideal"]["difference"], color=ACCENT, lw=0.8, ls=(0, (1, 1.5)), label="two-outcome, noiseless")
            ax.set_xscale("log")
            ax.set_yscale("log")
            ax.set_ylim(3e-3, 4)
            ax.set_title(f"({'abcd'[2 * bi + ni]}) {be}, {n} data qubits", fontsize=8, loc="left")
            if bi == len(backends) - 1:
                ax.set_xlabel("total shots $S$")
            if ni == 0:
                ax.set_ylabel("relative error")
    axes[0][1].legend(frameon=False, fontsize=6, loc="upper left", bbox_to_anchor=(1.01, 1.0))
    save(fig, "fig8_hardware")


def fig_compaction() -> None:
    backends = [b.name for b in sorted((D / "qpu").iterdir())]
    fig, ax = plt.subplots(figsize=(COL, 2.1))
    for be, mk in zip(backends, ("o", "s")):
        rows = qpu(be)["compaction"]
        for tr, c in (("QFT", GREY), ("Hadamard", ACCENT)):
            r = [x for x in rows if x["transform"] == tr]
            ax.plot([x["n"] for x in r], [x["measured_mass"] for x in r], marker=mk, color=c, label=f"{tr}, {be}", mfc="none" if mk == "s" else c)
    rows = qpu(backends[0])["compaction"]
    for tr, c in (("QFT", GREY), ("Hadamard", ACCENT)):
        r = [x for x in rows if x["transform"] == tr]
        ax.plot([x["n"] for x in r], [x["ideal_mass"] for x in r], color=c, lw=0.6, ls=":")
    ax.set_xlabel("qubits $n$")
    ax.set_ylabel("probability in block ($M=8$)")
    ax.set_xticks([4, 5, 6, 7])
    ax.set_ylim(0, 1.05)
    ax.legend(frameon=False, fontsize=5.5, loc="lower left")
    save(fig, "fig9_compaction")


# ---------------------------------------------------------------------------
# tables
# ---------------------------------------------------------------------------
def tab_shots() -> None:
    runs = [("Burgers, $N=256$", "burgers_1d_killtest"), ("Burgers, $N=1024$", "burgers_1d_n10"), ("Burgers, $N=4096$", "burgers_1d_n12"),
            ("Adv.-diff., $N=256$", "advdiff_1d"), ("Cavity $32^2$", "cavity_2d"), ("Cavity $64^2$", "cavity_2d_64")]
    meths = [("RSR", "RSR"), ("FSR-paper", "FSR (orig.)"), ("FSR-diff", "FSR (2-out.)"), ("FSR-mirror", "FSR-mirror"),
             ("AIQT-R(pair+ext)", "AIQT"), ("PODR", "PODR")]
    L = [r"\begin{tabular}{l" + "r" * len(meths) + "}", r"\hline\hline", "Data set & " + " & ".join(m for _, m in meths) + r" \\", r"\hline"]
    for name, run in runs:
        r = bench(run)
        eps = 0.02 if "cavity" not in run else 0.05
        cells = []
        best = min(float(r["shots_to_target"][lab]["test"][str(eps)]) for lab, _ in meths if lab in r["shots_to_target"])
        for lab, _ in meths:
            if lab not in r["shots_to_target"]:
                cells.append("--")
                continue
            v = float(r["shots_to_target"][lab]["test"][str(eps)])
            s = "n.r." if not math.isfinite(v) else f"${sci(v)}$"
            # bold everything within 10% of the best (differences below that are within Monte Carlo noise)
            cells.append(rf"{{\boldmath{s}}}" if math.isfinite(v) and v <= 1.1 * best else s)
        L.append(f"{name} ({int(eps * 100)}\\%) & " + " & ".join(cells) + r" \\")
    L += [r"\hline\hline", r"\end{tabular}"]
    (HERE / "tab_shots.tex").write_text("\n".join(L) + "\n")


# ---------------------------------------------------------------------------
# supplementary estimator run (paper/data/supp): original rule, the FSR2 sign
# criterion (difference sign + magnitude circuit) and the two-outcome estimator
# on freshly drawn snapshots from the same distributions (one seed)
# ---------------------------------------------------------------------------
SUPP = [("Burgers", "burgers_1d_fsr2", "Burg"), ("Adv.-diff.", "advdiff_1d_fsr2", "Adv")]
SUPP_METHODS = [("FSR-paper", "original", "Orig"), ("FSR-hybrid", "difference sign (FSR2)", "Sign"), ("FSR-diff", "two-outcome", "Diff")]


def supp(run: str) -> dict:
    return json.loads((D / "supp" / run / "benchmark.json").read_text())


def tab_estimators() -> None:
    eps_list = (0.05, 0.02, 0.01)
    L = [r"\begin{tabular}{ll" + "r" * len(eps_list) + "}", r"\hline\hline",
         "Data, split & estimator & " + " & ".join(f"{int(e * 100)}\\%" for e in eps_list) + r" \\", r"\hline"]
    words = {0.05: "Five", 0.02: "Two", 0.01: "One"}
    for name, run, tag in SUPP:
        r = supp(run)["shots_to_target"]
        for split, st in (("test", "test"), ("test_extrap", "extrap.")):
            for i, (lab, mname, mt) in enumerate(SUPP_METHODS):
                vals = [float(r[lab][split][str(e)]) for e in eps_list]
                bests = [min(float(r[l][split][str(e)]) for l, _, _ in SUPP_METHODS) for e in eps_list]
                cells = []
                for v, b in zip(vals, bests):
                    c = "n.r." if not math.isfinite(v) else f"${sci(v)}$"
                    cells.append(rf"{{\boldmath{c}}}" if math.isfinite(v) and v <= 1.1 * b else c)
                first = f"{name}, {st}" if i == 0 else ""
                L.append(f"{first} & {mname} & " + " & ".join(cells) + r" \\")
                if split == "test":
                    for e, v in zip(eps_list, vals):
                        num(f"supp{tag}{mt}{words[e]}", sci(v))
            if split == "test":
                for e in eps_list:
                    num(f"supp{tag}SignOverDiff{words[e]}", f"{ratio(float(r['FSR-diff'][split][str(e)]), float(r['FSR-hybrid'][split][str(e)])):.2f}")
                    num(f"supp{tag}OrigOverSign{words[e]}", f"{ratio(float(r['FSR-paper'][split][str(e)]), float(r['FSR-hybrid'][split][str(e)])):.1f}")
            L.append(r"[2pt]" if False else "")
    L = [x for x in L if x]
    L += [r"\hline\hline", r"\end{tabular}"]
    (HERE / "tab_estimators.tex").write_text("\n".join(L) + "\n")


def tab_gates() -> None:
    backends = [b.name for b in sorted((D / "qpu").iterdir())]
    res = {be: qpu(be)["resources"] for be in backends}
    L = [r"\begin{tabular}{ll" + "rr" * len(backends) + "}", r"\hline\hline",
         " & & " + " & ".join(rf"\multicolumn{{2}}{{c}}{{\texttt{{{be.replace('_', chr(92) + '_')}}}}}" for be in backends) + r" \\",
         "$n$ & circuit & " + " & ".join(["even & mirror"] * len(backends)) + r" \\", r"\hline"]
    ns = sorted({r["n"] for r in res[backends[0]]})
    for n in ns:
        for circ in ("magnitude", "shift"):
            cells = []
            for be in backends:
                for ext in ("even", "mirror"):
                    cells.append(str(next(r["two_qubit"] for r in res[be] if r["n"] == n and r["circuit"] == circ and r["extension"] == ext)))
            L.append(f"{n} & {circ} & " + " & ".join(cells) + r" \\")
    L += [r"\hline\hline", r"\end{tabular}"]
    (HERE / "tab_gates.tex").write_text("\n".join(L) + "\n")


# ---------------------------------------------------------------------------
# numbers
# ---------------------------------------------------------------------------
def numbers(model_dev: float, model_n: int, cav: dict) -> None:
    words = {0.05: "Five", 0.02: "Two", 0.01: "One", 0.005: "Half"}
    # kill test over seeds
    for eps in (0.05, 0.02, 0.01):
        vals = [ratio(min(s2t(r, b, eps) for b in ("FSR-paper", "FSR-paper-lstsq", "FSR-diff")), s2t(r, "AIQT-R(pair+ext)", eps)) for r in SEEDS]
        num(f"kill{words[eps]}Med", f"{np.median(vals):.2f}")
        num(f"kill{words[eps]}Min", f"{min(vals):.2f}")
        num(f"kill{words[eps]}Max", f"{max(vals):.2f}")
    num("killMain", f"{bench('burgers_1d_killtest')['kill_test']['primary']['ratio']:.2f}")
    # estimator gain over seeds (test, extrap)
    for split, tag in (("test", ""), ("test_extrap", "Ext")):
        for eps in (0.05, 0.02, 0.01):
            vals = np.array([ratio(s2t(r, "FSR-paper", eps, split), s2t(r, "FSR-diff", eps, split)) for r in SEEDS])
            fin = vals[np.isfinite(vals)]
            num(f"gain{words[eps]}{tag}Med", f"{np.median(vals):.2f}" if np.isfinite(np.median(vals)) else r"\infty")
            num(f"gain{words[eps]}{tag}Min", f"{fin.min():.2f}" if len(fin) else r"\infty")
            num(f"gain{words[eps]}{tag}Max", f"{fin.max():.2f}" if len(fin) == len(vals) else r"\infty")
            num(f"gain{words[eps]}{tag}Inf", str(int(np.isinf(vals).sum())))
    for run, tag in (("burgers_1d_n10", "TenTwo"), ("burgers_1d_n12", "TwelveTwo"), ("advdiff_1d", "AdvTwo")):
        num(f"gain{tag}", f"{ratio(s2t(run, 'FSR-paper', 0.02), s2t(run, 'FSR-diff', 0.02)):.1f}")
    num("gainAdvTwoExt", f"{ratio(s2t('advdiff_1d', 'FSR-paper', 0.02, 'test_extrap'), s2t('advdiff_1d', 'FSR-diff', 0.02, 'test_extrap')):.0f}")
    # grid scaling
    for run, tag in (("burgers_1d_killtest", "Eight"), ("burgers_1d_n10", "Ten"), ("burgers_1d_n12", "Twelve")):
        for lab, lt in (("FSR-diff", "Diff"), ("RSR", "Rsr"), ("FSR-paper", "Pub"), ("PODR", "Podr"), ("FSR-mirror", "Mirror")):
            num(f"shots{lt}{tag}", sci(s2t(run, lab, 0.02)))
        num(f"rsrOver{tag}", f"{ratio(s2t(run, 'RSR', 0.02), s2t(run, 'FSR-diff', 0.02)):.1f}")
        num(f"shotsDiff{tag}One", sci(s2t(run, "FSR-diff", 0.01)))
    # block vs RSR at N = 256 over seeds
    for eps in (0.05, 0.02, 0.01):
        vals = [ratio(s2t(r, "RSR", eps), s2t(r, "FSR-diff", eps)) for r in SEEDS]
        num(f"blockRsr{words[eps]}Med", f"{np.median(vals):.2f}")
    # error model
    num("modelDev", f"{100 * model_dev:.1f}")
    num("modelN", str(model_n))
    # cavity
    num("cavEvenThirtyTwo", f"{cav[('cavity_2d', 'FSR-diff')][16]:.3f}")
    num("cavMirrorThirtyTwo", f"{cav[('cavity_2d', 'FSR-mirror')][16]:.3f}")
    num("cavLearnedThirtyTwo", f"{cav[('cavity_2d', 'AIQT-R(pair+mirror)')][16]:.3f}")
    num("cavEvenSixtyFour", f"{cav[('cavity_2d_64', 'FSR-diff')][32]:.3f}")
    num("cavMirrorSixtyFour", f"{cav[('cavity_2d_64', 'FSR-mirror')][32]:.3f}")
    for run, tag in (("cavity_2d", "ThirtyTwo"), ("cavity_2d_64", "SixtyFour")):
        for lab, lt in (("RSR", "Rsr"), ("PODR", "Podr"), ("FSR-mirror", "Mirror")):
            num(f"cav{lt}{tag}Five", sci(s2t(run, lab, 0.05)))
        num(f"cavPodrExt{tag}Two", sci(s2t(run, "PODR", 0.02, "test_extrap")))
    num("cavPodrThirtyTwoTwo", sci(s2t("cavity_2d", "PODR", 0.02)))
    num("cavRsrThirtyTwoTwo", sci(s2t("cavity_2d", "RSR", 0.02)))
    num("burgersPodrTwo", sci(s2t("burgers_1d_killtest", "PODR", 0.02)))
    # hardware
    for be in sorted(p.name for p in (D / "qpu").iterdir()):
        s = qpu(be)
        raw = json.loads((D / "qpu" / be / "raw.json").read_text())
        tag = "Fez" if "fez" in be else ("Marrakesh" if "marrakesh" in be else be.replace("ibm_", "").capitalize())
        num(f"job{tag}", s["job_id"])
        num(f"usage{tag}", str(s["usage"]))
        num(f"cal{tag}", str(s["calibration_time"])[:16])
        num(f"shotsHw{tag}", f"{s['shots']:,}".replace(",", "{,}"))
        num(f"circuitsHw{tag}", str(len(raw["circuits"])))
        for n in sorted(s["readout_curves"]):
            c = s["readout_curves"][n]
            nt = {"2": "Two", "3": "Three"}[n]
            for meth, kind, lt in (("paper", "hardware", "Pub"), ("hybrid", "hardware", "Hyb"), ("difference", "hardware", "DiffRaw"),
                                   ("difference", "hardware_rescaled", "DiffResc"), ("RSR", "hardware", "Rsr"), ("difference", "ideal", "DiffIdeal")):
                num(f"hw{tag}{nt}{lt}", f"{c[kind][meth][-1]:.3f}")
        comp = s["compaction"]
        for tr, tt in (("QFT", "Qft"), ("Hadamard", "Had")):
            r7 = next(x for x in comp if x["n"] == 7 and x["transform"] == tr)
            num(f"comp{tag}{tt}Seven", f"{r7['measured_mass']:.2f}")
            num(f"gates{tt}Seven", str(r7["two_qubit"]))
    res = qpu("ibm_fez")["resources"]
    for n, nt in ((3, "Three"), (4, "Four")):
        for circ, ct in (("magnitude", "Mag"), ("shift", "Shift")):
            for ext, et in (("even", "Even"), ("mirror", "Mirror")):
                num(f"gates{ct}{et}{nt}", str(next(r["two_qubit"] for r in res if r["n"] == n and r["circuit"] == circ and r["extension"] == ext)))
    prov = json.loads((D / "hpc" / "burgers_1d_killtest" / "provenance.json").read_text())
    num("gitCommit", (prov.get("git_commit") or "unknown")[:7])
    lines = ["% Generated by make_figures.py from paper/data. Do not edit by hand."]
    lines += [rf"\newcommand{{\{k}}}{{{v}}}" for k, v in sorted(NUM.items())]
    (HERE / "numbers.tex").write_text("\n".join(lines) + "\n")


def main() -> None:
    fig_error_vs_shots()
    fig_grid_scaling()
    fig_estimator_gain()
    fig_learned()
    dev, n = fig_error_model()
    cav = fig_cavity()
    fig_hardware()
    fig_compaction()
    tab_shots()
    tab_gates()
    tab_estimators()
    numbers(dev, n, cav)
    print(f"{len(list(FIG.glob('*.pdf')))} figures, {len(NUM)} numbers -> {HERE}")


if __name__ == "__main__":
    main()
