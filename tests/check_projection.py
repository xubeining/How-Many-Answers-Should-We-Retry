"""Exhaustive projection and comparison checks for Theorems 4 and 8."""

from fractions import Fraction as F
from itertools import accumulate, product
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from select_crc import critical, project, select


def path(steps):
    return [0, *accumulate(steps)]


def check_bands():
    counts = pairs = 0
    for K in range(1, 4):
        w = list(range(K + 1))
        for dv in product([F(-1, 2), 0, F(1, 3), 1], repeat=K):
            V = path(dv)
            for D in product([True, False], repeat=K):
                worlds = []
                for g in product(*[(0, 1) if x else (-1, 0, 1) for x in D]):
                    G = path(g)
                    P = path(z * flag for z, flag in zip(g, D))
                    worlds.append((G, P, critical(V, G, P, weights=w)))
                for t in {None, F(0), F(1, 6), F(1, 2), *(s for _, _, s in worlds)}:
                    ok = [(G, P) for G, P, s in worlds if t is None or s <= t]
                    b = project(V, D, t, weights=w)
                    for k in range(K + 1):
                        attainable = {(P[k], G[k] - P[k]) for G, P in ok}
                        projected = {
                            (p, q)
                            for p in range(b.R[k], b.h[k] + 1)
                            for q in range(b.J[k], b.u[k] + 1)
                            if p + q >= b.T[k]
                        }
                        assert attainable == projected
                        assert (b.L_plus[k] - b.J[k], b.J[k]) in attainable
                        assert b.L[k] <= b.L_plus[k]
                        assert b.eligible(k, 0) == b.eligible(k, 0, exact=True)
                        counts += 1
                        for a in range(k + 1):
                            lo, hi = b.increment(a, k)
                            assert {G[k] - G[a] for G, P in ok} == set(
                                range(int(lo), int(hi) + 1)
                            )
                            pairs += 1
    print(f"Verified {counts:,} projected sets and {pairs:,} exact gain intervals.")


def example():
    # Appendix C.2. At a positive price the two eligibility tests can differ.
    args = ([0, ".6", ".9", "1.6"], [True, False, True], 2, ".1", F(2, 5))
    assert select(*args, weights=[0, 1, 2, 3])[0] == 1
    assert select(*args, weights=[0, 1, 2, 3], exact=True)[0] == 2


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions before verification.")
    example()
    check_bands()
