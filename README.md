# aiqt-readout

**Learned-transform readout for quantum PDE solvers, benchmarked against RSR, FSR and PODR under equal shot budgets.**

[![CI](https://github.com/Sumitchongder/aiqt-readout/actions/workflows/ci.yml/badge.svg)](https://github.com/Sumitchongder/aiqt-readout/actions/workflows/ci.yml)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

Reading a solution out of a quantum computer is a bottleneck for quantum PDE solvers. Fourier-space readout (FSR) reads it in a fixed Fourier basis, and POD readout (PODR) in a basis learned from snapshots. This repository asks whether an **adaptive interpolating quantum transform (AIQT)**, which has the QFT's gate pattern but trainable phases, can be trained offline to read the solution with fewer shots. It answers with a pre-registered kill test, an analytic shot-noise model and hardware runs on IBM Quantum.

> **Status (3 Dec 2026). Kill test: FAIL (full HPC run, 5 seeds: ratio 0.98–1.03; bar 1.5).** Learned AIQTs tie FSR on moving shocks; training returns the QFT. The flat-magnitude lemma in `docs/methods.md` explains why. The project has pivoted, as pre-registered, to a benchmark paper with these results:
> * the two-outcome (Hadamard-test) estimator needs **2.2–13×** fewer shots than FSR's published estimator at 2% error (up to 36× on extrapolation);
> * block-readout cost is **independent of grid size** (1.25e5, 1.25e5, 1.30e5 shots at N = 256, 1024, 4096), while RSR's grows ∝ N (20× more than block readout at N = 4096);
> * PODR wins in its home setting (cavity, 22× fewer shots than RSR) but fails to extrapolate;
> * FSR's even extension needs `f(0) = f(L)`, which wall-bounded flows violate. A **mirror (DCT-II) extension**, added here, removes that condition and the controlled incrementer.
>
> Details: [`docs/hpc_results_2026-12-03.md`](docs/hpc_results_2026-12-03.md).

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
pytest -q                                                    # 56 tests, ~2 min
```

## Reproduce

```bash
aiqtr all configs/smoke.yaml                     # 1 minute end-to-end check
aiqtr all configs/burgers_1d_killtest.yaml       # week-5 kill test (run on HPC)
aiqtr all configs/advdiff_1d.yaml                # smooth control problem
aiqtr all configs/burgers_1d_n10.yaml            # grid scaling, N = 1024
aiqtr all configs/burgers_1d_n12.yaml            # grid scaling, N = 4096 (baselines only)
aiqtr all configs/cavity_2d.yaml                 # 2D lid-driven cavity, 32 x 32
aiqtr all configs/cavity_2d_64.yaml              # 2D lid-driven cavity, 64 x 64
```

Each run writes `results/<name>/`: `benchmark.json`, `benchmark.csv`, `REPORT.md` (shots to reach each target error), `KILL_TEST.md`, `provenance.json` (git commit, versions, host, Slurm job) and `figures/`. Override any setting from the command line: `aiqtr all CONFIG --set bench.repeats=30 dataset.seed=3`.

## Methods compared

| Label | Transform | Estimator | Reconstruction | Offline data |
| --- | --- | --- | --- | --- |
| `RSR` | none | sampling | `sqrt(p)` | no |
| `FSR-paper` | even ext. + QFT | sign rule, Remark 4 of Huang et al. | Eq. (4) | no |
| `FSR-paper-lstsq` | even ext. + QFT | sign rule | least squares | no |
| `FSR-diff` | even ext. + QFT | two-outcome | least squares | no |
| `FSR-mirror` | mirror ext. + QFT + output phases (DCT-II) | two-outcome | least squares | no |
| `AIQT-R(tier[+ext])` | learned AIQT | two-outcome, Neyman split | least squares | yes |
| `PODR` | POD modes (ideal encoding) | Hadamard test per mode | modal sum | yes |

Definitions, variances and proofs are in [`docs/methods.md`](docs/methods.md).

## Hardware

`python scripts/run_qpu.py --mode qpu` (or `notebooks/qpu_execution.ipynb`) submits the whole hardware study as **one Runtime job**, so all experiments run back to back on the same calibration: (A) energy compaction at 4–7 qubits, (B) RSR vs FSR-mirror read out with the published sign rule, the hybrid and the two-outcome estimators at 2–3 data qubits, with every shot stored for error-vs-shots curves, and (C) two-qubit-gate counts of the even vs mirror extension. Use `--mode simulate` first: it is free and runs the identical pipeline on a noisy fake backend.

## Conventions

Little-endian qubit order (qubit `q` = bit `q`), as in Qiskit. 2D fields are row-major arrays indexed `[y, x]`. The solution norm is assumed known, as in FSR and PODR.

## Citing

See [`CITATION.cff`](CITATION.cff). The methods build on Budiutama et al., *Phys. Rev. A* (2025), arXiv:2508.14418 (AIQT), Huang et al., arXiv:2507.20599 (FSR) and Ichiki et al., arXiv:2605.27915 (PODR).

## License

Apache-2.0.
