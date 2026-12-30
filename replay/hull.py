"""CRC on reachable budget actions. Integer scores and exact rational endpoints."""

import numpy as np
from numba import njit

UNIT = 10**6


@njit
def weights(B):
    return np.rint(1000 * np.sqrt(np.arange(B + 1))).astype(np.int64)


@njit
def hull(v, w):
    """Upper concave hull, increasing k. Collinear interior indices never win ties."""
    n = len(v)
    a = np.empty(n, np.int64)
    t = 0
    for k in range(n):
        while t >= 2:
            x = a[t - 2]
            y = a[t - 1]
            if (v[y] - v[x]) * (w[k] - w[y]) > (v[k] - v[y]) * (w[y] - w[x]):
                break
            t -= 1
        a[t] = k
        t += 1
    return a[:t]


@njit
def calibrate(v, w, miss):
    h = hull(v, w)
    # Exact maximum entry price of a losing prefix / of any losing hull winner
    a = 0
    b = 1
    c = 0
    d = 1
    for k in range(1, len(v)):
        if miss[k] and v[k] * b > a * w[k]:
            a = v[k]
            b = w[k]
    seen = 0
    for j in range(1, len(h)):
        k = h[j]
        x = h[j - 1]
        if v[k] <= v[x]:
            break
        seen += 1
        if miss[k]:
            c = v[k] - v[x]
            d = w[k] - w[x]
            break
    assert c * b <= a * d
    return a, b, c, d


@njit
def choose(v, w, a, b):
    best = 0
    out = 0
    for k in range(1, len(v)):
        z = v[k] * b - a * w[k]
        if z > best:
            out = k
            best = z
    return out


@njit
def thresholds(A, B):
    # 19 calibrators per deployment at level .05, all 20 rotations in parallel
    m = len(A)
    u = 0
    l = 0
    r = 1
    for j in range(m):
        if A[j] * r > l * B[j]:
            u = j
            l = A[j]
            r = B[j]
    z = np.full(m, l)
    d = np.full(m, r)
    z[u] = 0
    d[u] = 1
    for j in range(m):
        if j != u and A[j] * d[u] > z[u] * B[j]:
            z[u] = A[j]
            d[u] = B[j]
    return z, d


def decide(cal_forecast, cal_gain, cal_safe, forecast, price_units=0):
    """Calibrate from 19 fully scored curves and unscored pre-call forecast, signed micro-units."""
    v = np.asarray(forecast)
    if v.ndim != 1 or not (1 <= len(v) <= 2501) or v.dtype.kind != "i" or v[0] != 0:
        raise ValueError("forecast must start with zero")
    v = v.astype(np.int64)
    w = weights(len(v) - 1)
    n = len(w)
    price = int(price_units)
    if not 0 <= price <= UNIT or price != price_units:
        raise ValueError("price")
    F, G, S = map(np.asarray, (cal_forecast, cal_gain, cal_safe))
    if any(
        x.shape != (19, n) or x.dtype.kind != "i" or x[:, 0].any() for x in [F, G, S]
    ):
        raise ValueError("calibration data")
    if any(
        (x > lim).any() or (x < -lim).any()
        for x, lim in [(v, n * UNIT), (F, n * UNIT), (G, n), (S, n)]
    ):
        raise ValueError("out of range")
    costs = price * np.arange(n, dtype=np.int64)
    x, y = 0, 1
    for e, g, p in zip(F, G, S):
        _, _, a, b = calibrate(
            e.astype(np.int64) - costs, w, (g < p) | (g.astype(np.int64) * UNIT < costs)
        )
        if a * y > b * x:
            x, y = a, b
    return choose(v - costs, w, x, y), (x, y)
