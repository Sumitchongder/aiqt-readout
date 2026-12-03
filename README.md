# aiqt-readout

**Learned-transform readout for quantum PDE solvers, benchmarked against RSR, FSR and PODR under equal shot budgets.**

[![CI](https://github.com/Sumitchongder/aiqt-readout/actions/workflows/ci.yml/badge.svg)](https://github.com/Sumitchongder/aiqt-readout/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

Reading a solution out of a quantum computer is a bottleneck for quantum PDE solvers. Fourier-space readout (FSR) reads it in a fixed Fourier basis, and POD readout (PODR) in a basis learned from snapshots. This repository asks whether an **adaptive interpolating quantum transform (AIQT)**, which has the QFT's gate pattern but trainable phases, can be trained offline to read the solution with fewer shots. It answers with a pre-registered kill test, an analytic shot-noise model and hardware runs on IBM Quantum.

> **Status (week 1, 3 Dec 2026). Pilot kill test: FAIL.** On a reduced Burgers-shock pilot (N = 256, single seed), the best learned AIQT needs **1.01×** the shots of the best FSR variant to reach 2% error, well short of the 1.5× bar. Training returned the QFT exactly. The flat-magnitude lemma in `docs/methods.md` explains why: every AIQT is a complex Hadamard matrix, so it cannot localise a moving shock. What held up: the two-outcome (Hadamard-test) estimator needs **1.6×** fewer shots than FSR's published estimator at 2% error (2.1× on extrapolation), and the published estimator never reaches 1%. The analytic error model tracks Monte Carlo within ~1%. The baselines reproduce the FSR paper's published RMSEs. Details: [`docs/pilot_results.md`](docs/pilot_results.md). The full HPC runs (5 seeds, full sizes) decide; the pivot plan is in [`docs/research_plan.md`](docs/research_plan.md).

## What is in here

| Component | File | Notes |
| --- | --- | --- |
| AIQT transforms (4 tiers), even extension | `src/aiqt_readout/transforms.py` | PyTorch, differentiable; equals Qiskit's `QFT` at the QFT point to 1e-15 |
| Readout methods + shot accounting | `src/aiqt_readout/readout.py` | RSR, FSR (paper-faithful and improved), AIQT-R, PODR; analytic error model |
| Noise-aware training | `src/aiqt_readout/train.py` | truncation + Neyman-allocated shot noise |
| PDE snapshot generators | `src/aiqt_readout/pde.py` | advection-diffusion, viscous Burgers (shock), lid-driven cavity, external loader |
| Benchmark + kill test | `src/aiqt_readout/benchmark.py` | hyper-parameters chosen on validation data, never on test |
| Qiskit circuits + post-processing | `circuits.py`, `hardware.py` | verified against the NumPy model |
| Figures | `plotting.py` | PDF + PNG, single-column |
| QPU notebook | `notebooks/qpu_execution.ipynb` | dry-run by default, hard QPU-time cap, raw counts saved |
| HPC (Slurm) | `hpc/` | per the cluster guide: jobs via `sbatch`, data in `/scratch/data/$USER` |
| Paper skeleton | `paper/` | revtex4-2, PRA style |

## Install

```bash
git clone https://github.com/Sumitchongder/aiqt-readout.git
cd aiqt-readout
python -m venv .venv && source .venv/bin/activate          # Python >= 3.10
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -e ".[dev,qpu]"
pytest -q                                                    # ~50 tests, ~2 min
```

## Reproduce

```bash
aiqtr all configs/smoke.yaml                     # 1 minute end-to-end check
aiqtr all configs/burgers_1d_killtest.yaml       # week-5 kill test (run on HPC)
aiqtr all configs/advdiff_1d.yaml                # smooth control problem
aiqtr all configs/burgers_1d_n10.yaml            # grid scaling, N = 1024
aiqtr all configs/cavity_2d.yaml                 # 2D lid-driven cavity, 32 x 32
```

Each run writes `results/<name>/`: `benchmark.json`, `benchmark.csv`, `REPORT.md` (shots to reach each target error), `KILL_TEST.md`, `provenance.json` (git commit, versions, host, Slurm job) and `figures/`. Override any setting from the command line: `aiqtr all CONFIG --set bench.repeats=30 dataset.seed=3`.

## Methods compared

| Label | Transform | Estimator | Reconstruction | Offline data |
| --- | --- | --- | --- | --- |
| `RSR` | none | sampling | `sqrt(p)` | no |
| `FSR-paper` | even ext. + QFT | sign rule, Remark 4 of Huang et al. | Eq. (4) | no |
| `FSR-paper-lstsq` | even ext. + QFT | sign rule | least squares | no |
| `FSR-diff` | even ext. + QFT | two-outcome | least squares | no |
| `AIQT-R(tier[+ext])` | learned AIQT | two-outcome, Neyman split | least squares | yes |
| `PODR` | POD modes (ideal encoding) | Hadamard test per mode | modal sum | yes |

Definitions, variances and proofs are in [`docs/methods.md`](docs/methods.md).

## Hardware

`notebooks/qpu_execution.ipynb` runs (A) energy-compaction circuits at 5–6 qubits and (B) full two-outcome readouts at 3 data qubits, within a 10-minute allocation. Estimated QPU time for the default settings is about 70 s. Set `MODE = "qpu"` and `CONFIRM_QPU = True` to submit.

## Conventions

Little-endian qubit order (qubit `q` = bit `q`), as in Qiskit. 2D fields are row-major arrays indexed `[y, x]`. The solution norm is assumed known, as in FSR and PODR.

## Citing

See [`CITATION.cff`](CITATION.cff). The methods build on Budiutama et al., *Phys. Rev. A* (2025), arXiv:2508.14418 (AIQT), Huang et al., arXiv:2507.20599 (FSR) and Ichiki et al., arXiv:2605.27915 (PODR).

## License

Apache-2.0.
