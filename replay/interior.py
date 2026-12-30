"""Relative, free quota. Compare Select with screened Full only on interior choices."""

from certify import (
    data,
    GROUPS,
    D,
    N,
    UNIT,
    weights,
    thresholds,
    radius,
    certificates,
    njit,
    np,
    pd,
)


@njit
def interior_counts(idx, p, g, bad, K):
    w = weights(K)
    out = np.zeros(11, np.int64)
    for ix in idx:
        V = np.zeros((N, K + 1), np.int64)
        G, P = V.copy(), V.copy()
        a = np.zeros(N, np.int64)
        b = a.copy()
        for i in range(N):
            for j in range(1, K + 1):
                t = ix[i, j - 1]
                V[i, j] = V[i, j - 1] + p[t]
                G[i, j] = G[i, j - 1] + g[t]
                P[i, j] = P[i, j - 1] + g[t] * int(bad[t])
            _, _, a[i], b[i] = radius(V[i], G[i], P[i], w)
        x, y = thresholds(a, b)
        for i in range(N):
            L, J = certificates(V[i], w, x[i], y[i], bad[ix[i, :K]])
            k = 0
            for j in range(1, K + 1):
                if L[j] >= 0 and J[j] >= 0 and V[i, j] > V[i, k]:
                    k = j
            out[0] += 1
            if 0 < k < K:
                diff = G[i, k] - G[i, K]
                out[1] += 1
                out[2] += int(diff > 0)
                out[3] += int(diff == 0)
                out[4] += int(diff < 0)
                out[5] += K - k
                out[6] += diff
            out[7] += k
            out[8] += G[i, k]
            out[9] += G[i, K]
            out[10] += int(k == 0)
    return out


def main():
    assert N == 20
    ref = (
        pd.read_csv(D / "benchmark.csv")
        .query("order == 'Relative'")
        .set_index(["dataset", "seed", "rule"])
    )
    rows = []
    keys = "n interior better tied worse saved delta all_calls all_gain full_gain zero".split()
    for j, d in enumerate(GROUPS):
        for i in range(5):
            n, ranks, p, g, live, bad = data(d, i)
            s = n // N
            K = min(50, s)
            x = np.rint((p[:, 0] + p[:, 1] - p[:, 2]) * UNIT).astype(np.int64)
            rng = np.random.default_rng([20261226, 191, j, 101 + i])
            perm = np.stack(
                [rng.permutation(n)[: s * N].reshape(N, s) for _ in range(500)]
            )
            idx = np.take_along_axis(perm, ranks["Relative"][perm].argsort(2), 2)
            z = interior_counts(idx, x, g * live, bad, K)
            assert z[0] == 10000 and z[1] == sum(z[2:5])
            assert z[5] + K * z[10] + z[7] == K * z[0]
            r = ref.loc[d, 101 + i, "Select"]
            assert K == r.K
            expected = (
                np.array(
                    [
                        r.interior,
                        r.calls,
                        r.gain,
                        ref.loc[d, 101 + i, "Full"].gain,
                        r.zero,
                    ]
                )
                * z[0]
            )
            assert np.allclose(z[[1, 7, 8, 9, 10]], expected, rtol=0, atol=1e-8)
            rows.append(dict(dataset=d, seed=101 + i, K=K, **dict(zip(keys, z))))
    df = pd.DataFrame(rows)
    assert len(df) == 45
    df.to_csv(D / "interior.csv", index=False)
    out = df.groupby("dataset")[keys].sum()
    out.loc["Total"] = out.sum()
    print(out.to_string())
    print(
        out[["better", "tied", "worse", "saved", "delta"]]
        .div(out.interior, axis=0)
        .round(6)
        .to_string()
    )


if __name__ == "__main__":
    main()
