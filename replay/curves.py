"""Every zero-price cap on the 50% calibration used by shared.py."""

import numpy as np
import pandas as pd
from numba import njit
from shared import (
    D,
    GROUPS,
    N,
    UNIT,
    data,
    weights,
    radius,
    thresholds,
    certificates,
    matched,
)

REPS = 500
METRICS = (
    "calls gain harm lower risk full_gain full_harm full_risk "
    "zero interior anycap negative below oracle_gain less more "
    "full_lower full_eligible"
).split()


@njit
def sweep(idx, pred, signs, bad, K, b30):
    assert N == 20 and 0 < b30 < K <= 125
    w = weights(K)
    sums = np.zeros((K + 1, 18), np.int64)
    for ix in idx:
        V = np.zeros((N, K + 1), np.int64)
        G = V.copy()
        H = V.copy()
        P = V.copy()
        A = np.zeros(N, np.int64)
        T = A.copy()
        for i in range(N):
            for j in range(1, K + 1):
                t = ix[i, j - 1]
                V[i, j] = V[i, j - 1] + pred[t]
                G[i, j] = G[i, j - 1] + signs[t]
                H[i, j] = H[i, j - 1] + int(signs[t] < 0)
                P[i, j] = P[i, j - 1] + signs[t] * int(bad[t])
            _, _, A[i], T[i] = radius(V[i], G[i], P[i], w)
        X, Y = thresholds(A, T)
        violations = 0
        for i in range(N):
            # Hold the calibration horizon fixed while varying the cap.
            L, J = certificates(V[i], w, X[i], Y[i], bad[ix[i, :K]])
            fail_band = (L > G[i]).any() or (J > G[i] - P[i]).any()
            assert fail_band == (A[i] * Y[i] > X[i] * T[i])
            violations += int(fail_band)
            k = oracle = ref = 0
            anycap = False
            for B in range(K + 1):
                feasible = L[B] >= 0 and J[B] >= 0
                if feasible and V[i, B] > V[i, k]:
                    k = B
                assert L[k] >= 0 and J[k] >= 0 and k <= B
                gain = G[i, k]
                failure = gain < P[i, k] or gain < 0
                anycap = anycap or failure
                assert not anycap or fail_band
                oracle = max(oracle, G[i, B])
                r = sums[B]
                r[0] += k
                r[1] += gain
                r[2] += H[i, k]
                r[3] += L[k]
                r[4] += int(failure)
                r[5] += G[i, B]
                r[6] += H[i, B]
                r[7] += int(G[i, B] < P[i, B] or G[i, B] < 0)
                r[8] += int(k == 0)
                r[9] += int(0 < k < B)
                r[10] += int(anycap)
                r[11] += int(gain < 0)
                r[12] += int(gain < L[k])
                r[13] += oracle
                # Match shared.py, which compares 30% to zero and 50% to 30%.
                r[14] += int(gain < ref)
                r[15] += int(gain > ref)
                r[16] += L[B]
                r[17] += int(feasible)
                if B == b30:
                    ref = gain
        assert violations <= 1
    return sums / (N * len(idx))


def compare(ref, obs, fields):
    index = ["dataset", "seed", "B"]
    left = ref.set_index(index)[fields].sort_index()
    right = obs.set_index(index)[fields].sort_index()
    assert len(left) == len(right) == 90
    pd.testing.assert_frame_equal(left, right, check_exact=True)
    print("Matched exactly", len(left), "rows x", len(fields), "metrics", flush=True)


def main():
    frames = []
    for j, d in enumerate(GROUPS):
        for i in range(5):
            n, ranks, p, g, live, bad = data(d, i)
            s = n // N
            K, b30 = s // 2, s * 3 // 10
            x = np.rint((p[:, 0] + p[:, 1] - p[:, 2]) * UNIT).astype(np.int64)
            rng = np.random.default_rng([20261226, 191, j, i + 101])
            perm = np.stack(
                [rng.permutation(n)[: s * N].reshape(N, s) for _ in range(REPS)]
            )
            idx = np.take_along_axis(perm, ranks["Relative"][perm].argsort(2), 2)
            z = sweep(idx, x, g * live, bad, K, b30)
            expected = matched(idx, x, g * live, bad, K, b30)[0]
            assert np.array_equal(
                z[[b30, K]][:, [0, 1, 2, 1, 4, 8, 9, 3, 14, 15]], expected
            )
            assert (np.diff(z[:, [0, 10, 13]], axis=0) >= 0).all()
            assert z[-1, 10] <= 0.05 and z[0, 8] == 1 and z[0, 17] == 1
            assert not np.any(z[0, :8])
            frame = pd.DataFrame(
                {
                    "dataset": d,
                    "seed": 101 + i,
                    "s": s,
                    "K": K,
                    "B": np.arange(K + 1, dtype=np.int64),
                }
            )
            frame[METRICS] = z
            frame["utility"] = frame.gain
            frames.append(frame)
        print(d, "s", s, "K", K, flush=True)
    df = pd.concat(frames, ignore_index=True)
    end = df[(df.B == df.K) | (df.B == df.s * 3 // 10)]
    ref = pd.read_csv(D / "shared.csv", float_precision="round_trip").query("price==0")
    compare(
        ref, end, "K calls gain harm utility risk zero interior lower less more".split()
    )
    full = pd.read_csv(D / "crc_seed.csv", float_precision="round_trip").query(
        "price==0 and order=='Relative' and rule=='Full' and cap in ['30','50']"
    )
    full = full.rename(columns={k: "full_" + k for k in ("gain", "harm", "risk")})
    compare(full, end, ["full_gain", "full_harm", "full_risk"])
    assert len(df) == sum(len(f) for f in frames) and len(frames) == 45
    df.to_csv(D / "curves.csv", index=False)
    print("Rows", len(df), "decisions", len(df) * N * REPS)
    print(
        df[df.B == df.K]
        .groupby("dataset")[
            ["calls", "gain", "harm", "lower", "risk", "full_gain", "anycap"]
        ]
        .mean()
        .round(5)
    )


if __name__ == "__main__":
    main()
