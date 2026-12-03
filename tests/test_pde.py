import numpy as np

from aiqt_readout.pde import advection_diffusion_1d, burgers_1d, lid_driven_cavity_2d


def test_burgers_conserves_mean_and_stays_positive():
    u = burgers_1d(64, 0.6, nu=5e-3, amplitude=0.5, n_fine=512)
    assert abs(u.mean() - 1.0) < 1e-10
    assert u.min() > 0


def test_burgers_grid_convergence():
    a = burgers_1d(32, 0.5, nu=8e-3, amplitude=0.4, n_fine=512)
    b = burgers_1d(32, 0.5, nu=8e-3, amplitude=0.4, n_fine=1024)
    assert np.max(np.abs(a - b)) < 5e-3


def test_advection_diffusion_mean_and_shift():
    u0 = advection_diffusion_1d(64, 0.0, nu=0.0)
    u1 = advection_diffusion_1d(64, 1.0, velocity=1.0, nu=0.0)  # one full period
    assert np.allclose(u0, u1, atol=1e-10)


def test_cavity_runs_and_lid_drives_flow():
    r = lid_driven_cavity_2d(16, 100.0, t_max=20.0)
    assert r.ux[-1].mean() > 0 and r.ux.min() < 0
