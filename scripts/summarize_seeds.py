"""Seed-to-seed spread of the headline shot ratios (median and range over seeds).

Reads results/<base>_seed*/benchmark.json (the 5-seed array) and reports, per target error:
  * kill ratio      = best FSR baseline shots / AIQT-R(pair+ext) shots
  * estimator gain  = FSR-paper shots / FSR-diff shots
  * block vs RSR    = RSR shots / FSR-diff shots
Writes results/<base>_seed_summary.md.

Usage (as a job, never on the login node):
  sbatch hpc/05_script.sbatch scripts/summarize_seeds.py burgers_1d_killtest
"""

import json
import math
import sys
from pathlib import Path

import numpy as np

base = sys.argv[1] if len(sys.argv) > 1 else "burgers_1d_killtest"
runs = sorted(Path("results").glob(f"{base}_seed*/benchmark.json"))
if not runs:
    sys.exit(f"no results/{base}_seed*/benchmark.json found")

RATIOS = {
    "kill ratio (best FSR / AIQT-R(pair+ext))": (["FSR-paper", "FSR-paper-lstsq", "FSR-diff"], "AIQT-R(pair+ext)"),
    "estimator gain (FSR-paper / FSR-diff)": (["FSR-paper"], "FSR-diff"),
    "block vs RSR (RSR / FSR-diff)": (["RSR"], "FSR-diff"),
}


def fmt(v):
    if math.isnan(v):
        return "nan"
    return "inf" if math.isinf(v) else f"{v:.2f}"


lines = [f"# Seed spread: {base} ({len(runs)} seeds)", ""]
for split in ("test", "test_extrap"):
    lines += [f"## {split}", "", "| ratio | target | median | min | max | per seed |", "| --- | --- | --- | --- | --- | --- |"]
    for name, (num, den) in RATIOS.items():
        targets = json.loads(runs[0].read_text())["config"]["targets"]
        for eps in targets:
            vals = []
            for r in runs:
                s2t = json.loads(r.read_text())["shots_to_target"]
                n = min(float(s2t[m][split][str(eps)]) for m in num if m in s2t)
                d = float(s2t[den][split][str(eps)])
                # IEEE semantics: finite/inf = 0 (denominator never reached the target),
                # inf/finite = inf (numerator never reached it), inf/inf = nan (neither did).
                vals.append(n / d if not (math.isinf(n) and math.isinf(d)) else math.nan)
            v = np.array(vals, float)
            ok = v[~np.isnan(v)]
            med = fmt(float(np.median(ok))) if len(ok) else "n/a"
            lo = fmt(float(ok.min())) if len(ok) else "n/a"
            hi = fmt(float(ok.max())) if len(ok) else "n/a"
            lines.append(f"| {name} | {eps} | {med} | {lo} | {hi} | " + ", ".join(fmt(x) for x in v) + " |")
    lines.append("")
lines.append(
    "`inf`: only the denominator method reached the target; `0.00`: only the numerator did; "
    "`nan`: neither did (excluded from median/min/max). Shots are interpolated crossings of the mean-error curve."
)
text = "\n".join(lines) + "\n"
out = Path("results") / f"{base}_seed_summary.md"
out.write_text(text)
print(text)
