# Full HPC results (3 Dec 2026)

**Setting.** IITJ HPC, `test` partition (`cn20`), commit `900b6ef`. Full-size configs: Burgers 120/30/40/30 snapshots (train/val/test/extrapolation), 20 repeats; 5 independent seeds for the kill test. All 18 jobs completed with exit code 0 (N = 1024 benchmark: 1 h 40 min; all others ≤ 16 min). Raw outputs: `results/` on the cluster (copied to the laptop as `results_hpc/`).

## 1. Kill test: FAIL, robust

| run | ratio at eps = 0.02 (pass ≥ 1.5) |
| --- | --- |
| main (seed 0) | 1.00 |
| seeds 0–4 | 1.00, 1.01, 0.99, 0.98, 1.03 |

Main-run ratios at 0.05 / 0.02 / 0.01 / 0.005: 1.02 / 1.00 / 1.01 / 0.99. Decision (pre-registered): **pivot to the benchmark paper.**

## 2. Shots to reach 2% relative error (test split)

| method | Burgers N=256 | Burgers N=1024 | adv.-diff. N=256 | cavity 32×32 |
| --- | --- | --- | --- | --- |
| RSR | 1.59e5 | 6.40e5 | 1.59e5 | 6.49e5 |
| FSR-paper (published estimator, Eq. 4) | 2.73e5 | 4.34e5 | 1.54e6 | not reached |
| FSR-paper-lstsq | 3.47e5 | 2.89e5 | 7.39e5 | not reached |
| FSR-diff (two-outcome estimator) | **1.25e5** | **1.25e5** | **1.15e5** | not reached |
| AIQT-R(pair+ext) | 1.25e5 | 1.23e5 | 1.17e5 | not reached |
| AIQT-R(global), 1-parameter AIQT of Budiutama et al. | 2.04e5 | 2.05e5 | – | – |
| PODR (ideal encoding) | 7.32e5 | 7.35e5 | 7.01e5 | **2.92e4** |

"Not reached" = above the largest budget tested (1e7 shots).

## 3. Findings

1. **Estimator.** FSR-paper / FSR-diff shots at 2%: 2.2× (Burgers 256), 3.5× (Burgers 1024), 13× (advection-diffusion); at 1%: 6.9× and 7.6× on Burgers, and the published estimator does not reach 1% on advection-diffusion. On the extrapolation split at 2%: 2.4×, 1.9×, 36×.
2. **Grid-size independence.** FSR-diff needs 1.25e5 shots at both N = 256 and N = 1024, while RSR grows 4× (1.59e5 → 6.40e5), as the theory predicts (`~M/S` vs `~N/4S`). Block readout is 5.1× cheaper than RSR at N = 1024 and only 1.3× at N = 256.
3. **Learned AIQT (moving shocks).** Ties FSR-diff on every split, target, seed and grid size. Training lands exactly on the QFT whenever the even extension is used (`REPORT.md`, "Learned transforms"). Without extension, at large block sizes, it lands on the Hadamard point: complex QFT coefficients need two shift circuits, so a real transform wins on noise.
4. **PODR.** Best by far in its home setting: cavity at 2.9e4 shots, 22× fewer than RSR. Worst outside it: 7.3e5 on Burgers (moving shock) and 5.9e6 on cavity extrapolation (Re outside the training range), 8.6× *more* than RSR.

## 4. Diagnoses

**(a) Cavity: FSR and AIQT never reach 5%.** Truncation error (infinite shots) stalls at 0.25–0.26 even with 16×16 of 32×32 modes. FSR's even extension assumes `f(0) = f(L)` (stated in Huang et al.). The cavity's `u_x` is about 0.8 under the lid and about 0 at the bottom, so the extension inserts a one-row spike that no low-frequency block can represent. Fix tested in this repo: the **mirror (DCT-II) extension**, which has no endpoint condition and drops FSR's controlled incrementer from the circuit (`docs/methods.md`). Sandbox result: truncation at 16×16 falls from 0.259 to 0.067 (FSR-mirror) and 0.057 (learned AIQT + mirror). It is still above 5% at 32×32, because the lid boundary layer needs many modes.

