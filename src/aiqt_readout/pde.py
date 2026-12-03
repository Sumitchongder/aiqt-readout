"""Classical PDE solvers that generate solution snapshots.

The quantum PDE solver itself is not simulated here: every readout method
receives the *exact* normalised solution state ``|psi> = f / ||f||`` and the
norm ``||f||`` (assumed known a priori, as in FSR and PODR). This isolates
the readout problem, which is what the paper studies.

Benchmarks
----------
* ``advection_diffusion_1d`` - periodic, exact spectral solution (smooth).
* ``burgers_1d``             - periodic viscous Burgers, steepening into a shock
                               (finite volume, MUSCL + Rusanov, SSP-RK3).
* ``lid_driven_cavity_2d``   - steady 2D cavity, stream-function/vorticity,
                               first-order upwind (a light-weight generator;
                               swap in OpenFOAM data via ``load_external``
                               for the paper's final figures).
* ``load_external``          - load snapshots exported from any solver
                               (e.g. OpenFOAM, PhiFlow Karman vortex street).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.fft import dstn, idstn


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def cell_average(u: np.ndarray, n_out: int) -> np.ndarray:
    """Down-sample a periodic 1D field by averaging consecutive cells."""
    n_in = u.shape[-1]
    if n_in % n_out:
        raise ValueError("fine grid must be a multiple of the output grid")
    return u.reshape(*u.shape[:-1], n_out, n_in // n_out).mean(-1)


# ---------------------------------------------------------------------------
# 1D advection-diffusion (exact)
# ---------------------------------------------------------------------------
def advection_diffusion_1d(
    n_grid: int,
    t: float,
    velocity: float = 1.0,
    nu: float = 1e-3,
    centers: tuple[float, ...] = (0.3, 0.6),
    widths: tuple[float, ...] = (0.05, 0.03),
    amps: tuple[float, ...] = (1.0, 0.5),
    offset: float = 0.2,
    n_fine: int = 4096,
) -> np.ndarray:
    """Exact periodic solution of ``u_t + c u_x = nu u_xx`` on ``[0, 1)``.

    The initial condition is ``offset + sum_i a_i exp(-(x-x_i)^2 / (2 w_i^2))``
    (periodised). Returned values are cell averages on ``n_grid`` cells.
    """
    x = (np.arange(n_fine) + 0.5) / n_fine
    u0 = np.full(n_fine, offset, dtype=float)
    for c, w, a in zip(centers, widths, amps):
        d = (x - c + 0.5) % 1.0 - 0.5
        u0 += a * np.exp(-0.5 * (d / w) ** 2)
    k = 2 * np.pi * np.fft.fftfreq(n_fine, d=1.0 / n_fine)
    uh = np.fft.fft(u0) * np.exp((-nu * k**2 - 1j * velocity * k) * t)
    return cell_average(np.fft.ifft(uh).real, n_grid)


# ---------------------------------------------------------------------------
# 1D viscous Burgers (shock-forming)
# ---------------------------------------------------------------------------
def _minmod(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.where(a * b > 0, np.sign(a) * np.minimum(np.abs(a), np.abs(b)), 0.0)


def _burgers_rhs(u: np.ndarray, dx: float, nu: float) -> np.ndarray:
    du_l = u - np.roll(u, 1)
    du_r = np.roll(u, -1) - u
    slope = _minmod(du_l, du_r)
    ul = u + 0.5 * slope  # left state at interface i+1/2
    ur = np.roll(u - 0.5 * slope, -1)  # right state at interface i+1/2
    a = np.maximum(np.abs(ul), np.abs(ur))
    flux = 0.25 * (ul**2 + ur**2) - 0.5 * a * (ur - ul)
    adv = -(flux - np.roll(flux, 1)) / dx
    diff = nu * (np.roll(u, -1) - 2 * u + np.roll(u, 1)) / dx**2
    return adv + diff


def burgers_1d(
    n_grid: int,
    t: float,
    nu: float = 3e-3,
    amplitude: float = 0.5,
    mean: float = 1.0,
    phase: float = 0.0,
    n_fine: int = 2048,
    cfl: float = 0.4,
) -> np.ndarray:
    """Viscous Burgers ``u_t + (u^2/2)_x = nu u_xx`` on periodic ``[0, 1)``.

    Initial condition ``mean + amplitude * sin(2 pi x + phase)``. For
    ``mean > amplitude`` the solution stays positive. The inviscid shock time
    is ``1 / (2 pi amplitude)``. Returned values are cell averages on
    ``n_grid`` cells of a finite-volume solution on ``n_fine`` cells.
    """
    dx = 1.0 / n_fine
    x = (np.arange(n_fine) + 0.5) * dx
    # cell averages of the initial condition (exact)
    u = mean + amplitude * (
        np.cos(2 * np.pi * (x - 0.5 * dx) + phase) - np.cos(2 * np.pi * (x + 0.5 * dx) + phase)
    ) / (2 * np.pi * dx)
    time = 0.0
    while time < t - 1e-14:
        umax = np.abs(u).max()
        dt = min(cfl * dx / max(umax, 1e-12), 0.4 * dx**2 / max(nu, 1e-300), t - time)
        u1 = u + dt * _burgers_rhs(u, dx, nu)
        u2 = 0.75 * u + 0.25 * (u1 + dt * _burgers_rhs(u1, dx, nu))
        u = u / 3.0 + 2.0 / 3.0 * (u2 + dt * _burgers_rhs(u2, dx, nu))
        time += dt
    return cell_average(u, n_grid)


# ---------------------------------------------------------------------------
# 2D lid-driven cavity (steady)
# ---------------------------------------------------------------------------
@dataclass
class CavityResult:
    ux: np.ndarray  # (m, m) interior x-velocity, row index = y
    uy: np.ndarray
    psi: np.ndarray
    iterations: int
    residual: float


def lid_driven_cavity_2d(
    m: int,
    reynolds: float,
    t_max: float = 60.0,
    tol: float = 1e-7,
    max_iter: int = 200_000,
) -> CavityResult:
    """Steady lid-driven cavity on the unit square, lid velocity 1 at ``y = 1``.

    Stream-function/vorticity formulation on ``(m+2) x (m+2)`` nodes; the
    ``m x m`` interior is returned. Poisson solves use a type-I DST; vorticity
    transport uses first-order upwind advection and explicit Euler in pseudo
    time until the vorticity update falls below ``tol``. First-order upwind
    adds numerical diffusion; for publication figures load converged
    high-order data (e.g. OpenFOAM) with :func:`load_external`.
    """
    h = 1.0 / (m + 1)
    w = np.zeros((m + 2, m + 2))  # vorticity, index [y, x]
    psi = np.zeros_like(w)
    kx = np.arange(1, m + 1)
    lam = (2 * np.cos(np.pi * kx / (m + 1)) - 2) / h**2
    denom = lam[:, None] + lam[None, :]
    dt = 0.5 * min(0.25 * h**2 * reynolds, h)
    it, res = 0, np.inf
    for it in range(1, max_iter + 1):
        # Poisson: lap(psi) = -w  (interior, psi = 0 on walls)
        rhs = -w[1:-1, 1:-1]
        psi[1:-1, 1:-1] = idstn(dstn(rhs, type=1) / denom, type=1)
        # wall vorticity (Thom)
        w[0, :] = -2 * psi[1, :] / h**2
        w[-1, :] = -2 * psi[-2, :] / h**2 - 2.0 / h
        w[:, 0] = -2 * psi[:, 1] / h**2
        w[:, -1] = -2 * psi[:, -2] / h**2
        u = (psi[2:, 1:-1] - psi[:-2, 1:-1]) / (2 * h)
        v = -(psi[1:-1, 2:] - psi[1:-1, :-2]) / (2 * h)
        wc = w[1:-1, 1:-1]
        dwdx_b = (wc - w[1:-1, :-2]) / h
        dwdx_f = (w[1:-1, 2:] - wc) / h
        dwdy_b = (wc - w[:-2, 1:-1]) / h
        dwdy_f = (w[2:, 1:-1] - wc) / h
        adv = np.where(u > 0, u * dwdx_b, u * dwdx_f) + np.where(v > 0, v * dwdy_b, v * dwdy_f)
        lap = (w[1:-1, 2:] + w[1:-1, :-2] + w[2:, 1:-1] + w[:-2, 1:-1] - 4 * wc) / h**2
        dw = dt * (-adv + lap / reynolds)
        w[1:-1, 1:-1] = wc + dw
        res = np.abs(dw).max() / dt
        if res < tol or it * dt >= t_max:
            break
    ux = (psi[2:, 1:-1] - psi[:-2, 1:-1]) / (2 * h)
    uy = -(psi[1:-1, 2:] - psi[1:-1, :-2]) / (2 * h)
    return CavityResult(ux=ux, uy=uy, psi=psi[1:-1, 1:-1].copy(), iterations=it, residual=float(res))


# ---------------------------------------------------------------------------
# external data
# ---------------------------------------------------------------------------
def load_external(path: str, key: str = "snapshots") -> np.ndarray:
    """Load snapshots exported from another solver.

    Expects an ``.npz`` with an array ``key`` of shape ``(S, N)`` (1D) or
    ``(S, Ny, Nx)`` (2D, row index = y) on a power-of-two grid.
    """
    arr = np.load(path)[key]
    for size in arr.shape[1:]:
        if size & (size - 1):
            raise ValueError(f"grid size {size} is not a power of two")
    return arr


def is_power_of_two(x: int) -> bool:
    return x > 0 and (x & (x - 1)) == 0


def log2_int(x: int) -> int:
    if not is_power_of_two(x):
        raise ValueError(f"{x} is not a power of two")
    return int(math.log2(x))
