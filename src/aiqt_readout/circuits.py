"""Qiskit circuits for FSR / AIQT-R readout (1D), checked against the NumPy model.

Register layout (little-endian, as everywhere in this package)::

    data qubits 0..n-1            the solution register |psi>
    qubit n (if extend)           even-extension ancilla (becomes the MSB)
    last qubit                    LCU ancilla of the shift circuit

Bitstrings returned by Qiskit are MSB-first, so in a shift circuit the first
character is the LCU ancilla.
"""

from __future__ import annotations

import math

import numpy as np
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import StatePreparation

from .transforms import _pairs, local_angles, normalize_extension, phase_matrix


def aiqt_circuit(n: int, tier: str, params) -> QuantumCircuit:
    """AIQT as a circuit: Qiskit's QFT gate pattern with trainable phases."""
    phi = phase_matrix(n, tier, params).detach().numpy()
    beta = local_angles(n, tier, params)
    qc = QuantumCircuit(n, name=f"AIQT[{tier}]")
    for j in range(n - 1, -1, -1):
        qc.h(j)
        for m in range(j - 1, -1, -1):
            if abs(phi[j, m]) > 1e-12:
                qc.cp(float(phi[j, m]), m, j)
    for q in range(n // 2):
        qc.swap(q, n - 1 - q)
    if beta is not None:
        for q in range(n):
            qc.ry(float(beta[q]), q)
    return qc


def increment_circuit(n: int) -> QuantumCircuit:
    """``|x> -> |x + 1 mod 2**n>`` with a cascade of multi-controlled X gates."""
    qc = QuantumCircuit(n, name="inc")
    for q in range(n - 1, 0, -1):
        qc.mcx(list(range(q)), q)
    qc.x(0)
    return qc


def even_extension_circuit(n: int) -> QuantumCircuit:
    """``|psi>|0>_a -> (|0>|psi> + |1>|psi'>)/sqrt2`` with ``psi'_z = psi_{(N-z) mod N}``.

    Ancilla ``a`` is qubit ``n`` (the new MSB). Bit-flip fan-out gives
    ``N-1-x``; the controlled incrementer gives ``N-x mod N``.
    """
    qc = QuantumCircuit(n + 1, name="even_ext")
    a = n
    qc.h(a)
    for q in range(n):
        qc.cx(a, q)
    qc.append(increment_circuit(n).to_gate().control(1), [a, *range(n)])
    return qc


def mirror_extension_circuit(n: int) -> QuantumCircuit:
    """``|psi>|0>_a -> (|0>|psi> + |1>|rev psi>)/sqrt2``, ``(rev psi)_z = psi_{N-1-z}``.

    FSR's even-extension circuit without the controlled incrementer.
    """
    qc = QuantumCircuit(n + 1, name="mirror_ext")
    a = n
    qc.h(a)
    for q in range(n):
        qc.cx(a, q)
    return qc


def mirror_phase_circuit(n_ext: int) -> QuantumCircuit:
    """Single-qubit phases ``P(pi 2**q / 2**n_ext)``: diagonal ``exp(i pi k / 2**n_ext)``."""
    qc = QuantumCircuit(n_ext, name="mirror_phase")
    for q in range(n_ext):
        qc.p(math.pi * 2**q / 2**n_ext, q)
    return qc


def prep_circuit(psi: np.ndarray) -> QuantumCircuit:
    """Amplitude encoding of a real normalised vector (stand-in for the PDE solver)."""
    n = int(round(math.log2(psi.size)))
    qc = QuantumCircuit(n, name="prep")
    qc.append(StatePreparation(np.asarray(psi, dtype=complex) / np.linalg.norm(psi)), range(n))
    return qc


def transform_block(psi: np.ndarray, tier: str, params, extend) -> QuantumCircuit:
    """``prep -> [extension] -> U [-> mirror phases]`` on ``n + (extension != none)`` qubits."""
    kind = normalize_extension(extend)
    n = int(round(math.log2(psi.size)))
    ne = n + int(kind != "none")
    qc = QuantumCircuit(ne)
    qc.compose(prep_circuit(psi), range(n), inplace=True)
    if kind == "even":
        qc.compose(even_extension_circuit(n), range(ne), inplace=True)
    elif kind == "mirror":
        qc.compose(mirror_extension_circuit(n), range(ne), inplace=True)
    qc.compose(aiqt_circuit(ne, tier, params), range(ne), inplace=True)
    if kind == "mirror":
        qc.compose(mirror_phase_circuit(ne), range(ne), inplace=True)
    return qc


def magnitude_circuit(psi, tier, params, extend) -> QuantumCircuit:
    qc = transform_block(psi, tier, params, extend)
    qc.measure_all()
    return qc


def shift_circuit(psi, tier, params, extend, m_keep: int, imaginary: bool = False) -> QuantumCircuit:
    """LCU of ``U E |psi>`` and the block reference ``r`` (uniform on the first ``m_keep`` outputs).

    The ``a = 0`` branch runs the (controlled) preparation and transform; the
    ``a = 1`` branch prepares ``r`` with controlled Hadamards on the low
    ``log2(m_keep)`` qubits. With ``imaginary=True`` an S gate gives the
    reference a phase ``i``.
    """
    body = transform_block(psi, tier, params, extend)
    ne = body.num_qubits
    m = int(round(math.log2(m_keep)))
    qc = QuantumCircuit(ne + 1)
    a = ne
    qc.h(a)
    qc.append(body.to_gate(label="UEprep").control(1, ctrl_state=0), [a, *range(ne)])
    for q in range(m):
        qc.ch(a, q)
    if imaginary:
        qc.s(a)
    qc.h(a)
    qc.measure_all()
    return qc


def two_qubit_count(qc: QuantumCircuit, backend=None, optimization_level: int = 3, seed: int = 7) -> dict:
    """Transpiled two-qubit-gate count and depth (generic CZ basis if no backend)."""
    if backend is not None:
        tq = transpile(qc, backend=backend, optimization_level=optimization_level, seed_transpiler=seed)
    else:
        tq = transpile(qc, basis_gates=["cz", "rz", "sx", "x"], optimization_level=optimization_level, seed_transpiler=seed)
    ops = tq.count_ops()
    twoq = sum(v for k, v in ops.items() if k in ("cz", "cx", "ecr", "swap", "rzz"))
    return {"two_qubit": int(twoq), "depth": int(tq.depth()), "qubits": tq.num_qubits}


def all_pairs(n: int):
    return _pairs(n)
