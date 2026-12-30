"""CRC for every prefix cap and nonnegative price at once."""

from fractions import Fraction as F
from math import isqrt


def axis(n):
    return [(isqrt(4000000 * k) + 1) // 2 for k in range(n + 1)]


def frac(x):
    return F(str(x))


def critical(forecast, gain, default, *, coarse=False):
    """Exact, unit-free decimal forecasts incl k=0."""
    v = list(map(frac, forecast))
    g = list(map(frac, gain))
    p = list(map(frac, default))
    n = len(v)
    if not (n and n == len(g) == len(p) and v[0] == g[0] == p[0] == 0 and min(p) >= 0):
        raise ValueError("curves must include zero and valid defaults")
    w = axis(n - 1)
    if len(set(w)) != n:
        raise ValueError("penalty weights must increase")
    out = F(0)
    for k in range(1, n):
        d = F(0) if g[k] < p[k] else g[k] / k
        entry = min(
            (v[k] - v[j] - d * (k - j)) / (w[k] - w[j])
            for j in range(1 if coarse else k)
        )
        out = max(out, entry)
    return out


def calibrate(curves, alpha="0.05", *, coarse=False):
    """curves contains exchangeable (forecast, gain, safe gain) triples."""
    risk = frac(alpha)
    a = sorted([critical(*x, coarse=coarse) for x in curves], reverse=True)
    if not 0 < risk < 1:
        raise ValueError("alpha")
    r = int((len(a) + 1) * risk)
    return None if r == 0 else a[r - 1]


def allocate(forecast, cap, price, threshold):
    """For any cap up to the calibrated maximum, keep the smaller k in a tie."""
    c = frac(price)
    if c < 0 or not (0 <= cap < len(forecast)) or frac(forecast[0]) != 0:
        raise ValueError("invalid boundary")
    if threshold is None:
        return 0
    if not isinstance(threshold, (int, F)) or threshold < 0:
        raise ValueError("use exact threshold returned by calibrate")
    w = axis(cap)
    return max(
        range(cap + 1), key=lambda j: frac(forecast[j]) - c * j - threshold * w[j]
    )


def certify(forecast, known_failures, threshold):
    """All-prefix lower bounds for integer gain and gain over fallback. Flags exclude position zero."""
    v = list(map(frac, forecast))
    flags = list(known_failures)
    K = len(flags)
    if len(v) != K + 1 or v[0] != 0 or any(type(x) is not bool for x in flags):
        raise ValueError(
            "expected forecasts incl zero and one boolean per first answer"
        )
    if threshold is not None and (not isinstance(threshold, (int, F)) or threshold < 0):
        raise ValueError("use exact threshold returned by calibrate")
    w = axis(K)
    if len(set(w)) != K + 1:
        raise ValueError("penalty weights must increase")
    L = [0] + [-K] * K
    R = L.copy()
    ordinary = 0
    for k in range(1, K + 1):
        ordinary += 1 - int(flags[k - 1])
        if threshold is None:
            continue
        price = min(
            (v[k] - v[j] - threshold * (w[k] - w[j])) / (k - j) for j in range(k)
        )
        if price > 0:
            L[k] = min(k, -((-price.numerator * k) // price.denominator))
            R[k] = max(0, L[k] - (k - ordinary))
    for k in range(1, K + 1):
        h = 1 - int(flags[k - 1])
        L[k] = max(L[k], L[k - 1] - h)
        R[k] = max(R[k], R[k - 1] - h)
    for k in range(K, 0, -1):
        L[k - 1] = max(L[k - 1], L[k] - 1)
        R[k - 1] = max(R[k - 1], R[k] - (1 - int(flags[k - 1])))
    return [max(x, y) for x, y in zip(L, R)], R


def select(forecast, known_failures, cap, price, threshold, *, lower=False):
    """Re-optimize on certified choices. Returns k, its certified gain, and the certified fallback margin."""
    c = frac(price)
    if c < 0 or type(cap) is not int or not 0 <= cap < len(forecast):
        raise ValueError("invalid menu")
    L, R = certify(forecast, known_failures, threshold)
    valid = [j for j in range(cap + 1) if R[j] >= 0 and L[j] >= c * j]
    k = max(valid, key=lambda j: frac(L[j] if lower else forecast[j]) - c * j)
    return k, L[k], R[k]
