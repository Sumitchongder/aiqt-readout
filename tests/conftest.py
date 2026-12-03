import numpy as np
import pytest

from aiqt_readout.pde import burgers_1d


@pytest.fixture(scope="session")
def burgers_small():
    rng = np.random.default_rng(0)
    xs = []
    for _ in range(14):
        xs.append(burgers_1d(32, rng.uniform(0.3, 0.6), nu=rng.uniform(5e-3, 1e-2), amplitude=rng.uniform(0.3, 0.5), n_fine=256))
    x = np.array(xs)
    return {"train": x[:8], "val": x[8:11], "test": x[11:]}
