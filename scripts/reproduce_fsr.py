"""Reproduce the 1D test-function results of Huang et al. (arXiv:2507.20599), Sec. 4.

Grid x_j = j / N on [0, 1), N = 256, M = 32, N_shot1 = N_shot2 = 10^4 (total 2 x 10^4).
Published RMSE (FSR / RSR):  f1 = (x - 0.5)^2: 2.645e-3 / 8.934e-3;
f2 = two Gaussians:            1.633e-2 / 2.145e-2.
RMSE = sqrt(mean_j (f_j - f_hat_j)^2). Their numbers are single runs; we report
mean and standard deviation over repeated runs.
"""

import numpy as np

from aiqt_readout.readout import FSR, RSR

N, M, SHOTS_PER_CIRCUIT, RUNS = 256, 32, 10_000, 200
x = np.arange(N) / N
funcs = {
    "f1": ((x - 0.5) ** 2, 2.645e-3, 8.934e-3),
    "f2": (0.95 * np.exp(-1024 / 9 * (x - 0.5) ** 2) + 0.38 * np.exp(-256 * (x - 0.25) ** 2), 1.633e-2, 2.145e-2),
}


def rmse(a, b):
    return float(np.sqrt(np.mean((a - b) ** 2)))


for name, (f, fsr_pub, rsr_pub) in funcs.items():
    fsr = FSR([8], [M], "paper")
    e_fsr = [rmse(f, fsr.readout(f, 2 * SHOTS_PER_CIRCUIT, np.random.default_rng(i)).f_hat) for i in range(RUNS)]
    e_rsr = [rmse(f, RSR().readout(f, SHOTS_PER_CIRCUIT, np.random.default_rng(i)).f_hat) for i in range(RUNS)]
    print(f"{name}: FSR-paper RMSE {np.mean(e_fsr):.3e} +/- {np.std(e_fsr):.1e} (median {np.median(e_fsr):.3e}; published {fsr_pub:.3e})"
          f" | RSR {np.mean(e_rsr):.3e} +/- {np.std(e_rsr):.1e} (published {rsr_pub:.3e})")
