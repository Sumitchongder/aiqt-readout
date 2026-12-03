import math

import numpy as np
import torch

from aiqt_readout.benchmark import BenchConfig, MethodSpec, kill_test, run_benchmark, shots_to_target
from aiqt_readout.readout import BlockTransform
from aiqt_readout.train import TrainConfig, _loss, train_aiqt
from aiqt_readout.transforms import qft_params


def test_training_never_worse_than_qft(burgers_small):
    cfg = TrainConfig(tier="pair", extend=True, steps=30, restarts=2, shots_ref=1e5)
    res = train_aiqt(burgers_small["train"], burgers_small["val"], [5], [4], cfg)
    t = BlockTransform([5], "pair", None, [4], True)
    x = burgers_small["train"] / np.linalg.norm(burgers_small["train"], axis=1, keepdims=True)
    q = [torch.tensor(qft_params(6, "pair"))]
    l_qft, _ = _loss(t, q, torch.as_tensor(x), cfg.ridge, cfg.shots_ref)
    assert res.train_loss <= float(l_qft) + 1e-12


def test_shots_to_target_interpolation():
    s = [100, 1000, 10000]
    e = [0.1, 0.01, 0.001]
    assert math.isclose(shots_to_target(s, e, 0.01), 1000, rel_tol=1e-9)
    assert math.isclose(shots_to_target(s, e, math.sqrt(0.1 * 0.01)), math.sqrt(100 * 1000), rel_tol=1e-9)
    assert math.isinf(shots_to_target(s, e, 1e-4))


def test_kill_test_logic():
    s2t = {"cand": {"test": {"0.02": 1000.0}}, "b1": {"test": {"0.02": 2000.0}}, "b2": {"test": {"0.02": 1400.0}}}
    cfg = BenchConfig(targets=[0.02], primary_target=0.02, kill_candidate="cand", kill_baselines=["b1", "b2"], kill_threshold=1.5)
    k = kill_test(s2t, cfg)
    assert math.isclose(k["primary"]["ratio"], 1.4) and not k["primary"]["pass"]


def test_benchmark_end_to_end(tmp_path, burgers_small):
    cfg = BenchConfig(
        shots=[1000, 10000],
        repeats=2,
        targets=[0.1],
        primary_target=0.1,
        kill_candidate="A",
        kill_baselines=["F"],
        methods=[
            MethodSpec("F", "fsr", "difference", hyper=[4, 8]),
            MethodSpec("A", "aiqt", "difference", "global", True, hyper=[4], train={"steps": 2, "restarts": 1}),
            MethodSpec("P", "podr", hyper=[4]),
            MethodSpec("R", "rsr", hyper=[0]),
        ],
    )
    res = run_benchmark(burgers_small, [5], cfg, tmp_path)
    assert (tmp_path / "benchmark.json").exists() and (tmp_path / "benchmark.csv").exists()
    assert set(res["curves"]) == {"F", "A", "P", "R"}
    assert (tmp_path / "params" / "A_M4.npz").exists()
