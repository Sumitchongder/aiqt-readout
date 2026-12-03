import numpy as np
import pytest

qiskit = pytest.importorskip("qiskit")
from qiskit.quantum_info import Operator, Statevector  # noqa: E402

from aiqt_readout.circuits import aiqt_circuit, even_extension_circuit, shift_circuit, transform_block  # noqa: E402
from aiqt_readout.hardware import difference_estimate, shift_probabilities  # noqa: E402
from aiqt_readout.readout import AIQTReadout, transformed_state  # noqa: E402
from aiqt_readout.transforms import TIERS, aiqt_unitary, even_extend, n_params  # noqa: E402

pytestmark = pytest.mark.qiskit


@pytest.mark.parametrize("tier", TIERS)
def test_circuit_matches_numpy(tier):
    n = 4
    p = np.random.default_rng(0).uniform(0, 1.5, n_params(n, tier))
    assert np.allclose(Operator(aiqt_circuit(n, tier, p)).data, aiqt_unitary(n, tier, p), atol=1e-10)


def test_even_extension_circuit():
    psi = np.random.default_rng(1).normal(size=8)
    psi /= np.linalg.norm(psi)
    sv = Statevector(np.concatenate([psi, np.zeros(8)])).evolve(even_extension_circuit(3)).data
    assert np.allclose(sv, even_extend(psi), atol=1e-10)


def test_transform_block_and_shift_postprocessing():
    rng = np.random.default_rng(2)
    f = rng.uniform(0.5, 1.5, 8)
    psi = f / np.linalg.norm(f)
    p = rng.uniform(0, 1.5, n_params(4, "pair"))
    sv = Statevector.from_instruction(transform_block(psi, "pair", p, True)).data
    assert np.allclose(sv, transformed_state(f, [3], "pair", p, True), atol=1e-10)
    m = AIQTReadout([3], [4], "pair", [p], extend=True)
    c = m.coefficients(f)
    for imag, part in ((False, c.real), (True, c.imag)):
        qc = shift_circuit(psi, "pair", p, True, 4, imaginary=imag)
        qc.remove_final_measurements()
        probs = Statevector.from_instruction(qc).probabilities()
        counts = {format(i, "05b"): int(round(1e9 * q)) for i, q in enumerate(probs) if q > 0}
        p0, p1, _ = shift_probabilities(counts, 4, 4)
        assert np.allclose(difference_estimate(p0, p1), part, atol=1e-6)


def test_mirror_transform_block_and_shift():
    rng = np.random.default_rng(5)
    f = np.linspace(0.3, 1.4, 8) + 0.05 * rng.normal(size=8)
    psi = f / np.linalg.norm(f)
    p = rng.uniform(0, 1.5, n_params(4, "pair"))
    sv = Statevector.from_instruction(transform_block(psi, "pair", p, "mirror")).data
    assert np.allclose(sv, transformed_state(f, [3], "pair", p, "mirror"), atol=1e-10)
    m = AIQTReadout([3], [4], "global", None, extend="mirror")
    c = m.coefficients(f)
    assert np.allclose(c.imag, 0, atol=1e-12)
    qc = shift_circuit(psi, "global", m.t.params[0], "mirror", 4)
    qc.remove_final_measurements()
    probs = Statevector.from_instruction(qc).probabilities()
    counts = {format(i, "05b"): int(round(1e9 * q)) for i, q in enumerate(probs) if q > 0}
    p0, p1, _ = shift_probabilities(counts, 4, 4)
    assert np.allclose(difference_estimate(p0, p1), c.real, atol=1e-6)
