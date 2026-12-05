"""Post-processing of measured counts (NumPy only; used by the QPU notebook).

The estimators are exactly those of :mod:`aiqt_readout.readout`, applied to
counts instead of simulated draws, so hardware and simulation results are
directly comparable.
"""

from __future__ import annotations

import math

import numpy as np


def counts_to_array(counts: dict[str, int], n_bits: int) -> np.ndarray:
    """Counts dict (MSB-first bitstrings, spaces ignored) -> array indexed by integer outcome."""
    out = np.zeros(2**n_bits)
    for b, c in counts.items():
        out[int(b.replace(" ", ""), 2)] += c
    return out


def shift_probabilities(counts: dict[str, int], n_data: int, m_keep: int) -> tuple[np.ndarray, np.ndarray, int]:
    """``P(a=0,k)`` and ``P(a=1,k)`` for ``k`` in the block, from a shift circuit.

    The LCU ancilla is the MSB (first character). Block outcomes are those
    whose data index ``k < m_keep``.
    """
    arr = counts_to_array(counts, n_data + 1)
    shots = int(arr.sum())
    n_ = 2**n_data
    p0 = arr[:m_keep] / shots
    p1 = arr[n_ : n_ + m_keep] / shots
    return p0, p1, shots


def difference_estimate(p0: np.ndarray, p1: np.ndarray) -> np.ndarray:
    """``Re(c_k)`` (or ``Im(c_k)`` for the imaginary shift) = ``sqrt(M) (P0 - P1)``."""
    return math.sqrt(p0.size) * (p0 - p1)


def fsr_paper_estimate(mag_counts: dict[str, int], shift_counts: dict[str, int], n_data: int, m_keep: int) -> np.ndarray:
    """FSR sign rule (Huang et al., Remark 4) from measured counts."""
    mag = counts_to_array(mag_counts, n_data)
    d = np.sqrt(mag[:m_keep] / mag.sum())
    p0, _, s2 = shift_probabilities(shift_counts, n_data, m_keep)
    e = np.sqrt(p0)
    g = 2 * e - d - 1 / math.sqrt(m_keep)
    n_sum = int(round(p0.sum() * s2))
    delta = 2.0 / math.sqrt(max(n_sum, 1))
    return np.where(g + delta > 0, 1.0, -1.0) * d


def hybrid_estimate(mag_counts: dict[str, int], shift_counts: dict[str, int], n_data: int, m_keep: int) -> np.ndarray:
    """Magnitudes from the magnitude circuit, signs from ``P(0,k) - P(1,k)`` of the shift circuit."""
    mag = counts_to_array(mag_counts, n_data)
    d = np.sqrt(mag[:m_keep] / mag.sum())
    p0, p1, _ = shift_probabilities(shift_counts, n_data, m_keep)
    return np.where(p0 - p1 >= 0, 1.0, -1.0) * d


def block_mass(mag_counts: dict[str, int], n_data: int, m_keep: int) -> float:
    """Fraction of magnitude-circuit shots that land in the block (energy compaction)."""
    arr = counts_to_array(mag_counts, n_data)
    return float(arr[:m_keep].sum() / arr.sum())


def reconstruct(method, y: np.ndarray, norm: float) -> np.ndarray:
    """Field estimate from stacked real coefficient estimates ``y`` using a readout object's inverse."""
    return norm * (method.recon @ y)
