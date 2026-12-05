# Research plan, kill test and decision log

**Project.** Learned-transform (AIQT) readout for quantum PDE solvers vs RSR / FSR / PODR.
**Duration.** 12 weeks, from 7 Dec 2026. **QPU budget.** 10 minutes (IBM Quantum). **Compute.** Institute HPC (Slurm).

## Hypothesis and kill test (pre-registered 3 Dec 2026)

*H1.* An AIQT trained offline on solution snapshots reads out Burgers-shock solutions with at least 1.5× fewer shots than the best FSR variant at 2% relative L2 error.

*Kill test (week 5).* `configs/burgers_1d_killtest.yaml`, interpolation test split, `eps = 0.02`, ratio `min_FSR S(eps) / S_AIQT-R(pair+ext)(eps) >= 1.5`. Baselines: FSR with the paper's estimator and Eq. (4), FSR with the paper's estimator and least squares, FSR with the two-outcome estimator. Hyper-parameters chosen on validation data only. Five independent seeds (`hpc/04_seeds_array.sbatch`); the kill test passes only if the median ratio over seeds is at least 1.5.

## 12-week plan

| Weeks | Work | Output | Gate |
| --- | --- | --- | --- |
| 1 | Install on HPC; `pytest`; smoke run; reproduce FSR figures (f1, f2 of Huang et al.) with `FSR-paper` | FSR reproduction plot | FSR RMSEs within ~20% of the paper's Table values |
| 2 | Full datasets (all configs) on HPC; PODR reproduction on cavity | `data/*.npz` | cavity centre-line vs Ghia et al. (1982) |
| 3–4 | Kill-test benchmark, 5 seeds; training diagnostics (restarts, learned phases) | `results/burgers_1d_killtest*/` | none |
| **5** | **Kill test decision** | `KILL_TEST.md` | **pass: H1 track; fail: pivot** |
| 6–7 | Pass: error bound, 2D cavity, extrapolation. Pivot: see below | figures 1–4 | |
| 8–9 | Grid scaling (N = 1024), advection-diffusion control, ablations (tier, extension, estimator, Neyman split, ridge) | figures 5–6 | |
| 10 | QPU run (notebook), within 10 min | `results/qpu/<stamp>_qpu/` | estimate < 540 s before submission |
| 11 | Write paper (`paper/main.tex`); internal review by one faculty member | draft | every number traceable to a results file |
| 12 | Code release (tag v1.0, Zenodo DOI), arXiv (quant-ph), journal submission | arXiv ID | references verified by hand |

## Pivot (if the kill test fails)

The pivot paper is *"Readout for quantum PDE solvers under equal shot budgets: estimators, error models, and the limits of learned flat transforms."* It needs no new method to be useful, and every claim in it is already testable with this code.

0. **Status:** kill test failed on 3 Dec 2026 (`docs/hpc_results_2026-12-03.md`). The paper's contributions are items 1–7.
1. **Estimator result.** The two-outcome (Hadamard-test) estimator vs FSR's sign rule: shots to reach each target error, across all benchmarks and seeds. Report the ratio with seed-to-seed spread. Include where the sign rule wins (low shots, large `M`: its square-root thresholding suppresses noise in small coefficients).
2. **Error model.** Closed-form shot-noise variance and Neyman allocation; predicted vs Monte Carlo error (figure `predicted_vs_measured`).
3. **Negative result with a reason.** Flat-magnitude lemma: AIQTs are complex Hadamard matrices, so they cannot localise features whose position varies; learning returns to the QFT. Show learned phase multipliers (figures `phases_*`).
4. **Regime map.** When does learning help? Pilot lead: on small grids (N = 32–64, M = 8) the learned transform moves to the Hadamard (coarse-graining) end, with fewer two-qubit gates and better noise robustness. Map the learned optimum vs `N / M` and vs hardware noise (add a gate-count or noise term to the training loss).
5. **PODR scaling.** Hadamard-test-per-mode readout has shot noise `~ n_b^2 / S` vs `~ M / S` for block methods; quantify the crossover.
6. **Hardware.** Experiments A and B from the notebook.
7. **Mirror extension.** FSR's even extension needs `f(0) = f(L)`; for wall-bounded flows (cavity) it caps accuracy. The mirror (DCT-II) extension removes the condition and the controlled incrementer. Report truncation and shots for both on the cavity at 32×32 and 64×64, and the two-qubit-gate saving of dropping the incrementer.

## Decision log

| Date | Decision | Reason |
| --- | --- | --- |
| 3 Dec 2026 | FSR-paper uses Eq. (4) and `delta = 2/sqrt(N_sum)` exactly as published | faithfulness; least-squares variant added separately to isolate effects |
| 3 Dec 2026 | Training keeps the best trajectory point, QFT always a candidate | an early pilot showed trained transforms drifting below the QFT start |
| 3 Dec 2026 | Neyman shot allocation between Re/Im circuits | the equal split penalised nearly real transforms |
| 3 Dec 2026 | Reduced pilot kill test: ratio 1.01 (FAIL); estimator gain 1.6x; full HPC run decides | `docs/pilot_results.md` |
| 3 Dec 2026 | Full HPC kill test: FAIL (main 1.00; seeds 0.98–1.03). Pivot to the benchmark paper | `docs/hpc_results_2026-12-03.md` |
| 3 Dec 2026 | Cavity failure of FSR/AIQT diagnosed: even extension needs f(0)=f(L). Added mirror (DCT-II) extension: no endpoint condition, no controlled incrementer | truncation 0.259 -> 0.067 at 16x16 (32x32 cavity) |
| 3 Dec 2026 | N=1024 extrapolation gap explained as model-selection artifact (validation picks M=32 vs 64), not overfitting | learned transform = QFT exactly |
| 3 Dec 2026 | Kill-test definition (candidate, baselines) left unchanged; mirror variants reported alongside and appended at the end of method lists | pre-registration; reproducibility |
| 4 Dec 2026 | Mirror reruns reproduce all earlier numbers exactly; learned AIQT+mirror leaves the QFT but generalises worse | `docs/hpc_results_2026-12-03.md` §6 |
| 5 Dec 2026 | Seed spread computed; estimator gain at 2% = 3.05 [2.19–3.72]; at N=256 RSR beats block readout at 1% -> add N=4096 grid point | §7; `configs/burgers_1d_n12.yaml` |
| 5 Dec 2026 | N=4096 confirms grid-size independence (1.25e5/1.25e5/1.30e5 shots at N=256/1024/4096) | `docs/hpc_results_2026-12-03.md` §8 |
| 5 Dec 2026 | QPU time no longer limited: hardware study redesigned as ONE job (all circuits back to back); estimators compared on hardware; hybrid estimator added; rehearsal shows sign rule flips signs under noise | `scripts/run_qpu.py` |
| 3 Dec 2026 | QPU readout experiment at 3 data qubits | 4 qubits needs ~320 two-qubit gates (controlled state preparation); fake-Fez error 0.42 raw vs 0.05 norm-rescaled at 3 qubits |

## Pilot results (sandbox, 2 CPUs, reduced sizes; to be replaced by HPC runs)

See `docs/pilot_results.md`.
