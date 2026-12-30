"""Numerical checks for Lemma 2, Eq. (10) and Proposition 5.
The paper gives the general proof. Enumeration uses a restricted set of forecasts,
thresholds and paths and checks all relevant prices for those paths.
Run with python -B tests/check_events.py to avoid writing bytecode.
"""

from fractions import Fraction as F
from itertools import combinations_with_replacement
from itertools import product, accumulate
from pathlib import Path

if not __debug__:
    raise RuntimeError("Enable Python assertions before verification")
base = Path(__file__).resolve().parents[1]
from collections import Counter
import sys, csv

sys.path.insert(0, str(base / "src"))
from select_crc import policy as sf


def curve(x):
    return [0] + list(accumulate(x))


def places(V, W):
    k = len(V) - 1
    # Under unit credit a price above one admits no positive decision.
    points = {F(0), F(1)}
    for i in range(1, k + 1):
        points.update(F(a, i) for a in range(i + 1))
        for f in [V, W]:
            for j in range(i):
                h = F(f[i] - f[j], i - j)
                if 0 <= h <= 1:
                    points.add(h)
    pts = sorted(points)
    return pts + [(a + b) / 2 for a, b in zip(pts, pts[1:])] + [F(2)]


stats = Counter()
for k in [1, 2, 3]:
    w = sf.axis(k)
    for dv in product([F(-1), F(0), F(1, 2), F(1)], repeat=k):
        V = curve(dv)
        for D in product([False, True], repeat=k):
            cases = []
            for g in product(*[(0, 1) if flag else (-1, 0, 1) for flag in D]):
                G = curve(g)
                P = curve([x * flag for x, flag in zip(g, D)])
                cases.append((G, P, sf.critical(V, G, P)))
            # Include zero, thresholds that may tie and an infinite cutoff.
            for lam in {
                F(0),
                F(1, 4000),
                F(1, 2000),
                F(1, 1000),
                None,
                *[s for _, _, s in cases],
            }:
                W = [f - (lam or 0) * q for f, q in zip(V, w)]
                L, J = sf.certify(V, D, lam)
                ends = places(V, W)
                checks = []
                for price in ends:
                    selected, penalized = set(), set()
                    for cap in range(k + 1):
                        a = sf.allocate(V, cap, price, lam)
                        sel = max(
                            [
                                j
                                for j in range(cap + 1)
                                if L[j] >= price * j and J[j] >= 0
                            ],
                            key=lambda j: V[j] - price * j,
                        )
                        assert sel >= a
                        assert (sel == a) or V[sel] - price * sel > V[a] - price * a
                        if a:
                            penalized.add(a)
                        stats["individual decisions checked"] += 1
                        if sel:
                            selected.add(sel)
                    assert penalized <= selected
                    checks.append((price, penalized, selected))
                for G, P, S in cases:
                    ea = es = False
                    for p, a, s in checks:

                        def bad(k):
                            return G[k] < P[k] or G[k] < k * p

                        xa = any(bad(j) for j in a)
                        xs = any(bad(j) for j in s)
                        assert not xa or xs
                        stats["price-events checked"] += 1
                        stats["extra Select cases at a fixed price"] += int(
                            xs and not xa
                        )
                        ea |= xa
                        es |= xs
                    assert ea == es == (lam is not None and S > lam)
                    assert ea == any(
                        x < l or x - p < q for x, l, p, q in zip(G, L, P, J)
                    )
                    stats["path-threshold pairs"] += 1
                    stats["joint failures"] += int(ea)
# Test the augmented-sample inequality, finite-rank formula and ties
# on every multiset drawn from three one-call scores.
worlds = [([0, f], [0, 0], [0, 0]) for f in [F(0), F(1, 2), F(1)]]
for m in range(2, 11):
    for idx in combinations_with_replacement(range(3), m):
        vals = [worlds[j] for j in idx]
        scores = [sf.critical(*v0) for v0 in vals]
        for r in range(m):
            for alpha in {F(r, m), F(2 * r + 1, 2 * m)} - {F(0)}:
                full = next(
                    t0
                    for t0 in sorted({0, *scores})
                    if sum(x > t0 for x in scores) <= m * alpha
                )
                fails = 0
                for i in range(m):
                    train = vals[:i] + vals[i + 1 :]
                    tc = sf.calibrate(train, alpha)
                    if not r:
                        assert tc is None
                    else:
                        assert (
                            tc
                            == sorted(scores[:i] + scores[i + 1 :], reverse=True)[r - 1]
                            and tc >= full
                        )
                        fails += int(scores[i] > tc)
                assert fails <= r
                stats["exchangeable score/risk cases"] += 1
