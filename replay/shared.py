"""Compare 30% with 50% under one calibration at half the deployment size."""

from certify import *


@njit
def matched(idx, p, g, bad, K, B):
    w = weights(K)
    z = np.zeros((4, 2, 10))
    for ix in idx:
        V = np.zeros((N, K + 1), np.int64)
        G = V.copy()
        H = V.copy()
        S = V.copy()
        A = np.zeros(N, np.int64)
        T = A.copy()
        for i in range(N):
            for k in range(1, K + 1):
                j = ix[i, k - 1]
                V[i, k] = V[i, k - 1] + p[j]
                G[i, k] = G[i, k - 1] + g[j]
                H[i, k] = H[i, k - 1] + int(g[j] < 0)
                S[i, k] = S[i, k - 1] + g[j] * int(bad[j])
            _, _, A[i], T[i] = radius(V[i], G[i], S[i], w)
        X, Y = thresholds(A, T)
        for i in range(N):
            L, Rr = certificates(V[i], w, X[i], Y[i], bad[ix[i, :K]])
            for l in range(4):
                c = l * 100000
                k = 0
                for h, cap in enumerate((B, K)):
                    prev = k
                    for j in range(prev + 1, cap + 1):
                        if (
                            Rr[j] >= 0
                            and L[j] * UNIT >= c * j
                            and V[i, j] - c * j > V[i, k] - c * k
                        ):
                            k = j
                    r = z[l, h]
                    gain = G[i, k]
                    r[0] += k
                    r[1] += gain
                    r[2] += H[i, k]
                    r[3] += gain - k * l / 10
                    r[4] += int(gain < S[i, k] or gain * UNIT < c * k)
                    r[5] += int(k == 0)
                    r[6] += int(0 < k < cap)
                    r[7] += L[k]
                    r[8] += int(gain < G[i, prev])
                    r[9] += int(gain > G[i, prev])
    return z / (len(idx) * N)


def main():
    rows = []
    for j, d in enumerate(GROUPS):
        for i in range(5):
            n, ranks, p, g, live, bad = data(d, i)
            s = n // N
            x = np.rint((p[:, 0] + p[:, 1] - p[:, 2]) * UNIT).astype(np.int64)
            rng = np.random.default_rng([20261226, 191, j, i + 101])
            perm = np.stack(
                [rng.permutation(n)[: s * N].reshape(N, s) for _ in range(500)]
            )
            idx = np.take_along_axis(perm, ranks["Relative"][perm].argsort(2), 2)
            z = matched(idx, x, g * live, bad, s // 2, s * 3 // 10)
            for l in range(4):
                for h, cap in enumerate([30, 50]):
                    rows.append(
                        dict(
                            dataset=d,
                            seed=i + 101,
                            cap=cap,
                            K=s // 2,
                            B=s * cap // 100,
                            price=l / 10,
                            **dict(
                                zip(
                                    "calls gain harm utility risk zero interior lower less more".split(),
                                    z[l, h],
                                )
                            )
                        )
                    )
    df = pd.DataFrame(rows)
    v = pd.read_csv(D / "certmenu.csv").query("rule=='Select' and cap=='50'")
    m = ["dataset", "seed", "price"]
    keys = [
        "K",
        "calls",
        "gain",
        "harm",
        "utility",
        "risk",
        "zero",
        "interior",
        "lower",
    ]
    assert np.allclose(
        df.query("cap==50").set_index(m)[keys].sort_index(),
        v.set_index(m)[keys].sort_index(),
    )
    df.to_csv(D / "shared.csv", index=False)
    print(df.groupby(["cap", "price"]).mean(numeric_only=True).round(5).to_string())


if __name__ == "__main__":
    main()
