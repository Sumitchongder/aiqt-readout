import numpy as np
import pytest
import torch

from aiqt_readout.transforms import (
    TIERS,
    aiqt_unitary,
    apply_aiqt,
    block_rows,
    even_extend,
    even_extension_matrix,
    hadamard_params,
    n_params,
    qft_params,
)


def dft(n):
    k = np.arange(2**n)
    return np.exp(2j * np.pi * np.outer(k, k) / 2**n) / np.sqrt(2**n)


@pytest.mark.parametrize("n", [1, 2, 3, 5])
@pytest.mark.parametrize("tier", TIERS)
def test_qft_point_is_dft(n, tier):
    assert np.allclose(aiqt_unitary(n, tier, qft_params(n, tier)), dft(n), atol=1e-12)


@pytest.mark.parametrize("n", [2, 3, 4])
def test_hadamard_point_is_bit_reversed_walsh(n):
    h = np.array([[1, 1], [1, -1]]) / np.sqrt(2)
    w = h
    for _ in range(n - 1):
        w = np.kron(w, h)
    rev = [int(format(i, f"0{n}b")[::-1], 2) for i in range(2**n)]
    assert np.allclose(aiqt_unitary(n, "global", hadamard_params(n, "global")), w[rev], atol=1e-12)


@pytest.mark.parametrize("tier", TIERS)
def test_unitary_inverse_and_block_rows(tier):
    n = 4
    rng = np.random.default_rng(1)
    p = rng.normal(size=n_params(n, tier))
    u = aiqt_unitary(n, tier, p)
    assert np.allclose(u.conj().T @ u, np.eye(2**n), atol=1e-12)
    x = torch.randn(3, 2**n, dtype=torch.complex128)
    y = apply_aiqt(x, n, tier, p)
    assert torch.allclose(apply_aiqt(y, n, tier, p, inverse=True), x, atol=1e-12)
    assert np.allclose(block_rows(n, tier, p, 4).numpy(), u[:4], atol=1e-12)


def test_flat_magnitude_without_local_layer():
    """Every AIQT without the RY layer is a complex Hadamard matrix (|U_kx| = 2^-n/2)."""
    n = 5
    rng = np.random.default_rng(2)
    for tier in ("global", "distance", "pair"):
        u = aiqt_unitary(n, tier, rng.normal(size=n_params(n, tier)))
        assert np.allclose(np.abs(u), 2 ** (-n / 2), atol=1e-12)


def test_even_extension_real_spectrum_and_isometry():
    rng = np.random.default_rng(3)
    f = rng.normal(size=16)
    g = even_extend(f)
    assert np.allclose(np.fft.fft(g).imag, 0, atol=1e-12)
    e = even_extension_matrix(16)
    assert np.allclose(e.T @ e, np.eye(16))
    assert np.allclose(e @ f, g)


def test_gradients_flow():
    n = 3
    p = torch.tensor(qft_params(n, "pair"), requires_grad=True)
    loss = apply_aiqt(torch.ones(1, 8, dtype=torch.complex128), n, "pair", p).abs()[0, :2].sum()
    loss.backward()
    assert p.grad is not None and torch.isfinite(p.grad).all()


def test_mirror_extension_gives_dct2():
    from scipy.fft import dct

    from aiqt_readout.transforms import mirror_extend, mirror_extension_matrix, mirror_phase

    n = 4
    f = np.random.default_rng(4).normal(size=2**n)
    c = mirror_phase(n + 1) * (aiqt_unitary(n + 1, "global", qft_params(n + 1, "global")) @ mirror_extend(f))
    assert np.allclose(c.imag, 0, atol=1e-12)
    assert np.allclose(c.real[: 2**n], dct(f, type=2) / (2 * np.sqrt(2**n)), atol=1e-12)
    e = mirror_extension_matrix(2**n)
    assert np.allclose(e.T @ e, np.eye(2**n))
