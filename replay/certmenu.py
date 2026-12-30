"""Selection over the propagated certificates, both on the displayed grid and at fraction caps."""

from certify import *


@njit
def sweep(idx, p, g, bad, K):
    w = weights(K)
    z = np.zeros((4, 3, 16))
    assert K <= 125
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
        fails = 0
        for i in range(N):
            L, Rr = certificates(V[i], w, X[i], Y[i], bad[ix[i, :K]])
            violation = (L > G[i]).any() or (Rr > G[i] - S[i]).any()
            assert violation == (A[i] * Y[i] > X[i] * T[i])
            fails += int(violation)
            for h in range(3):
                grid = False
                for l in range(4):
                    c = l * 100000
                    k = 0
                    anycap = False
                    val = 0
                    for j in range(1, K + 1):
                        if Rr[j] < 0 or L[j] * UNIT < c * j:
                            continue
                        v = V[i, j] - c * j
                        if h == 1:
                            v = L[j] * UNIT - c * j
                        if h == 2:
                            v = v * Y[i] - X[i] * w[j]
                        if v > val:
                            k = j
                            val = v
                            if G[i, k] < S[i, k] or G[i, k] * UNIT < c * k:
                                anycap = True
                    grid = grid or anycap
                    assert not grid or violation
                    r = z[l, h]
                    gain = G[i, k]
                    r[0] += k
                    r[1] += gain
                    r[2] += H[i, k]
                    r[3] += gain - k * l / 10
                    r[4] += int(gain < S[i, k] or gain * UNIT < c * k)
                    r[5] += int(k == 0)
                    r[6] += int(0 < k < K)
                    r[7] += L[k]
                    r[8] += L[k] - c * k / UNIT
                    r[9] += int(anycap)
                    r[10] += int(gain < L[k])
                    r[11] += int(violation)
                    r[12] += int(grid)
                    r[13] += int(gain < 0)
                    r[14] += int(gain < S[i, k])
                    r[15] += int(gain * UNIT < c * k)
        assert fails <= 1
    return z / (len(idx) * N)


def run(check_ranks=True):
    rows = []
    start = time.time()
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
            for cap, K in [("B50", min(50, s)), ("30", s * 3 // 10), ("50", s // 2)]:
                z = sweep(idx, x, g * live, bad, K)
                for l in range(4):
                    for h, rule in enumerate(["Select", "Lower", "Surface"]):
                        rows.append(
                            dict(
                                dataset=d,
                                seed=i + 101,
                                cap=cap,
                                K=K,
                                price=l / 10,
                                rule=rule,
                                **dict(
                                    zip(
                                        "calls gain harm utility risk zero interior lower certificate anycap below simultaneous grid negative fallback_loss negutility".split(),
                                        z[l, h],
                                    )
                                )
                            )
                        )
        print(d, time.time() - start, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(D / "certmenu.csv", index=False)
    if not check_ranks:
        return
    v = pd.read_csv(D / "certified_seed.csv").query("order=='Relative'")
    u = df.query("cap=='B50'")
    m = ["dataset", "seed", "price", "rule"]
    keys = sorted(set(v) & set(u) - set(m))
    assert np.allclose(
        u.set_index(m)[keys].sort_index(), v.set_index(m)[keys].sort_index()
    )
    print(
        df.query("rule=='Select'")
        .groupby(["cap", "price"])
        .mean(numeric_only=True)
        .round(4)
        .to_string()
    )


if __name__ == "__main__":
    run()