Sandbox 64×64 run (`configs/cavity_2d_64.yaml`, 10 repeats; to be repeated on the HPC). Shots to reach 5%: PODR 1.0e3, RSR 4.2e5, FSR-mirror 1.65e6, even-extension FSR never (its truncation is 0.19 even at 32×32 modes; mirror: 0.030). At 1e3–1e4 shots FSR-mirror has lower error than RSR (0.45 vs 0.70 at 1e3), but RSR wins from about 3e4 shots on. Conclusion: for wall-bounded flows, the mirror extension is necessary for any Fourier-type block readout. Even with it, block readout only pays off at grids much finer than 64×64 (PODR's paper uses 256×256), while PODR dominates in-distribution. 2D AIQT training is not run at 64×64: each step solves a dense (2M²)×(2M²) system, which is too slow at M = 32 (future work: a separable objective).

**(b) N = 1024 extrapolation, learned AIQT 2.6× worse than FSR-diff at 2%.** Not overfitting: the learned transform is exactly the QFT for M ≥ 16, with truncation errors identical to FSR-diff. At 1e6 shots the validation split picked M = 64 for FSR-diff and M = 32 for AIQT-R (a near-tie). On the extrapolation split M = 32 has truncation 0.0228 > 0.02, which produces the gap. It is a model-selection artifact on a coarse shot grid; the paper should show full curves, not only interpolated crossings.

## 5. Fidelity checks (job 605945)

`scripts/reproduce_fsr.py` reproduces the published RSR RMSEs of Huang et al. to < 1% (8.854e-3 vs 8.934e-3; 2.148e-2 vs 2.145e-2). FSR medians match their single runs (f2: 1.58e-2 vs 1.63e-2; f1: 3.2e-3 vs 2.6e-3). Heavy tails come from sign errors, which they describe.

## 6. Reruns with the mirror extension (4 Dec 2026, update 2)

Every method present in the first run reproduced its shots-to-target values exactly (same cluster, same seeds). New methods, shots to 2% (test / extrapolation):

| study | FSR-diff | FSR-mirror | AIQT-R(pair+mirror) |
| --- | --- | --- | --- |
| Burgers N=256 | 1.25e5 / 1.23e6 | 1.24e5 / 4.89e5 | 1.26e5 / not reached |
| advection-diffusion | 1.15e5 / 1.30e5 | 1.17e5 / 1.41e5 | 1.18e5 / 1.36e5 |
| cavity 32×32 | not reached | not reached | not reached |
| cavity 64×64 (5%) | not reached | 1.65e6 | – |

* On periodic data, mirror ≈ even extension, as expected.
* AIQT-R(pair+mirror) lands *away* from the QFT (multipliers deviate by 0.7–1.0) at almost the same validation loss. The loss landscape is flat around the QFT. Off-QFT optima generalise worse: on Burgers extrapolation it does not reach 2%, while FSR-mirror does (4.9e5).
* Cavity 32×32: learning with the mirror extension lowers the validation loss 7× relative to the even-extension QFT (1.07e-2 vs 7.88e-2 at 16×16). This is the only data set where learning clearly helps (fixed geometry), but not enough to reach 5%.

## 7. Seed spread (5 seeds, `scripts/summarize_seeds.py`)

Median [min–max] over seeds, Burgers N=256:

| ratio | target | test | extrapolation |
| --- | --- | --- | --- |
| kill ratio (best FSR / AIQT-R) | 2% | 1.00 [0.98–1.03] | 1.00 [0.80–1.01] |
| estimator gain (FSR-paper / FSR-diff) | 2% | 3.05 [2.19–3.72] | 3.59 [2.43–4.67] |
| estimator gain | 1% | 6.22 [3.32–∞] (published estimator fails in 1/5 seeds) | ∞ (published estimator never reaches 1%) |
| block vs RSR (RSR / FSR-diff) | 5% | 2.31 [2.11–2.49] | 0.80 [0.71–1.31] |
| block vs RSR | 2% | 1.19 [1.09–1.27] | 0.21 [0.13–0.43] |
| block vs RSR | 1% | 0.67 [0.60–0.89] | 0.25 [0.21–0.29] |

**Nuance for the paper.** At N = 256 block readout beats RSR only at low accuracy. At 1% (test) and at 2% on extrapolation, RSR is cheaper, because a sharp shock needs many retained modes while RSR's cost `~N/4S` is still small at N = 256. Block readout's advantage comes from its N-independence: it is 5.1× cheaper than RSR at N = 1024 at 2%. `configs/burgers_1d_n12.yaml` (N = 4096) adds the third grid point.

## 8. Third grid size: N = 4096 (5 Dec 2026, `configs/burgers_1d_n12.yaml`)

| method | 5% | 2% | 1% | 0.5% |
| --- | --- | --- | --- | --- |
| RSR | 4.12e5 | 2.56e6 | not reached | not reached |
| FSR-paper | 2.17e4 | 2.98e5 | 2.29e6 | not reached |
| FSR-diff | 1.04e4 | 1.30e5 | 7.92e5 | 3.88e6 |
| FSR-mirror | 1.09e4 | 1.29e5 | 7.83e5 | 3.93e6 |
| PODR | 3.82e4 | 9.42e5 | not reached | not reached |

**Grid-size independence over a 16× range.** FSR-diff shots to 2%: 1.25e5 (N=256), 1.25e5 (N=1024), 1.30e5 (N=4096). RSR: 1.59e5, 6.40e5, 2.56e6 (∝ N). At N = 4096 block readout beats RSR at every accuracy: 20× at 2%, and RSR does not reach 1% within 1e7 shots. On extrapolation at 2%: FSR-diff 1.15e6 vs RSR 2.56e6. The small-N exception (RSR wins at 1% for N = 256, §7) disappears as N grows.
