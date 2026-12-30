"""Invert Surface CRC and propagate counts using signs. Exact arithmetic in micro-units."""

from allcaps import *


@njit
def certificates(V, w, a, b, bad):
    K = len(V) - 1
    s = np.zeros(K + 1, np.int64)
    total = np.full(K + 1, -K, np.int64)
    res = total.copy()
    total[0] = 0
    res[0] = 0
    for k in range(1, K + 1):
        s[k] = s[k - 1] + int(not bad[k - 1])
        x = V[k] * b - w[k] * a
        y = k
        if x <= 0:
            continue
        for j in range(1, k):
            d = (V[k] - V[j]) * b - (w[k] - w[j]) * a
            if d * y < x * (k - j):
                x = d
                y = k - j
            if x <= 0:
                break
        if x > 0:
            num = k * x
            den = y * b * UNIT
            total[k] = min(k, (num + den - 1) // den)
            res[k] = max(0, total[k] - k + s[k])
    for k in range(1, K + 1):
        h = s[k] - s[k - 1]
        total[k] = max(total[k], total[k - 1] - h)
        res[k] = max(res[k], res[k - 1] - h)
    for k in range(K, 0, -1):
        total[k - 1] = max(total[k - 1], total[k] - 1)
        res[k - 1] = max(res[k - 1], res[k] - (s[k] - s[k - 1]))
    return np.maximum(total, res), res


@njit
def evaluate(idx, p, g, bad, K):
    w = weights(K)
    z = np.zeros((4, 3, 15))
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
            for l in range(4):
                c = l * 100000
                v = V[i] - c * np.arange(K + 1)
                s = choose(v, w, X[i], Y[i])
                best = 0
                low = 0
                count = 0
                for k in range(1, K + 1):
                    if Rr[k] < 0 or L[k] * UNIT < c * k:
                        continue
                    count += 1
                    if v[k] > v[best]:
                        best = k
                    if L[k] * UNIT - c * k > L[low] * UNIT - c * low:
                        low = k
                assert Rr[s] >= 0 and L[s] * UNIT >= c * s and v[best] >= v[s]
                for h, k in enumerate((s, best, low)):
                    r = z[l, h]
                    gain = G[i, k]
                    u = gain - k * c / UNIT
                    r[0] += k
                    r[1] += gain
                    r[2] += H[i, k]
                    r[3] += u
                    r[4] += int(gain < S[i, k] or u < 0)
                    r[5] += int(k == 0)
                    r[6] += int(0 < k < K)
                    r[7] += L[k]
                    r[8] += L[k] - c * k / UNIT
                    r[9] += int(k != s)
                    r[10] += int(gain < L[k])
                    r[11] += int(violation)
                    r[12] += v[k] / UNIT
                    r[13] += count
                    r[14] += int(gain < S[i, k])
        assert fails <= 1
    return z / (len(idx) * N)


def experiment():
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
            ranks["ByGain"] = np.lexsort((ranks["Relative"], -x)).argsort()
            for key, rank in ranks.items():
                idx = np.take_along_axis(perm, rank[perm].argsort(2), 2)
                K = min(50, s)
                z = evaluate(idx, x, g * live, bad, K)
                for l in range(4):
                    for h, rule in enumerate(["Surface", "Select", "Lower"]):
                        rows.append(
                            dict(
                                dataset=d,
                                seed=i + 101,
                                K=K,
                                price=l / 10,
                                order=key,
                                rule=rule,
                                **dict(
                                    zip(
                                        "calls gain harm utility risk zero interior lower certificate changed below simultaneous predicted feasible fallback_loss".split(),
                                        z[l, h],
                                    )
                                )
                            )
                        )
        print(d, time.time() - start, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(D / "certified_seed.csv", index=False)
    q = df.groupby(["order", "price", "rule"], as_index=False).mean(numeric_only=True)
    print(q.query("order=='Relative'").round(4).to_string(index=False))


if __name__ == "__main__":
    experiment()
