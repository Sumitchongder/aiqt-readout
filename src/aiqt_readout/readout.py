"""Readout methods: RSR, FSR, PODR and AIQT-R, with explicit shot accounting.

Every method maps a real field ``f`` (1D vector or flattened row-major 2D
array) to an estimate ``f_hat`` using a fixed total number of shots. The
solution state is ``|psi> = f / ||f||``; ``||f||`` is assumed known (as in
FSR and PODR). All probabilities are computed exactly and then sampled with a
multinomial (or binomial) draw, which is exactly what a noiseless quantum
computer would return.

Shot-noise models for the LCU "shift" circuit
---------------------------------------------
For a block ``B`` of output indices (top qubits of each sub-register equal to
0), a reference ``r = 1/sqrt(M)`` on ``B`` and transformed coefficients
``c = U E psi``, the circuit

    ancilla |+>,  c0-[prep psi; E; U],  c1-[prep r],  H(ancilla) [, S]

gives outcome probabilities
``P(a=0, k) = |c_k + s r_k|^2 / 4`` and ``P(a=1, k) = |c_k - s r_k|^2 / 4``
with ``s = 1`` (real shift) or ``s = i`` (imaginary shift, extra S gate).
Off-block outcomes are pooled into one "discard" category, which leaves the
statistics unchanged.

Estimators
----------
* ``"paper"`` (FSR only): Huang et al. (2025): magnitude circuit
  ``d_k = sqrt(p_k)``, shift circuit ``e_k = sqrt(P(a=0,k))``,
  ``g = 2e - d - 1/sqrt(M)``, ``c_k = sgn(g_k + delta) d_k`` with
  ``delta = 2 / sqrt(N_sum)`` (their Remark 4). Shots are split equally
  between the two circuits (their experiments use N_shot1 = N_shot2).
* ``"hybrid"``: magnitudes ``d_k`` from the magnitude circuit, signs from
  ``P(0,k) - P(1,k)`` of the shift circuit (same circuits and split as "paper").
* ``"difference"``: ``Re(c_k) = sqrt(M) (P(0,k) - P(1,k))`` (and the same with
  the imaginary shift for ``Im c_k``). Unbiased, uses both ancilla outcomes,
  needs no magnitude circuit. Offered to FSR and AIQT-R alike so that the
  comparison isolates the transform.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import torch

from .transforms import (
    apply_aiqt,
    block_rows,
    extension_matrix,
    mirror_phase,
    normalize_extension,
    qft_params,
)

# ---------------------------------------------------------------------------
# results and costs
# ---------------------------------------------------------------------------


@dataclass
class CircuitCost:
    """Resource summary for one readout (one solution state)."""

    circuits: dict[str, int] = field(default_factory=dict)  # circuit name -> shots
    qubits: int = 0
    requires_controlled_prep: bool = False
    offline_classical: str = "none"

    @property
    def total_shots(self) -> int:
        return int(sum(self.circuits.values()))


@dataclass
class ReadoutResult:
    f_hat: np.ndarray
    cost: CircuitCost


def relative_l2(f: np.ndarray, f_hat: np.ndarray) -> float:
    """``||f - f_hat|| / ||f||`` (equal to the state error of PODR's Eq. (9))."""
    return float(np.linalg.norm(f - f_hat) / np.linalg.norm(f))


def _norm(f: np.ndarray) -> tuple[np.ndarray, float]:
    a = float(np.linalg.norm(f))
    return f / a, a


def _split_shots(total: int, parts: int) -> list[int]:
    base = total // parts
    out = [base] * parts
    for i in range(total - base * parts):
        out[i] += 1
    return out


def _multinomial(rng: np.random.Generator, shots: int, probs: np.ndarray) -> np.ndarray:
    p = np.clip(np.asarray(probs, dtype=float), 0.0, None)
    p = p / p.sum()
    return rng.multinomial(shots, p)


# ---------------------------------------------------------------------------
# geometry: separable transforms on d-dimensional grids
# ---------------------------------------------------------------------------


def _kron_all(mats: list[np.ndarray]) -> np.ndarray:
    out = mats[0]
    for m in mats[1:]:
        out = np.kron(out, m)
    return out


class BlockTransform:
    """Separable transform ``U = U_1 x ... x U_d`` with optional extension.

    ``dims`` lists qubits per dimension, slowest-varying first (2D: ``[ny, nx]``
    for row-major arrays indexed ``[y, x]``). ``m_keep`` lists the block size
    per dimension (powers of two). ``extend`` is ``"none"``, ``"even"`` (FSR,
    needs ``f(0) = f(L)``) or ``"mirror"`` (DCT-II type, no condition; adds the
    fixed output phase :func:`mirror_phase`); ``True``/``False`` mean
    ``"even"``/``"none"``. ``block_matrix()`` returns the complex
    ``(prod m_keep, prod 2**dims)`` matrix ``A = P_B D U E`` mapping the
    *un-extended* normalised state to its block coefficients.
    """

    def __init__(
        self,
        dims: list[int],
        tier: str,
        params: list[np.ndarray] | None,
        m_keep: list[int],
        extend,
    ) -> None:
        self.dims = list(dims)
        self.tier = tier
        self.extension = normalize_extension(extend)
        self.extend = self.extension != "none"
        self.m_keep = list(m_keep)
        self.n_ext = [d + int(self.extend) for d in self.dims]
        if params is None:
            params = [qft_params(n, tier) for n in self.n_ext]
        self.params = [np.asarray(p, dtype=float) for p in params]
        for m, n in zip(self.m_keep, self.n_ext):
            if m > 2**n or m & (m - 1):
                raise ValueError("m_keep must be a power of two not exceeding the register size")

    @property
    def qubits(self) -> int:
        return sum(self.n_ext)

    @property
    def block_size(self) -> int:
        return int(np.prod(self.m_keep))

    def axis_matrix(self, axis: int, params=None) -> torch.Tensor:
        """``(m_keep, 2**dims[axis])`` complex torch matrix for one dimension."""
        n = self.n_ext[axis]
        p = self.params[axis] if params is None else params
        m = self.m_keep[axis]
        rows = block_rows(n, self.tier, p, m)
        if self.extension == "mirror":
            rows = rows * torch.as_tensor(mirror_phase(n)[:m], dtype=rows.dtype)[:, None]
        if self.extend:
            e = torch.as_tensor(extension_matrix(self.extension, 2 ** self.dims[axis]), dtype=rows.dtype)
            rows = rows @ e
        return rows

    def block_matrix(self) -> np.ndarray:
        mats = [self.axis_matrix(a).detach().numpy() for a in range(len(self.dims))]
        return _kron_all(mats)


# ---------------------------------------------------------------------------
# readout methods
# ---------------------------------------------------------------------------


class ReadoutMethod:
    name = "base"

    def fit(self, snapshots: np.ndarray) -> ReadoutMethod:  # offline stage
        return self

    def readout(self, f: np.ndarray, shots: int, rng: np.random.Generator) -> ReadoutResult:
        raise NotImplementedError


class RSR(ReadoutMethod):
    """Real-space readout: Z-basis sampling of all qubits, ``f_k = ||f|| sqrt(p_k)``.

    Signs cannot be recovered; the benchmark fields are positive.
    """

    name = "RSR"

    def readout(self, f, shots, rng):
        shape = f.shape
        psi, a = _norm(f.ravel())
        counts = _multinomial(rng, shots, psi**2)
        f_hat = a * np.sqrt(counts / shots) * np.sign(np.where(psi == 0, 1.0, psi))
        n_q = int(round(math.log2(psi.size)))
        return ReadoutResult(f_hat.reshape(shape), CircuitCost({"z_basis": shots}, n_q))


class _BlockReadout(ReadoutMethod):
    """Shared machinery for FSR and AIQT-R (block of a separable transform)."""

    def __init__(self, transform: BlockTransform, estimator: str = "difference", ridge: float = 1e-4):
        self.t = transform
        self.estimator = estimator
        self.ridge = ridge
        self._prepare()

    def _prepare(self) -> None:
        a = self.t.block_matrix()
        self.A = a
        self.complex_mode = bool(np.linalg.norm(a.imag) > 1e-9 * np.linalg.norm(a))
        r = np.vstack([a.real, a.imag]) if self.complex_mode else a.real
        # Tikhonov-regularised least squares: f = R^T (R R^T + ridge I)^-1 y.
        # The same reconstruction is used in training (train.py), so the
        # learned transform is optimised for exactly this estimator.
        self.pinv = r.T @ np.linalg.inv(r @ r.T + self.ridge * np.eye(r.shape[0]))
        self.m = a.shape[0]
        # Neyman allocation of shots between the Re- and Im-shift circuits:
        # noise ~ W_re / S_re + W_im / S_im is minimised by S_x ~ sqrt(W_x).
        if self.complex_mode:
            w_re = float(np.sum(self.pinv[:, : self.m] ** 2))
            w_im = float(np.sum(self.pinv[:, self.m :] ** 2))
            self.frac_re = math.sqrt(w_re) / (math.sqrt(w_re) + math.sqrt(w_im))
        else:
            self.frac_re = 1.0
        self.recon = self.pinv  # reconstruction matrix y -> psi_hat (FSR may override)

    # -- probability models ------------------------------------------------
    def _shift_probs(self, c: np.ndarray, imaginary: bool) -> np.ndarray:
        r = (1j if imaginary else 1.0) / math.sqrt(self.m)
        p0 = np.abs(c + r) ** 2 / 4
        p1 = np.abs(c - r) ** 2 / 4
        rest = max(1.0 - p0.sum() - p1.sum(), 0.0)
        return np.concatenate([p0, p1, [rest]])

    def shot_split(self, shots: int) -> list[int]:
        """Shots for the Re-shift (and, in complex mode, Im-shift) circuit."""
        if not self.complex_mode:
            return [shots]
        s_re = min(max(int(round(shots * self.frac_re)), 1), shots - 1)
        return [s_re, shots - s_re]

    def _estimate_difference(self, c: np.ndarray, shots: int, rng) -> np.ndarray:
        out = []
        for i, sh in enumerate(self.shot_split(shots)):
            cnt = _multinomial(rng, sh, self._shift_probs(c, imaginary=bool(i)))
            p0 = cnt[: self.m] / sh
            p1 = cnt[self.m : 2 * self.m] / sh
            out.append(math.sqrt(self.m) * (p0 - p1))
        return np.concatenate(out)

    def _estimate_paper(self, c: np.ndarray, shots: int, rng) -> np.ndarray:
        if self.complex_mode:
            raise ValueError("the FSR 'paper' estimator requires real block coefficients")
        s1, s2 = _split_shots(shots, 2)
        mag = np.concatenate([np.abs(c) ** 2, [max(1 - np.sum(np.abs(c) ** 2), 0.0)]])
        d = np.sqrt(_multinomial(rng, s1, mag)[: self.m] / s1)
        cnt = _multinomial(rng, s2, self._shift_probs(c, imaginary=False))
        e = np.sqrt(cnt[: self.m] / s2)
        g = 2 * e - d - 1 / math.sqrt(self.m)
        # Remark 4 of Huang et al.: delta = 2 / sqrt(N_sum), N_sum = number of
        # post-selected samples (ancilla 0, index in the block).
        delta = 2.0 / math.sqrt(max(int(cnt[: self.m].sum()), 1))
        return np.where(g + delta > 0, 1.0, -1.0) * d

    def _estimate_hybrid(self, c: np.ndarray, shots: int, rng) -> np.ndarray:
        """Magnitudes from the magnitude circuit, signs from the two-outcome difference.

        Same two circuits and shot split as the paper estimator. On noisy
        hardware the deep shift circuit attenuates ``P0 - P1`` but rarely flips
        its sign, while the magnitude circuit is shallow.
        """
        if self.complex_mode:
            raise ValueError("the hybrid estimator requires real block coefficients")
        s1, s2 = _split_shots(shots, 2)
        mag = np.concatenate([np.abs(c) ** 2, [max(1 - np.sum(np.abs(c) ** 2), 0.0)]])
        d = np.sqrt(_multinomial(rng, s1, mag)[: self.m] / s1)
        cnt = _multinomial(rng, s2, self._shift_probs(c, imaginary=False))
        diff = (cnt[: self.m] - cnt[self.m : 2 * self.m]) / s2
        return np.where(diff >= 0, 1.0, -1.0) * d

    def coefficients(self, f: np.ndarray) -> np.ndarray:
        psi, _ = _norm(f.ravel())
        return self.A @ psi

    def readout(self, f, shots, rng):
        shape = f.shape
        psi, a = _norm(f.ravel())
        c = self.A @ psi
        if self.estimator == "difference":
            y = self._estimate_difference(c, shots, rng)
            circuits = dict(zip(("shift_re", "shift_im"), self.shot_split(shots)))
        elif self.estimator in ("paper", "hybrid"):
            y = self._estimate_paper(c, shots, rng) if self.estimator == "paper" else self._estimate_hybrid(c, shots, rng)
            s1, s2 = _split_shots(shots, 2)
            circuits = {"magnitude": s1, "shift_re": s2}
        else:
            raise ValueError(f"unknown estimator {self.estimator!r}")
        f_hat = a * (self.recon @ y)
        cost = CircuitCost(circuits, self.t.qubits + 1, requires_controlled_prep=True)
        return ReadoutResult(f_hat.reshape(shape), cost)

    def predicted_error(self, f: np.ndarray, shots: int) -> float:
        """Analytic RMS error: truncation + shot noise (difference estimator).

        With ``P0 + P1 = (|c_k|^2 + 1/M) / 2`` and ``P0 - P1 = Re(c_k) / sqrt(M)``,
        ``Var[Re c_k] = (M |c_k|^2 + 1 - 2 Re(c_k)^2) / (2 S_c)`` (``S_c`` = shots
        of that circuit); likewise for ``Im c_k``. Multinomial covariances between
        different ``k`` are neglected. The noise is mapped to the field by the
        reconstruction matrix.
        """
        psi, _ = _norm(f.ravel())
        c = self.A @ psi
        split = self.shot_split(shots)
        mag = self.m * np.abs(c) ** 2 + 1
        if self.complex_mode:
            var = np.concatenate([(mag - 2 * c.real**2) / (2 * split[0]), (mag - 2 * c.imag**2) / (2 * split[1])])
        else:
            var = (mag - 2 * c.real**2) / (2 * shots)
        noise = float(np.sum(var * np.sum(self.recon**2, axis=0)))
        return math.sqrt(self.truncation_error(f) ** 2 + noise)

    def truncation_error(self, f: np.ndarray) -> float:
        """Error with exact block coefficients (infinite shots)."""
        psi, _ = _norm(f.ravel())
        c = self.A @ psi
        y = np.concatenate([c.real, c.imag]) if self.complex_mode else c.real
        return float(np.linalg.norm(psi - self.recon @ y))


class FSR(_BlockReadout):
    """Fourier-space readout (Huang et al., arXiv:2507.20599): extension + QFT.

    ``extension="even"`` is the published method (assumes ``f(0) = f(L)``).
    ``extension="mirror"`` is the DCT-II variant introduced here: CNOT fan-out
    only (no controlled incrementer), no endpoint condition, plus fixed
    single-qubit output phases that make the coefficients real.

    ``reconstruction="paper"`` (even extension only) uses the paper's Eq. (4)
    on the grid points ``x_j = j L / N``:
    ``psi_j = N^-1/2 (c_0 + 2 sum_{k>=1} c_k cos(pi k j / N))`` (per dimension,
    tensor product in 2D). ``reconstruction="lstsq"`` uses the Tikhonov
    least-squares inverse of the block matrix. For the even extension the two
    differ only at ``x = 0``, where it places two amplitudes.
    """

    name = "FSR"

    def __init__(
        self,
        dims: list[int],
        m_keep: list[int],
        estimator: str = "paper",
        ridge: float = 1e-4,
        reconstruction: str | None = None,
        extension: str = "even",
    ):
        if extension not in ("even", "mirror"):
            raise ValueError("FSR extension must be 'even' or 'mirror'")
        t = BlockTransform(dims, "global", None, m_keep, extend=extension)
        super().__init__(t, estimator, ridge)
        default = "paper" if (estimator == "paper" and extension == "even") else "lstsq"
        self.reconstruction = reconstruction or default
        if self.reconstruction == "paper":
            if extension != "even":
                raise ValueError("Eq. (4) reconstruction is defined for the even extension only")
            mats = []
            for n, m in zip(dims, m_keep):
                nn = 2**n
                k = np.arange(m)[:, None]
                j = np.arange(nn)[None, :]
                b = np.cos(np.pi * k * j / nn) / math.sqrt(nn)
                w = np.where(np.arange(m) == 0, 1.0, 2.0)
                mats.append(b.T * w)  # (N, M)
            self.recon = _kron_all(mats)
        elif self.reconstruction != "lstsq":
            raise ValueError(f"unknown reconstruction {self.reconstruction!r}")
        self.name = f"FSR[{extension},{estimator},{self.reconstruction}]"


class AIQTReadout(_BlockReadout):
    """Learned-transform readout: block of a trained AIQT (this work)."""

    name = "AIQT-R"

    def __init__(
        self,
        dims: list[int],
        m_keep: list[int],
        tier: str,
        params: list[np.ndarray] | None,
        extend=False,
        estimator: str = "difference",
        ridge: float = 1e-4,
    ):
        t = BlockTransform(dims, tier, params, m_keep, extend=extend)
        super().__init__(t, estimator, ridge)
        suffix = {"none": "", "even": "+ext", "mirror": "+mirror"}[t.extension]
        self.name = f"AIQT-R[{tier}{suffix}]"


class PODR(ReadoutMethod):
    """POD-basis readout (Ichiki et al., arXiv:2605.27915) with ideal basis encoding.

    Offline: SVD of normalised training snapshots, keep ``n_modes`` modes.
    Online: one Hadamard test per mode, ``p0 = (1 + <psi|u_i>) / 2``,
    ``c_i = 2 p0 - 1``, with the total shots split equally over the modes.
    The MPS encoding of each mode is assumed exact, which is PODR's best case.
    """

    name = "PODR"

    def __init__(self, n_modes: int):
        self.n_modes = n_modes
        self.basis: np.ndarray | None = None

    def fit(self, snapshots):
        x = snapshots.reshape(snapshots.shape[0], -1)
        x = x / np.linalg.norm(x, axis=1, keepdims=True)
        u, _, _ = np.linalg.svd(x.T, full_matrices=False)
        self.basis = u[:, : self.n_modes]
        return self

    def readout(self, f, shots, rng):
        if self.basis is None:
            raise RuntimeError("call fit() first")
        shape = f.shape
        psi, a = _norm(f.ravel())
        ov = self.basis.T @ psi
        per = _split_shots(shots, self.n_modes)
        c = np.array([2 * rng.binomial(s, (1 + o) / 2) / s - 1 if s > 0 else 0.0 for s, o in zip(per, ov)])
        f_hat = a * (self.basis @ c)
        n_q = int(round(math.log2(psi.size))) + 1
        cost = CircuitCost({f"hadamard_test_{i}": s for i, s in enumerate(per)}, n_q, True, "SVD + MPS encoding of modes")
        return ReadoutResult(f_hat.reshape(shape), cost)

    def truncation_error(self, f: np.ndarray) -> float:
        psi, _ = _norm(f.ravel())
        return float(np.linalg.norm(psi - self.basis @ (self.basis.T @ psi)))


def transformed_state(f: np.ndarray, dims: list[int], tier: str, params, extend) -> np.ndarray:
    """Full output amplitudes ``D U E psi`` (1D only; used for figures and hardware checks)."""
    if len(dims) != 1:
        raise NotImplementedError("full-state helper is 1D only")
    kind = normalize_extension(extend)
    psi, _ = _norm(f.ravel())
    if kind != "none":
        psi = extension_matrix(kind, psi.size) @ psi
    n = dims[0] + int(kind != "none")
    out = apply_aiqt(torch.as_tensor(psi, dtype=torch.complex128), n, tier, params).numpy()
    if kind == "mirror":
        out = out * mirror_phase(n)
    return out
