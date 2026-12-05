# Methods

This document is the mathematical reference for the code. Every statement here is checked by a unit test (file named in brackets).

## 1. Problem

A quantum PDE solver leaves the normalised solution `|psi> = f / ||f||` on `n` qubits, `N = 2^n` grid points (row-major for 2D). `||f||` is assumed known, as in FSR [Huang et al., arXiv:2507.20599] and PODR [Ichiki et al., arXiv:2605.27915]. A **readout** turns `S` shots into an estimate `f_hat`. The figure of merit is the relative error `eps = ||f - f_hat|| / ||f||` (equal to the state error used by PODR) at a fixed total `S`, counting **every** shot of **every** circuit.

## 2. Transforms

Qubit `q` is bit `q` of the index (Qiskit convention). The AIQT circuit has the gate pattern of Qiskit's `QFT` (with swaps):

```
for j = n-1..0:  H(j);  for m = j-1..0:  CP(phi[j,m]) on (m, j)
bit reversal (swaps)
[tier pair_local only] RY(beta_q) on every qubit
```

| tier | parameters | `phi[j,m]` | source |
| --- | --- | --- | --- |
| `global` | 1 (`theta`) | `(theta/2pi) * pi/2^(j-m)` | AIQT, Budiutama et al., PRA (2025), arXiv:2508.14418 |
| `distance` | `n-1` | `alpha_(j-m) * pi/2^(j-m)` | this work |
| `pair` | `n(n-1)/2` | `alpha_(j,m) * pi/2^(j-m)` | this work |
| `pair_local` | `n(n-1)/2 + n` | as `pair`, plus output `RY` | this work |

`theta = 2pi` (all `alpha = 1`) is the QFT, `U|x> = N^-1/2 sum_k e^{2 pi i x k / N}|k>`; `theta = 0` is the bit-reversed Walsh-Hadamard transform. All tiers cost the same two-qubit gates as the QFT. [`test_transforms.py::test_qft_point_is_dft`, `test_hadamard_point_is_bit_reversed_walsh`, `test_circuits.py`]

**Lemma (flat magnitudes).** Without the `RY` layer every AIQT is a complex Hadamard matrix: `|U_kx| = N^-1/2` for all `k, x`. *Proof:* each `H` maps a basis state to an equal-magnitude superposition on its qubit, the controlled phases are diagonal and unimodular, and swaps permute. Hence no AIQT row can be spatially localised; for features whose position varies across the data set (a moving shock), the family cannot do better than a delocalised basis such as Fourier. This is the structural reason behind the week-5 pilot result. [`test_flat_magnitude_without_local_layer`]

**Even extension** (FSR step 1). One ancilla becomes the MSB; `g_i = psi_i` (`i < N`), `g_{N+i} = psi_{(N-i) mod N}`, divided by `sqrt 2`. Its DFT is real. Circuit: `H(a)`, CNOT fan-out from `a`, `a`-controlled incrementer. It assumes `f(0) = f(L)` (periodic or homogeneous Dirichlet data): otherwise the extended sequence `..., f_{N-1}, f_0, f_{N-1}, ...` has a one-point spike at `i = N`, which no low-frequency block can represent. [`test_even_extension_*`]

**Mirror extension** (this work). `g_i = psi_i`, `g_{2N-1-i} = psi_i`, divided by `sqrt 2`. Circuit: `H(a)` and the CNOT fan-out only (`x -> N-1-x`), i.e. FSR's extension **without the controlled incrementer**. The sequence is continuous for any `f`. After the QFT the coefficients are `c_k = e^{-i pi k / 2N} * DCT-II(f)_k / (2 sqrt N)`; the phase is linear in `k`, so single-qubit phase gates `P(pi 2^q / 2N)` on each output qubit `q` make them exactly real (a quantum DCT-II, cf. Klappenecker and Rötteler for quantum cosine transforms). Real coefficients mean one shift circuit, as for FSR. [`test_mirror_extension_gives_dct2`, `test_mirror_fsr_full_block_is_exact_and_beats_even_on_nonperiodic`, `test_mirror_transform_block_and_shift`]

