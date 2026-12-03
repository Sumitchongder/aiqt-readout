# Pilot results (3 Dec 2026)

**Setting.** Sandbox, 2 CPUs. `configs/burgers_1d_killtest.yaml` at reduced size: 60 / 15 / 20 / 15 snapshots (train / val / test / extrapolation) and 6 repeats instead of 120 / 30 / 40 / 30 and 20. Same protocol, single seed. Raw outputs: `docs/pilot/`. **These numbers are provisional; the HPC runs (5 seeds, full sizes) replace them.**

## Kill test: FAIL (ratio 1.01 at 2% error)

| target error | AIQT-R(pair+ext) shots | best FSR shots | ratio |
| --- | --- | --- | --- |
| 0.05 | 9.98e3 | 1.05e4 | 1.05 |
| 0.02 | 1.26e5 | 1.27e5 | **1.01** |
| 0.01 | 6.24e5 | 6.19e5 | 0.99 |
| 0.005 | 3.82e6 | 3.74e6 | 0.98 |

Training returned the QFT exactly (`docs/pilot/phases_AIQT-Rpairext_M16.png`): no point of the `pair` family beat the QFT start on the training objective. This is consistent with the flat-magnitude lemma (`docs/methods.md`, Sec. 2). An AIQT cannot localise a shock whose position changes with the parameters, so the delocalised Fourier basis is already optimal within the family.

## Shots to reach 2% error (test / extrapolation)

| method | test | extrapolation (nu outside training range) |
| --- | --- | --- |
| RSR | 1.58e5 | 1.60e5 |
| FSR-paper (published estimator, Eq. 4) | 1.98e5 | 2.25e6 |
| FSR-paper-lstsq | 3.14e5 | 7.28e5 |
| FSR-diff (two-outcome estimator) | **1.27e5** | **1.06e6** |
| AIQT-R(pair+ext) | 1.26e5 | 1.05e6 |
| AIQT-R(global), paper's 1-parameter AIQT | 2.00e5 | 2.85e6 |
| PODR (ideal encoding) | 1.06e6 | 6.09e6 |

## What held up

1. **Estimator.** The two-outcome estimator needs 1.6× fewer shots than the published FSR estimator at 2% error on the test split (2.1× on extrapolation). The published estimator never reaches 1% error in the range tested (≤ 1e7 shots), because occasional sign errors set a floor. At very low shot counts and large `M`, the sign rule's square-root thresholding is competitive. Report both regimes.
2. **Error model.** Predicted vs Monte Carlo error: median deviation 1.2% over 100 (method, shots, split) points (`docs/pilot/predicted_vs_measured.png`).
3. **Fidelity of baselines.** `scripts/reproduce_fsr.py` reproduces the published RSR RMSEs of Huang et al. to < 1%. FSR medians match their single-run values (f2: 1.58e-2 vs 1.63e-2; f1: 3.2e-3 vs 2.6e-3), with heavy tails from sign errors.
4. **Grid size matters.** At N = 256, RSR is competitive at high shot counts (block methods need `~M/S`, RSR `~N/4S`). The advantage of block readouts appears at larger N: run `burgers_1d_n10.yaml` (N = 1024).
5. **Lead for weeks 6–9.** In the QPU-notebook rehearsal (N = 32–64, M = 8), training moved the transform to the Hadamard (coarse-graining) end. It then needed fewer two-qubit gates (37 vs 80 at 5 qubits) and kept more probability in the block under a Fez noise model (0.92 vs 0.84). Map this regime (learned optimum vs `N / M`, and with a gate-count or noise term in the loss) before claiming anything.

## What did not hold up

* Learned AIQT as a shot-saving readout for moving shocks (all four tiers): ties or loses to FSR-diff.
* PODR on this data set: Hadamard-test-per-mode noise (`~ n_b^2 / S`) and a moving shock make it the most expensive learned method here. It was designed for fixed-geometry CFD (cavity), where it should do better; test that on `cavity_2d.yaml`.
