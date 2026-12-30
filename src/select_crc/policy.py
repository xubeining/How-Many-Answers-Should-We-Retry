"""Exact arithmetic for the unit-cost signed-prefix model in Sections 2–3.

Inputs are cumulative arrays including the empty prefix, except for flags.
Pass prices and forecasts as decimal strings, integers or Fractions. The None
cutoff represents infinity. The full horizon stays fixed as the cap changes.
"""

from dataclasses import dataclass
from fractions import Fraction as F
from itertools import accumulate
from math import ceil, isqrt


def frac(x):
    return x if isinstance(x, F) else F(str(x))


def axis(n):
    """Paper weights, nearest integer to 1000 sqrt(k), using integer arithmetic."""
    return [(isqrt(4_000_000 * k) + 1) // 2 for k in range(n + 1)]


def _inputs(forecast, weights):
    v = list(map(frac, forecast))
    w = axis(len(v) - 1) if weights is None else list(map(frac, weights))
    if not v or v[0] or len(w) != len(v) or w[0]:
        raise ValueError("V and w must share a horizon and start at zero")
    if any(abs(a - b) > 1 for a, b in zip(v, v[1:])):
        raise ValueError("Forecast increments must be in [-1,1]")
    if any(a >= b for a, b in zip(w, w[1:])):
        raise ValueError("Penalty weights must strictly increase")
    return v, w


def _check_cutoff(threshold):
    if threshold is not None and (not isinstance(threshold, (F, int)) or threshold < 0):
        raise ValueError("Use the exact result of calibrate() or None")


def critical(forecast, gain, default, *, weights=None):
    """Compute the score S of one graded batch using Equations (7)–(9)."""
    v, w = _inputs(forecast, weights)
    g, p = list(map(frac, gain)), list(map(frac, default))
    if len(p) != len(v) or len(g) != len(v) or g[0] or p[0]:
        raise ValueError("G and P must start at zero and match V")
    out = F(0)
    for k in range(1, len(v)):
        a, b = g[k] - g[k - 1], p[k] - p[k - 1]
        if a not in (-1, 0, 1) or b not in (0, 1) or (b and a != 1):
            raise ValueError("Incompatible gain and fallback increments")
        d = F(0) if g[k] < p[k] else g[k] / k
        out = max(
            out, min((v[k] - v[j] - d * (k - j)) / (w[k] - w[j]) for j in range(k))
        )
    return out


def calibrate(curves, alpha="0.05", *, weights=None):
    """Equation (10) on graded (V,G,P) triples. Never include the new batch."""
    risk = frac(alpha)
    if not 0 < risk < 1:
        raise ValueError("alpha must be strictly between zero and one")
    paths = list(curves)
    if not paths or len({len(x[0]) for x in paths}) != 1:
        raise ValueError("Use at least one calibration batch and one fixed horizon")
    scores = sorted((critical(*x, weights=weights) for x in paths), reverse=True)
    r = int((len(scores) + 1) * risk)
    return None if r == 0 else scores[r - 1]


def _setting(cap, c, n):
    if not isinstance(cap, int) or not 0 <= cap < n or c < 0:
        raise ValueError("Expected integer cap in [0,K] and nonnegative price")


def allocate(forecast, cap, price, threshold, *, weights=None):
    """Surface, Equation (4). Ties go to the shorter prefix."""
    v, w = _inputs(forecast, weights)
    c = frac(price)
    _setting(cap, c, len(v))
    _check_cutoff(threshold)
    if threshold is None:
        return 0
    return max(range(cap + 1), key=lambda j: v[j] - c * j - threshold * w[j])


@dataclass(frozen=True)
class Bands:
    """The anchor constraints and their projections onto every length."""

    T: tuple
    J: tuple
    R: tuple
    h: tuple
    u: tuple
    anchors: tuple

    @property
    def L(self):
        """The evaluated bound, Algorithm 1."""
        return tuple(max(t, j) for t, j in zip(self.T, self.J))

    @property
    def L_plus(self):
        """The exact projection in Theorem 4, an optional refinement."""
        return tuple(max(t, r + j) for t, r, j in zip(self.T, self.R, self.J))

    def eligible(self, cap, price, *, exact=False):
        c = frac(price)
        _setting(cap, c, len(self.T))
        lower = self.L_plus if exact else self.L
        return [k for k in range(cap + 1) if lower[k] >= c * k and self.J[k] >= 0]

    def increment(self, a, k, price=0):
        """Theorem 8 and D.17. Exact range over covered paths, minus c(k-a)."""
        c = frac(price)
        _setting(k, c, len(self.T))
        _setting(a, c, k + 1)
        v = self.u[k] - self.u[a]
        H = max(self.T[k], max(self.R[k], self.h[a]) + max(self.J[k], self.u[a] - v))
        return H - a - c * (k - a), (1 - c) * (k - a)


def project(forecast, known_failures, threshold, *, weights=None):
    """Compute bounds using only the new forecasts and first-answer flags."""
    v, w = _inputs(forecast, weights)
    _check_cutoff(threshold)
    flags = list(known_failures)
    K = len(flags)
    if len(v) != K + 1 or any(type(x) is not bool for x in flags):
        raise ValueError("Provide K boolean flags and K+1 cumulative forecasts")
    h = [0] + list(accumulate(map(int, flags)))
    u = [k - x for k, x in enumerate(h)]
    T = [0] + [-K] * K
    J = T.copy()
    R = [0] * (K + 1)
    anchors = [0]
    if threshold is not None:
        W = [x - threshold * y for x, y in zip(v, w)]
        for k in range(1, K + 1):
            R[k] = R[k - 1]
            rho = min((W[k] - W[j]) / (k - j) for j in range(k))
            if rho > 0:
                anchors.append(k)
                T[k] = ceil(k * rho)
                J[k] = max(0, T[k] - h[k])
                R[k] = max(R[k], T[k] - u[k])
    # A flag cannot reduce gain going forward and leaves the margin unchanged.
    for k in range(1, K + 1):
        step = int(not flags[k - 1])
        T[k] = max(T[k], T[k - 1] - step)
        J[k] = max(J[k], J[k - 1] - step)
    for k in range(K, 0, -1):
        T[k - 1] = max(T[k - 1], T[k] - 1)
        J[k - 1] = max(J[k - 1], J[k] - int(not flags[k - 1]))
    return Bands(*map(tuple, (T, J, R, h, u, anchors)))


def certify(forecast, known_failures, threshold, *, weights=None):
    bands = project(forecast, known_failures, threshold, weights=weights)
    return list(bands.L), list(bands.J)


def select(
    forecast,
    known_failures,
    cap,
    price,
    threshold,
    *,
    lower=False,
    exact=False,
    weights=None,
):
    """Return (calls, gain bound, fallback margin bound). Default is Eq. (16).

    lower=True implements Lower. exact=True uses the feasible set in Eq. (15).
    Neither switch is enabled for Select in the paper's empirical comparison.
    """
    v = list(map(frac, forecast))
    bands = project(v, known_failures, threshold, weights=weights)
    valid = bands.eligible(cap, price, exact=exact)
    c = frac(price)
    L = bands.L_plus if exact else bands.L
    k = max(valid, key=lambda j: (L[j] if lower else v[j]) - c * j)
    return k, L[k], bands.J[k]
