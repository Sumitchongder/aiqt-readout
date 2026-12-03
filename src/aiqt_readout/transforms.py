"""Adaptive interpolating quantum transforms (AIQT) and helpers.

Conventions (identical to Qiskit, little-endian)
------------------------------------------------
* A register of ``n`` qubits holds the state ``sum_x a_x |x>`` with
  ``x = sum_q b_q 2**q``; qubit ``q`` is bit ``q`` of the index.
* The AIQT circuit has the gate layout of Qiskit's ``QFT`` (``do_swaps=True``)::

      for j = n-1, ..., 0:
          H(j)
          for m = j-1, ..., 0:
              CP(phi[j, m]) on qubits (m, j)
      swap qubits q <-> n-1-q              (bit reversal)
      [optional] RY(beta[q]) on each qubit (tier "pair_local" only)

  With ``phi[j, m] = pi / 2**(j-m)`` this is exactly ``qiskit...QFT(n)``, i.e.
  ``U|x> = N**-0.5 sum_k exp(2 pi i x k / N) |k>``. With ``phi = 0`` it is the
  bit-reversed Walsh-Hadamard transform.

Parameterisation tiers (all share the QFT gate pattern, so all cost the same
number of two-qubit gates as the QFT used by FSR):

* ``"global"``   - 1 parameter ``theta``; ``phi[j,m] = (theta / 2pi) * pi / 2**(j-m)``.
  This is the AIQT of Budiutama et al., Phys. Rev. A (2025), arXiv:2508.14418
  (``theta = 0`` -> Hadamard, ``theta = 2pi`` -> QFT).
* ``"distance"`` - ``n-1`` multipliers ``alpha_d``; ``phi[j,m] = alpha_{j-m} pi / 2**(j-m)``.
* ``"pair"``     - ``n(n-1)/2`` multipliers ``alpha_{j,m}``.
* ``"pair_local"`` - ``"pair"`` plus ``n`` single-qubit RY angles on the output.

The ``distance``/``pair``/``pair_local`` tiers are extensions introduced in this
project; they are documented as such in ``docs/methods.md``.

All transforms act on batches of state vectors, shape ``(B, 2**n)``, and are
written in PyTorch so that parameters can be trained by automatic
differentiation. NumPy wrappers are provided for convenience.
"""

from __future__ import annotations

import math
from functools import cache

import numpy as np
import torch

TIERS = ("global", "distance", "pair", "pair_local")
DTYPE = torch.complex128
RDTYPE = torch.float64


# ---------------------------------------------------------------------------
# parameter bookkeeping
# ---------------------------------------------------------------------------
def n_params(n: int, tier: str) -> int:
    """Number of trainable parameters of an ``n``-qubit AIQT of a given tier."""
    _check_tier(tier)
    if tier == "global":
        return 1
    if tier == "distance":
        return max(n - 1, 0)
    if tier == "pair":
        return n * (n - 1) // 2
    return n * (n - 1) // 2 + n  # pair_local


