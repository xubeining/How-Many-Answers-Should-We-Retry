"""Frozen per-item inputs shared by each replay experiment."""

import os
import time
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

ROOT = Path(__file__).resolve().parent
D = Path(os.environ.get("SELECT_CRC_REPLAY_OUT", ROOT / "results")).resolve()
D.mkdir(parents=True, exist_ok=True)
OLD = "01 02 03 05 06 07 08 09 10 RidgeNet RidgeErr RidgeFix Length".split()
GROUPS = [
    "ARC-Easy",
    "ARC-Challenge",
    "CRUXEval-O",
    "LCB-Execution-v2",
    "MMLU-Pro",
    "Spider",
    "BIRD",
    "HumanEval+",
    "MBPP+",
]


def data(d, i):
    """One aligned dataset and zero-based round. Only deployment grades are hidden."""
    assert d in GROUPS and 0 <= i < 5
    with np.load(ROOT / "inputs" / (d + ".npz"), allow_pickle=False) as a:
        base = a["base"].astype(np.int64)
        g = a["target"][i].astype(np.int64) - base
        bad = a["bad"]
        assert not (base[bad] != 0).any()
        keep = a["keep"][i]
        assert not np.any(keep & (a["same"][i] | a["veto"][i]))
        ranks = dict(zip(OLD + ["Guard", "Relative"], a["ranks"][i].T))
        p = a["prob"][i]
        assert np.isfinite(p).all() and np.min(p) >= 0
        assert np.max(p.sum(1)) <= 1 + 1e-8
        return len(base), ranks, p, g, keep, bad
