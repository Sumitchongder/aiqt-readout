import math

import numpy as np
import pytest

from aiqt_readout.readout import FSR, PODR, RSR, AIQTReadout, relative_l2
from aiqt_readout.transforms import n_params


def test_fsr_paper_reconstruction_is_eq4(burgers_small):
    """FSR 'paper' reconstruction is Eq. (4): N^-1/2 (c_0 + 2 sum_k c_k cos(pi k j / N))."""
    f = burgers_small["test"][0]
    m = FSR([5], [8], "paper")
    assert m.reconstruction == "paper"
    c = m.coefficients(f)
    assert np.allclose(c.imag, 0, atol=1e-12)
    j = np.arange(32)
    eq4 = (c.real[0] + 2 * sum(c.real[k] * np.cos(np.pi * k * j / 32) for k in range(1, 8))) / np.sqrt(32)
    assert np.allclose(m.recon @ c.real, eq4, atol=1e-12)
    # Eq. (4) and least squares agree away from x = 0
    ls = FSR([5], [8], "difference")
    assert np.allclose((m.recon @ c.real)[1:], (ls.recon @ c.real)[1:], atol=5e-2 * np.abs(eq4).max())


def test_difference_estimator_is_unbiased(burgers_small):
    f = burgers_small["test"][1]
    rng = np.random.default_rng(0)
    p = rng.uniform(0.5, 1.5, n_params(5, "pair"))
    m = AIQTReadout([5], [8], "pair", [p], extend=False)
    assert m.complex_mode
    c = m.coefficients(f)
    est = np.mean([m._estimate_difference(c, 4000, np.random.default_rng(i)) for i in range(400)], axis=0)
    exact = np.concatenate([c.real, c.imag])
    assert np.max(np.abs(est - exact)) < 0.01


@pytest.mark.parametrize("cls", ["fsr", "aiqt"])
def test_predicted_error_matches_monte_carlo(burgers_small, cls):
    f = burgers_small["test"][2]
    m = FSR([5], [8], "difference") if cls == "fsr" else AIQTReadout([5], [8], "pair", [np.full(15, 0.7)])
    shots = 20000
    mc = np.sqrt(np.mean([relative_l2(f, m.readout(f, shots, np.random.default_rng(i)).f_hat) ** 2 for i in range(300)]))
    assert mc == pytest.approx(m.predicted_error(f, shots), rel=0.15)


def test_rsr_error_scaling(burgers_small):
    f = burgers_small["test"][0]
    shots = 10000
    err = np.mean([relative_l2(f, RSR().readout(f, shots, np.random.default_rng(i)).f_hat) for i in range(50)])
    assert err == pytest.approx(math.sqrt(32 / (4 * shots)), rel=0.25)


def test_podr_exact_projection_and_shot_split(burgers_small):
    m = PODR(4).fit(burgers_small["train"])
    f = burgers_small["test"][0]
    r = m.readout(f, 10**9, np.random.default_rng(0))
    assert relative_l2(f, r.f_hat) == pytest.approx(m.truncation_error(f), abs=2e-4)
    assert r.cost.total_shots == 10**9 and len(r.cost.circuits) == 4


def test_cost_accounting_sums_to_budget(burgers_small):
    f = burgers_small["test"][0]
    for m in (FSR([5], [8], "paper"), FSR([5], [8], "difference"), AIQTReadout([5], [8], "pair", [np.full(15, 0.7)])):
        assert m.readout(f, 12345, np.random.default_rng(0)).cost.total_shots == 12345


def test_qft_point_aiqt_with_extension_equals_fsr(burgers_small):
    f = burgers_small["test"][0]
    a = AIQTReadout([5], [8], "global", None, extend=True)
    b = FSR([5], [8], "difference")
    assert not a.complex_mode
    for s in (1000, 100000):
        assert np.allclose(a.readout(f, s, np.random.default_rng(1)).f_hat, b.readout(f, s, np.random.default_rng(1)).f_hat)


def test_mirror_fsr_full_block_is_exact_and_beats_even_on_nonperiodic():
    x = (np.arange(32) + 0.5) / 32
    f = 0.2 + x + 0.3 * x**2  # f(0) != f(L): violates FSR's even-extension assumption
    full = FSR([5], [32], "difference", extension="mirror")
    assert not full.complex_mode and full.truncation_error(f) < 1e-3
    mirror = FSR([5], [8], "difference", extension="mirror")
    even = FSR([5], [8], "difference")
    assert mirror.truncation_error(f) < 0.2 * even.truncation_error(f)


def test_aiqt_mirror_at_qft_point_equals_fsr_mirror(burgers_small):
    f = burgers_small["test"][0]
    a = AIQTReadout([5], [8], "global", None, extend="mirror")
    b = FSR([5], [8], "difference", extension="mirror")
    assert not a.complex_mode
    assert np.allclose(a.readout(f, 5000, np.random.default_rng(3)).f_hat, b.readout(f, 5000, np.random.default_rng(3)).f_hat)


def test_hybrid_estimator_runs_and_converges(burgers_small):
    f = burgers_small["test"][1]
    m = FSR([5], [8], "hybrid", extension="mirror")
    assert m.readout(f, 1000, np.random.default_rng(0)).cost.circuits == {"magnitude": 500, "shift_re": 500}
    err = relative_l2(f, m.readout(f, 10**8, np.random.default_rng(1)).f_hat)
    assert err == pytest.approx(m.truncation_error(f), abs=2e-3)