assert (
    stats["path-threshold pairs"] == 50843 and stats["price-events checked"] == 736092
)
print(stats)
for file, rule in [("menu", "Surface"), ("certmenu", "Select")]:
    rows = [
        r
        for r in csv.DictReader(
            open(base / "data/summaries" / (file + ".csv"), encoding="utf-8")
        )
        if r["rule"] == rule
        and r["cap"] in ("B50", r["K"])
        and F(r["price"]) == F(3, 10)
    ]
    assert len(rows) == 45
    total = sum(F(r["grid"]) * 10_000 for r in rows)
    assert total == {"Surface": 8854, "Select": 20175}[rule]
    if rule == "Select":
        assert all(F(r["simultaneous"]) == F(1, 20) for r in rows)
    print(rule, "four-price grid", total)

# Reconstruct the running example from the stored forecasts and gain bounds.
rows = list(csv.DictReader(open(base / "data/summaries/case.csv", encoding="utf-8")))
v = [F(round(float(a["forecast"]) * 10**6), 10**6) for a in rows]
t = F(5381567, 4472000000)
W = [x - t * y for x, y in zip(v, sf.axis(20))]
rho = {k: min((W[k] - W[j]) / (k - j) for j in range(k)) for k in range(1, 21)}
assert [k for k in rho if rho[k] > 0] == [16]
print("anchor 16, rho, 16*rho", float(rho[16]), float(16 * rho[16]))
flags = [j in {1, 2, 4, 8, 9} for j in range(1, 21)]
L, J = sf.certify(v, flags, t)
assert L == [int(a["L"]) for a in rows]
assert J == [int(a["J"]) for a in rows]
assert sf.allocate(v, 20, rho[16], t) == 0
assert sf.select(v, flags, 20, rho[16], t) == (16, 1, 0)
for price, cap, expected in [
    (0, 12, (0, 2)),
    (0, 20, (16, 16)),
    (F(1, 20), 20, (0, 16)),
    (F(1, 16), 20, (0, 16)),
    (F(7, 100), 20, (0, 0)),
]:
    a = sf.allocate(v, cap, price, t)
    cand = [
        k
        for k, r in enumerate(rows[: cap + 1])
        if int(r["L"]) >= k * price and int(r["J"]) >= 0
    ]
    s = max(cand, key=lambda k: v[k] - price * k)
    assert expected == (a, s) and sf.select(v, flags, cap, price, t) == (s, L[s], J[s])
    print("cap, price, Surface, eligible, Select", cap, price, a, cand, s)
# The two-call price-grid example in Appendix J.
V = [0, F(1, 4), F(3, 10)]
G = [0, 0, -1]
flags = [False, False]
# sf.axis uses rounded sqrt weights; use the example's linear w explicitly.
w = [0, 1, 2]
W = [v - F(1, 5) * u for u, v in zip(w, V)]
assert W == [0, F(1, 20), -F(1, 10)]
raw = {k: min((W[k] - W[j]) / (k - j) for j in range(k)) for k in (1, 2)}
assert raw[1] == F(1, 20) and raw[2] < 0
from math import ceil

L = [max(-k, ceil(raw[1]) - abs(k - 1)) for k in range(3)]
assert L == [0, 1, 0]
for c0 in [0, F(1, 10), F(1, 5), F(3, 10), F(1, 40)]:
    for B0 in [1, 2]:
        a0 = max(range(B0 + 1), key=lambda j: W[j] - c0 * j)
        s0 = max(
            (j for j in range(B0 + 1) if L[j] >= c0 * j), key=lambda j: V[j] - c0 * j
        )
        assert a0 == int(c0 < F(1, 20))
        assert s0 == (B0 if c0 == 0 else int(c0 < F(1, 4)))
        assert (G[a0] < c0 * a0) == (c0 == F(1, 40))
        assert (G[s0] < c0 * s0) == (0 < c0 < F(1, 4) or (B0 == 2 and c0 == 0))
print("Two-call price-grid example passed")
# Unequal-cost illustration. Change only the order of the costs across batches.
for q1, q2, expected in [(1, 9, F(1, 10)), (9, 1, F(1, 2))]:
    C = [0, q1, q1 + q2]
    V = [0, 1, 2]
    G = [0, 1, 1]
    S = max(
        [0]
        + [
            min(F(V[k] - V[j] - F(G[k], C[k]) * (C[k] - C[j]), k - j) for j in range(k))
            for k in [1, 2]
        ]
    )
    U = [x - F(15, 100) * y - F(1, 10) * i for i, (x, y) in enumerate(zip(V, C))]
    assert S == expected
    print("cumulative costs, score, penalized values", C, S, U)
