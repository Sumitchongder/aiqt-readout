"""Run the whole hardware study in one go (one Runtime job, all circuits back to back).

    python scripts/run_qpu.py --mode simulate                 # rehearsal on a noisy fake backend (free)
    python scripts/run_qpu.py --mode qpu                      # least-busy IBM backend
    python scripts/run_qpu.py --mode qpu --backend ibm_fez    # a specific backend
    python scripts/run_qpu.py --mode qpu --resume <job id>    # collect a job submitted earlier

Outputs go to results/qpu/<timestamp>_<mode>/ : REPORT_QPU.md, summary.json, raw.json
(job ID, usage, layouts), shots.npz (every measured shot), isa_circuits.qpy, figures.
"""

import argparse
import logging

from aiqt_readout.hardware_experiment import HWConfig, run

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--mode", choices=["simulate", "qpu"], default="simulate")
p.add_argument("--backend", default=None)
p.add_argument("--shots", type=int, default=100_000)
p.add_argument("--snapshots", type=int, default=3)
p.add_argument("--repeats", type=int, default=50, help="subsamples per shot budget in the analysis")
p.add_argument("--resume", default=None, help="job ID of an already submitted job (qpu mode)")
p.add_argument("--no-twirling", action="store_true")
p.add_argument("--no-dd", action="store_true")
a = p.parse_args()

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
cfg = HWConfig(
    mode=a.mode,
    backend=a.backend,
    shots=a.shots,
    n_snapshots=a.snapshots,
    subsample_repeats=a.repeats,
    twirling=not a.no_twirling,
    dynamical_decoupling=not a.no_dd,
)
cfg.shot_grid = [s for s in (1000, 3000, 10_000, 30_000, 100_000) if s <= cfg.shots] or [cfg.shots]
summary = run(cfg, resume_job=a.resume)
report = f"{summary['out']}/REPORT_QPU.md"
print(open(report).read())
print(f"Everything saved in {summary['out']}")