## 3. Block readout (FSR and AIQT-R)

Let `E` be the extension (or identity), `U` the transform, and `B` the block of the first `M` output indices (top `n - log2 M` qubits equal to 0; per dimension in 2D, tensor product). Block coefficients: `c = A psi` with `A = P_B U E` (complex, `M x N`).

**Shift circuit** (LCU with reference `r = M^-1/2` on `B`):

```
a: |+> ; a=0: [prep psi; E; U] ; a=1: [H on the low log2(M) qubits] ; [S(a) for the imaginary shift] ; H(a)
P(a=0,k) = |c_k + s r_k|^2 / 4,   P(a=1,k) = |c_k - s r_k|^2 / 4,   s in {1, i}
```

[`test_circuits.py::test_transform_block_and_shift_postprocessing`]

**Estimators.**

* *Paper (FSR):* magnitude circuit `d_k = sqrt(p_k)`; shift circuit `e_k = sqrt(P(0,k))`; `g = 2e - d - M^-1/2`; `c_k = sgn(g_k + delta) d_k`, `delta = 2 / sqrt(N_sum)` (their Remark 4), equal shots per circuit (their experiments). Real coefficients only.
* *Hybrid estimator (this work):* magnitudes `d_k` from the magnitude circuit, signs from `P(0,k) - P(1,k)` of the shift circuit; same circuits and shot split as the paper estimator. Hardware noise shrinks `P(0,k) - P(1,k)` but rarely flips its sign, while the magnitude circuit is shallow.
* *Two-outcome (Hadamard-test) estimator:* `Re c_k = sqrt(M) (P(0,k) - P(1,k))`, and `Im c_k` from the imaginary shift. Unbiased; no magnitude circuit; no sign threshold. Using both ancilla outcomes is standard for Hadamard tests; the contribution here is its use in FSR-type readout and the error model below. [`test_difference_estimator_is_unbiased`]

**Variance.** With `P0 + P1 = (|c_k|^2 + 1/M)/2` and `P0 - P1 = Re(c_k)/sqrt(M)`:

```
Var[Re c_k] = (M |c_k|^2 + 1 - 2 Re(c_k)^2) / (2 S_re)     (same for Im with S_im)
```

**Neyman allocation.** With reconstruction matrix `R` (`f_hat = ||f|| R y`), shot noise is `W_re/S_re + W_im/S_im` with `W_x` the squared column norms of `R` for the Re/Im parts; it is minimised by `S_x ∝ sqrt(W_x)`. Real transforms put all shots in one circuit automatically.

**Reconstruction.**

* FSR-paper: Eq. (4) on the grid, `psi_j = N^-1/2 (c_0 + 2 sum_{k>=1} c_k cos(pi k j / N))` (tensor product in 2D). [`test_fsr_paper_reconstruction_is_eq4`]
* Everything else: Tikhonov least squares, `R = Rr^T (Rr Rr^T + lambda I)^-1`, `Rr = [Re A; Im A]`, `lambda = 1e-4`. It differs from Eq. (4) only at `x = 0`, where the extension places two amplitudes.

**Error model.** `eps^2 ≈ eps_trunc^2 + sum_i Var[y_i] ||R_{:,i}||^2`, multinomial covariances neglected. It matches Monte Carlo within a few per cent. [`test_predicted_error_matches_monte_carlo`]

## 4. Training (AIQT-R)

```
L(params) = mean_train || psi - R(params) Rr(params) psi ||^2  +  (sqrt(W_re) + sqrt(W_im))^2 / S_ref
```

