"""Matched benchmark on the same assignments, measured before and after screening and calibration."""

from certify import (
    data,
    GROUPS,
    D,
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
def replay(idx, p, g, keep, bad, K):
    w = weights(K)
    z = np.zeros((3, 11))
    for ix in idx:
        V = np.zeros((20, K + 1), np.int64)
        G = V.copy()
        H = V.copy()
        S = V.copy()
        A = np.zeros(20, np.int64)
        T = A.copy()
        for i in range(20):
            for k in range(1, K + 1):
                j = ix[i, k - 1]
                v = g[j] * int(keep[j])
                V[i, k] = V[i, k - 1] + p[j]
                G[i, k] = G[i, k - 1] + v
                H[i, k] = H[i, k - 1] + int(v < 0)
                S[i, k] = S[i, k - 1] + v * int(bad[j])
            _, _, A[i], T[i] = radius(V[i], G[i], S[i], w)
        X, Y = thresholds(A, T)
        for i in range(20):
            L, J = certificates(V[i], w, X[i], Y[i], bad[ix[i, :K]])
            k = 0
            raw = 0
            rh = 0
            anyneg = np.zeros(3, np.int64)
            drop = anyneg.copy()
            seen = anyneg.copy()
            for j in range(1, K + 1):
                v = g[ix[i, j - 1]]
                raw += v
                rh += int(v < 0)
                if J[j] >= 0 and L[j] >= 0 and V[i, j] > V[i, k]:
                    k = j
                for h, value in enumerate((raw, G[i, j], G[i, k])):
                    if value < 0:
                        anyneg[h] = 1
                    if value < seen[h]:
                        drop[h] = 1
                    seen[h] = value
            for h in range(3):
                a = K if h < 2 else k
                n = raw if h == 0 else G[i, a]
                harm = rh if h == 0 else H[i, a]
                y = z[h]
                y[0] += a
                y[1] += n
                y[2] += harm
                y[3] += int(n < 0)
                y[4] += anyneg[h]
                y[5] += drop[h]
                y[6] += int(harm > 0)
                y[7] += int(n > 0)
                y[8] += n + harm
                y[9] += int(a == 0)
                y[10] += int(0 < a < K)
            assert anyneg[2] <= int(A[i] * Y[i] > X[i] * T[i])
    return z / (len(idx) * 20)


def main():
    rows = []
    points = []
    for j, d in enumerate(GROUPS):
        for i in range(5):
            n, ranks, p, g, live, bad = data(d, i)
            s = n // 20
            K = min(50, s)
            x = np.rint((p[:, 0] + p[:, 1] - p[:, 2]) * UNIT).astype(np.int64)
            rng = np.random.default_rng([20261226, 191, j, i + 101])
            perm = np.stack(
                [rng.permutation(n)[: s * 20].reshape(20, s) for _ in range(500)]
            )
            ranks["ByGain"] = np.lexsort((ranks["Relative"], -x)).argsort()
            points.append(
                dict(
                    dataset=d,
                    seed=i + 101,
                    examples=n,
                    fix=int((g == 1).sum()),
                    harm=int((g == -1).sum()),
                    unchanged=int((g == 0).sum()),
                    gain=int(g.sum()),
                )
            )
            for key in list(ranks) + ["Random"]:
                idx = (
                    perm
                    if key == "Random"
                    else np.take_along_axis(perm, ranks[key][perm].argsort(2), 2)
                )
                z = replay(idx, x, g, live, bad, K)
                for h, rule in enumerate(("Direct", "Full", "Select")):
                    rows.append(
                        dict(
                            dataset=d,
                            seed=101 + i,
                            K=K,
                            order=key,
                            rule=rule,
                            **dict(
                                zip(
                                    "calls gain harm neg anyneg dip anyharm positive fixes zero interior".split(),
                                    z[h],
                                )
                            )
                        )
                    )
        print(d, flush=True)
    df = pd.DataFrame(rows)
    for file, rule in [("crc_seed", "Full"), ("certified_seed", "Select")]:
        ref = pd.read_csv(D / (file + ".csv")).query("rule==@rule and price==0")
        if "cap" in ref:
            ref = ref.query("cap=='B50'")
        idx = ["dataset", "seed", "order"]
        cols = ["calls", "gain", "harm", "zero", "interior"]
        assert np.allclose(
            df.query("rule==@rule and order!='Random'")
            .set_index(idx)
            .sort_index()[cols],
            ref.set_index(idx).sort_index()[cols],
        )
    assert np.allclose(df.fixes - df.harm, df.gain)
    df.to_csv(D / "benchmark.csv", index=False)
    pd.DataFrame(points).to_csv(D / "paircounts.csv", index=False)
    print(
        df.groupby(["rule", "order"])[["gain", "neg", "anyneg", "dip"]]
        .mean()
        .round(4)
        .loc["Direct"]
    )
    print(
        df.query("order=='Relative'")
        .groupby("rule")
        .mean(numeric_only=True)
        .round(4)
        .to_string()
    )


if __name__ == "__main__":
    main()