def qft_params(n: int, tier: str) -> np.ndarray:
    """Parameters that reproduce the QFT exactly (the default initial point)."""
    _check_tier(tier)
    if tier == "global":
        return np.array([2.0 * math.pi])
    p = np.ones(n_params(n, tier))
    if tier == "pair_local":
        p[n * (n - 1) // 2 :] = 0.0
    return p


def hadamard_params(n: int, tier: str) -> np.ndarray:
    """Parameters that reproduce the (bit-reversed) Walsh-Hadamard transform."""
    _check_tier(tier)
    return np.zeros(n_params(n, tier))


def _check_tier(tier: str) -> None:
    if tier not in TIERS:
        raise ValueError(f"unknown tier {tier!r}; expected one of {TIERS}")


@cache
def _pairs(n: int) -> tuple[tuple[int, int], ...]:
    """Ordered list of (j, m) pairs with j > m, in the order parameters are stored."""
    return tuple((j, m) for j in range(n - 1, -1, -1) for m in range(j - 1, -1, -1))


def phase_matrix(n: int, tier: str, params: torch.Tensor) -> torch.Tensor:
    """Return the ``(n, n)`` matrix ``phi[j, m]`` (zero for ``j <= m``)."""
    _check_tier(tier)
    params = torch.as_tensor(params, dtype=RDTYPE)
    phi = torch.zeros((n, n), dtype=RDTYPE)
    if n < 2:
        return phi
    pairs = _pairs(n)
    js = torch.tensor([p[0] for p in pairs])
    ms = torch.tensor([p[1] for p in pairs])
    base = math.pi / torch.pow(2.0, (js - ms).to(RDTYPE))
    if tier == "global":
        vals = params[0] / (2.0 * math.pi) * base
    elif tier == "distance":
        vals = params[(js - ms - 1)] * base
    else:  # pair, pair_local
        vals = params[: len(pairs)] * base
    phi = phi.index_put((js, ms), vals)
    return phi


def local_angles(n: int, tier: str, params: torch.Tensor) -> torch.Tensor | None:
    if tier != "pair_local":
        return None
    params = torch.as_tensor(params, dtype=RDTYPE)
    return params[n * (n - 1) // 2 :]


# ---------------------------------------------------------------------------
# elementary gate actions on flat batched states
# ---------------------------------------------------------------------------
@cache
def _bits(n: int) -> torch.Tensor:
    """``bits[q, x]`` = bit ``q`` of ``x`` as float64, shape ``(n, 2**n)``."""
    x = torch.arange(2**n)
    return torch.stack([((x >> q) & 1) for q in range(n)]).to(RDTYPE)


@cache
def _bitrev(n: int) -> torch.Tensor:
    x = np.arange(2**n)
    r = np.zeros_like(x)
    for q in range(n):
        r |= ((x >> q) & 1) << (n - 1 - q)
    return torch.as_tensor(r)


def _apply_1q(states: torch.Tensor, n: int, q: int, mat: torch.Tensor) -> torch.Tensor:
    """Apply a 2x2 matrix to qubit ``q`` of every state in the batch."""
    b = states.shape[0]
    s = states.reshape(b, 2 ** (n - q - 1), 2, 2**q)
    out = torch.einsum("ab,ibj...->iaj...", mat.to(states.dtype), s.reshape(b * 2 ** (n - q - 1), 2, 2**q))
    return out.reshape(b, 2**n)


_H = torch.tensor([[1.0, 1.0], [1.0, -1.0]], dtype=DTYPE) / math.sqrt(2.0)


def _ry(beta: torch.Tensor) -> torch.Tensor:
    c, s = torch.cos(beta / 2), torch.sin(beta / 2)
    return torch.stack([torch.stack([c, -s]), torch.stack([s, c])]).to(DTYPE)


def _diag_phase(n: int, j: int, phi: torch.Tensor) -> torch.Tensor:
    """Diagonal of ``prod_m CP(phi[j,m])`` on pairs (m, j), m < j."""
    bits = _bits(n)
    if j == 0:
        return torch.ones(2**n, dtype=DTYPE)
    angle = bits[j] * (phi[j, :j] @ bits[:j])
    return torch.exp(1j * angle.to(DTYPE))


# ---------------------------------------------------------------------------
# public API
# ---------------------------------------------------------------------------
def apply_aiqt(
    states: torch.Tensor,
    n: int,
    tier: str,
    params,
    inverse: bool = False,
) -> torch.Tensor:
    """Apply ``U_AIQT`` (or its inverse) to a batch of states of shape ``(B, 2**n)``."""
    states = torch.as_tensor(states)
    if states.ndim == 1:
        return apply_aiqt(states[None, :], n, tier, params, inverse)[0]
    if states.shape[1] != 2**n:
        raise ValueError(f"state length {states.shape[1]} != 2**{n}")
    states = states.to(DTYPE)
    phi = phase_matrix(n, tier, params)
    beta = local_angles(n, tier, params)
    rev = _bitrev(n)
    if not inverse:
        for j in range(n - 1, -1, -1):
            states = _apply_1q(states, n, j, _H)
            states = states * _diag_phase(n, j, phi)
        states = states[:, rev]
        if beta is not None:
            for q in range(n):
                states = _apply_1q(states, n, q, _ry(beta[q]))
    else:
        if beta is not None:
            for q in range(n):
                states = _apply_1q(states, n, q, _ry(-beta[q]))
        states = states[:, rev]  # bit reversal is an involution
        for j in range(n):
            states = states * torch.conj(_diag_phase(n, j, phi))
            states = _apply_1q(states, n, j, _H)
    return states


def aiqt_unitary(n: int, tier: str, params) -> np.ndarray:
    """Dense ``2**n x 2**n`` unitary (for tests and small systems only)."""
    eye = torch.eye(2**n, dtype=DTYPE)
    cols = apply_aiqt(eye, n, tier, params)  # row b = U e_b
    return cols.T.detach().numpy()


def block_rows(n: int, tier: str, params, m_keep: int) -> torch.Tensor:
    """Rows ``0..m_keep-1`` of ``U`` as a ``(m_keep, 2**n)`` complex tensor.

    Computed as ``(U^dagger e_k)^*`` so only ``m_keep`` transforms are needed.
    """
    e = torch.zeros((m_keep, 2**n), dtype=DTYPE)
    e[torch.arange(m_keep), torch.arange(m_keep)] = 1.0
    return torch.conj(apply_aiqt(e, n, tier, params, inverse=True)).resolve_conj()


# ---------------------------------------------------------------------------
# even extension (FSR step 1, Huang et al. arXiv:2507.20599)
# ---------------------------------------------------------------------------
def even_extend(psi: np.ndarray | torch.Tensor):
    """Even extension of a (batch of) state(s) of length ``N`` to length ``2N``.

    ``g[i] = psi[i]`` for ``i < N`` and ``g[N + i] = psi[(N - i) mod N]``, divided
    by ``sqrt(2)``. This is the state produced by an ancilla Hadamard, a
    controlled bit-flip fan-out and a controlled incrementer. Its DFT is real.
    """
    is_np = isinstance(psi, np.ndarray)
    t = torch.as_tensor(psi)
    single = t.ndim == 1
    if single:
        t = t[None, :]
    nn = t.shape[1]
    idx = (nn - torch.arange(nn)) % nn
    g = torch.cat([t, t[:, idx]], dim=1) / math.sqrt(2.0)
    if single:
        g = g[0]
    return g.numpy() if is_np else g


def even_extension_matrix(nn: int) -> np.ndarray:
    """Real ``(2N, N)`` isometry implementing :func:`even_extend`."""
    return even_extend(np.eye(nn)).T.copy()


# ---------------------------------------------------------------------------
# mirror extension (DCT-II type; this work)
# ---------------------------------------------------------------------------
EXTENSIONS = ("none", "even", "mirror")


def mirror_extend(psi: np.ndarray | torch.Tensor):
    """Mirror extension ``g = [psi_0..psi_{N-1}, psi_{N-1}..psi_0] / sqrt(2)``.

    Circuit: ancilla Hadamard and a CNOT fan-out (``x -> N-1-x``), i.e. FSR's
    even extension *without* the controlled incrementer. Unlike the even
    extension it needs no condition ``f(0) = f(L)``: the extended sequence is
    continuous for any ``f``. After the QFT the coefficients are a DCT-II up to
    the known linear phase :func:`mirror_phase`.
    """
    is_np = isinstance(psi, np.ndarray)
    t = torch.as_tensor(psi)
    single = t.ndim == 1
    if single:
        t = t[None, :]
    g = torch.cat([t, torch.flip(t, dims=[1])], dim=1) / math.sqrt(2.0)
    if single:
        g = g[0]
    return g.numpy() if is_np else g


def mirror_extension_matrix(nn: int) -> np.ndarray:
    """Real ``(2N, N)`` isometry implementing :func:`mirror_extend`."""
    return mirror_extend(np.eye(nn)).T.copy()


def extension_matrix(kind: str, nn: int) -> np.ndarray:
    if kind == "even":
        return even_extension_matrix(nn)
    if kind == "mirror":
        return mirror_extension_matrix(nn)
    raise ValueError(f"unknown extension {kind!r}; expected one of {EXTENSIONS}")


def mirror_phase(n_ext: int) -> np.ndarray:
    """``exp(i pi k / 2**n_ext)`` for output index ``k``; makes mirror-extended QFT coefficients real.

    The phase is linear in ``k``, so it is a product of single-qubit phase
    gates ``P(pi 2**q / 2**n_ext)`` on output qubit ``q`` (applied after the
    transform).
    """
    k = np.arange(2**n_ext)
    return np.exp(1j * np.pi * k / 2**n_ext)


def normalize_extension(extend) -> str:
    """Accept ``False/True`` (legacy) or ``"none"/"even"/"mirror"``."""
    if extend is True:
        return "even"
    if extend is False or extend is None:
        return "none"
    if extend in EXTENSIONS:
        return extend
    raise ValueError(f"unknown extension {extend!r}; expected bool or one of {EXTENSIONS}")
