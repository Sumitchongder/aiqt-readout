"""Offline training of AIQT parameters for block readout.

Objective (per training snapshot ``psi``, normalised)::

    L(theta) = || psi - P(theta) R(theta) psi ||^2              (truncation)
             + (sqrt(W_re) + sqrt(W_im))^2 / S_ref                (shot noise, optional)

where ``A = P_B U(theta) E`` is the block matrix, ``R = [Re A; Im A]`` and
``P = R^T (R R^T + ridge I)^-1`` is the same Tikhonov reconstruction used by
:class:`aiqt_readout.readout.AIQTReadout`. ``W_re`` / ``W_im`` are the squared
Frobenius norms of the columns of ``P`` that multiply the real / imaginary
coefficient estimates; the noise term is the shot-noise variance under the
Neyman allocation used at readout time, with one unit of variance per real
coefficient per shot. Setting ``shots_ref=None`` trains for truncation error
only.

The optimiser is Adam with a cosine learning-rate schedule and several
restarts (QFT point, Hadamard point, random points). Within a restart the
best point of the trajectory (by training loss, start included) is kept;
across restarts the best validation loss wins. Because the QFT point is
always a candidate, a trained transform can never be worse than the QFT on
the training objective.
"""

from __future__ import annotations

import logging
import math
import time
from dataclasses import dataclass, field

import numpy as np
import torch

from .readout import BlockTransform
from .transforms import hadamard_params, n_params, qft_params

log = logging.getLogger(__name__)


@dataclass
class TrainConfig:
    tier: str = "pair"
    extend: bool | str = False  # "none" | "even" | "mirror" (bools accepted)
    steps: int = 400
    lr: float = 0.05
    restarts: int = 4
    ridge: float = 1e-4
    shots_ref: float | None = None
    seed: int = 0


@dataclass
class TrainResult:
    params: list[np.ndarray]
    train_loss: float
    val_loss: float
    history: list[float] = field(default_factory=list)
    restart_val: list[float] = field(default_factory=list)
    seconds: float = 0.0


def _loss(t: BlockTransform, params: list[torch.Tensor], x: torch.Tensor, ridge: float, shots_ref):
    mats = [t.axis_matrix(a, params[a]) for a in range(len(t.dims))]
    a = mats[0]
    for m in mats[1:]:
        a = torch.kron(a, m)
    r = torch.cat([a.real, a.imag], dim=0)  # (2M, N)
    g = r @ r.T + ridge * torch.eye(r.shape[0], dtype=r.dtype)
    y = r @ x.T  # (2M, B)
    z = torch.linalg.solve(g, y)
    xhat = (r.T @ z).T
    trunc = torch.mean(torch.sum((x - xhat) ** 2, dim=1))
    if shots_ref is None:
        return trunc, trunc
    p = torch.linalg.solve(g, r).T  # (N, 2M) = R^T G^-1 (G symmetric)
    m = a.shape[0]
    w_re = torch.sum(p[:, :m] ** 2)
    w_im = torch.sum(p[:, m:] ** 2)
    # Neyman-allocated shot noise, one unit of variance per real coefficient
    # per shot (see readout.predicted_error); sqrt is smoothed at zero.
    noise = (torch.sqrt(w_re + 1e-12) + torch.sqrt(w_im + 1e-12)) ** 2 / shots_ref
    return trunc + noise, trunc


def _starts(n_ext: list[int], tier: str, restarts: int, rng: np.random.Generator) -> list[list[np.ndarray]]:
    starts = [[qft_params(n, tier) for n in n_ext], [hadamard_params(n, tier) for n in n_ext]]
    while len(starts) < restarts:
        s = []
        for n in n_ext:
            p = rng.uniform(0.0, 1.0, n_params(n, tier))
            if tier == "global":
                p = p * 2 * math.pi
            if tier == "pair_local":
                p[n * (n - 1) // 2 :] = rng.normal(0, 0.3, n)
            s.append(p)
        starts.append(s)
    return starts[:restarts]


def train_aiqt(
    train_snapshots: np.ndarray,
    val_snapshots: np.ndarray,
    dims: list[int],
    m_keep: list[int],
    cfg: TrainConfig,
) -> TrainResult:
    """Train AIQT parameters (one parameter vector per grid dimension)."""
    t0 = time.time()
    torch.manual_seed(cfg.seed)
    rng = np.random.default_rng(cfg.seed)

    def prep(s):
        x = s.reshape(s.shape[0], -1).astype(float)
        return torch.as_tensor(x / np.linalg.norm(x, axis=1, keepdims=True))

    xtr, xva = prep(train_snapshots), prep(val_snapshots)
    tmpl = BlockTransform(dims, cfg.tier, None, m_keep, cfg.extend)
    best: TrainResult | None = None
    restart_val = []
    for start in _starts(tmpl.n_ext, cfg.tier, cfg.restarts, rng):
        params = [torch.tensor(p, dtype=torch.float64, requires_grad=True) for p in start]
        opt = torch.optim.Adam(params, lr=cfg.lr)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=cfg.steps)
        hist = []
        best_tr, best_p = math.inf, [p.detach().clone() for p in params]
        for _ in range(cfg.steps):
            opt.zero_grad()
            loss, _ = _loss(tmpl, params, xtr, cfg.ridge, cfg.shots_ref)
            if loss.item() < best_tr:  # loss is evaluated *before* the step
                best_tr, best_p = loss.item(), [p.detach().clone() for p in params]
            loss.backward()
            opt.step()
            sched.step()
            hist.append(loss.item())
        with torch.no_grad():
            tr, _ = _loss(tmpl, params, xtr, cfg.ridge, cfg.shots_ref)
            if tr.item() < best_tr:
                best_tr, best_p = tr.item(), [p.detach().clone() for p in params]
            params = best_p  # best point of the trajectory (includes the start)
            tr, _ = _loss(tmpl, params, xtr, cfg.ridge, cfg.shots_ref)
            va, _ = _loss(tmpl, params, xva, cfg.ridge, cfg.shots_ref)
        restart_val.append(float(va))
        log.info("restart val loss %.4e (train %.4e)", float(va), float(tr))
        if best is None or float(va) < best.val_loss:
            best = TrainResult([p.detach().numpy().copy() for p in params], float(tr), float(va), hist)
    assert best is not None
    best.restart_val = restart_val
    best.seconds = time.time() - t0
    return best
