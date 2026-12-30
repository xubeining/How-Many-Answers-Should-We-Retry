"""Rebuild the CRUXEval-O worked example in Figures 2, 5 and 6.

Run replay/export_case.py to regenerate the extract of 20 ordered paths.
This independent calculation uses exact scores and directly evaluates the
anchor inequalities. No prompt, raw output or grader is needed.
"""

from fractions import Fraction as F
from math import ceil, isqrt

import numpy as np
import pandas as pd

SCALE = 10**6
HELD_OUT = 16
K = 20


def score(v, g, p, w):
    """Equations (7)–(9), evaluated with exact rational arithmetic."""
    result = F(0)
    for k in range(1, K + 1):
        price = F(g[k], k) if g[k] >= p[k] else F(0)
        result = max(
            result,
            min((v[k] - v[j] - price * (k - j)) / (w[k] - w[j]) for j in range(k)),
        )
    return result


def reconstruct(filepath, reference):
    """Use 19 calibration blocks. Evaluate the held-out path only at the end."""
    paths = pd.read_csv(filepath).sort_values(["block", "rank"])
    np.testing.assert_array_equal(paths.block, np.repeat(np.arange(20), K))
    np.testing.assert_array_equal(paths["rank"], np.tile(np.arange(1, K + 1), 20))
    weights = [(isqrt(4_000_000 * k) + 1) // 2 for k in range(K + 1)]
    calibration = []
    for block, records in paths.groupby("block"):
        v = [F(0)] + [
            F(x, SCALE) for x in records.predicted_gain_millionths.cumsum().tolist()
        ]
        h = [0] + records.flag.cumsum().tolist()
        if block == HELD_OUT:
            test, flagged, forecast = records, h, v
            continue
        g = [0] + records.screened_gain.cumsum().tolist()
        p = [0] + (records.screened_gain * records.flag).cumsum().tolist()
        calibration.append(score(v, g, p, weights))
    penalty = max(calibration)
    adjusted = [v - penalty * w for v, w in zip(forecast, weights)]
    anchors = {0: F(0)}
    for k in range(1, K + 1):
        rho = min((adjusted[k] - adjusted[j]) / (k - j) for j in range(k))
        if rho > 0:
            anchors[k] = rho
    # Equations (13)–(16) for the evaluated rule, not the stronger I+ variant.
    unflagged = np.arange(K + 1) - flagged
    lower, margin = [], []
    for k in range(K + 1):
        terms, margins = [], []
        for j, rho in anchors.items():
            l0 = ceil(j * rho)
            gap = abs(unflagged[j] - unflagged[k])
            terms.append(l0 - gap - max(flagged[j] - flagged[k], 0))
            margins.append(max(0, l0 - flagged[j]) - gap)
        margin.append(max(margins))
        lower.append(max(max(terms), max(margins)))
    eligible = np.flatnonzero(np.minimum(lower, margin) >= 0)
    gains = [0] + test.screened_gain.cumsum().tolist()
    fallback = [0] + (test.flag * test.screened_gain).cumsum().tolist()
    case = pd.DataFrame(
        {
            "k": np.arange(K + 1),
            "forecast": list(map(float, forecast)),
            "G": gains,
            "L": lower,
            "J": margin,
            "P": fallback,
            "feasible": np.isin(np.arange(K + 1), eligible),
        }
    )
    np.testing.assert_allclose(
        case.astype(float), reference[case.columns].astype(float), atol=1e-12, rtol=0
    )
    assert set(anchors) == {0, 16} and penalty == F(5381567, 4472 * SCALE)
    return case, sorted(map(float, calibration)), float(anchors[16])