The second (noise-aware) term is the Neyman-allocated shot noise at a reference budget `S_ref`; omit it for truncation-only training. Adam, cosine schedule, restarts at the QFT point, the Hadamard point and random points; the best trajectory point is kept per restart and the best validation loss across restarts. The QFT is always a candidate, so a trained transform is never worse than the QFT on the training objective. [`test_training_never_worse_than_qft`]

## 5. Baselines

* **RSR:** Z-basis sampling, `f_k = ||f|| sqrt(p_k)` (positive fields). Error ≈ `sqrt(N / 4S)`. [`test_rsr_error_scaling`]
* **PODR:** SVD of normalised training snapshots; one Hadamard test per mode, `c_i = 2 p0 - 1`, shots split equally. Mode encoding is assumed exact (PODR's best case; the real method adds MPS encoding error). Shot noise grows as `n_b^2 / S` because each mode has its own circuit. [`test_podr_exact_projection_and_shot_split`]

## 6. Benchmark protocol (pre-registered)

1. Hyper-parameters (block size `M`, POD modes) are chosen **per shot budget on the validation split**.
2. Test and extrapolation splits are evaluated with fresh seeds (`repeats` readouts per snapshot).
3. `S(eps)` is interpolated on the monotone envelope of the mean error (log-log).
4. **Seeding:** each method's random draws depend on its position in the config's method list. New methods are appended at the end so that earlier results reproduce bit for bit.
5. **Kill test:** `ratio = min_FSR S(eps) / S_AIQT-R(eps)` on the Burgers test split at `eps = 0.02`; pass iff `ratio >= 1.5`. The FSR set includes the paper estimator, the paper estimator with least-squares reconstruction, and the two-outcome estimator, so the test isolates the transform.

## 7. Resource accounting

| method | circuits per readout | needs controlled state prep | offline classical stage |
| --- | --- | --- | --- |
| RSR | 1 | no | none |
| FSR-paper | 2 (magnitude + shift) | yes (shift) | none |
| FSR-diff | 1 (shift) | yes | none |
| FSR-mirror | 1 (shift); extension without the controlled incrementer | yes | none |
| AIQT-R | 1 (real) or 2 (complex) | yes | training on snapshots |
| PODR | `n_b` Hadamard tests | yes | SVD + MPS encoding |

Transpiled two-qubit-gate counts are produced by `circuits.two_qubit_count` and in the QPU notebook. Amplitude encoding stands in for the PDE solver everywhere; its cost is common to all methods and is reported separately.

## 8. Hardware study (`hardware_experiment.py`, `scripts/run_qpu.py`)

All circuits go into **one** Runtime job (same calibration, back to back). (A) Magnitude circuits for the QFT, Hadamard and learned AIQT at 4–7 qubits: probability in the block, ideal vs measured. (B) For 3 test snapshots at 2 and 3 data qubits: RSR, the mirror-extension magnitude circuit and the shift circuit, each run with the full shot count. Every shot is stored, so for each budget `S` the estimators use random subsamples without replacement: two-outcome uses `S` shift shots; sign rule and hybrid use `S/2` magnitude plus `S/2` shift shots; RSR uses `S` shots. Noiseless curves apply the same estimators to simulated draws. Subsamples near the full count overlap, so their spread understates the uncertainty at the largest `S`. Norm rescaling (using the known `||f||`) is reported separately from raw results. (C) Even vs mirror extension, transpiled only. On IBM Fez the mirror extension needs 4–5× fewer two-qubit gates (magnitude circuit, 3 data qubits: 101 → 24; shift circuit: 909 → 278).

Counts-based hardware estimators are checked against the simulation model on exact noiseless circuit statistics [`test_hardware_estimators_on_noiseless_counts_match_model`].

## 9. Limitations

* The solver is not simulated; every method reads the exact solution state.
* The cavity generator is first-order upwind; publication figures should use converged external data (`pde: external`).
* Hardware experiments are validations at 3–6 qubits, not demonstrations of advantage.
