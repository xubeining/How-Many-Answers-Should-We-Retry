from study import *
from hull import thresholds, choose, weights, UNIT

N = 20


@njit
def radius(v, g, p, w):
    # All scores are in micro-answer units. Fast path certified for block length <=125.
    a, b, c, d = 0, 1, 0, 1
    for k in range(1, len(v)):
        lo = 0 if g[k] < p[k] else g[k] * UNIT
        x = v[k] * k - lo * k
        y = k * w[k]
        if x * b > a * y:
            a = x
            b = y
        if x * d <= c * y:
            continue
        for j in range(1, k):
            e = (v[k] - v[j]) * k - lo * (k - j)
            u = k * (w[k] - w[j])
            if e * y < x * u:
                x = e
                y = u
            if x * d <= c * y:
                break
        if x * d > c * y:
            c = x
            d = y
    assert a * d >= b * c
    return a, b, c, d


@njit
def batch(idx, p, g, bad, prices, B):
    w = weights(B)
    P = len(prices)
    assert B <= 125
    z = np.zeros((2, P, 14))
    trace = np.zeros((len(idx), N, 10), np.int64)
    for it in range(len(idx)):
        V = np.zeros((N, B + 1), np.int64)
        G = V.copy()
        H = V.copy()
        S = V.copy()
        E = np.zeros((4, N), np.int64)
        for i in range(N):
            for k in range(1, B + 1):
                j = idx[it, i, k - 1]
                V[i, k] = V[i, k - 1] + p[j]
                G[i, k] = G[i, k - 1] + g[j]
                H[i, k] = H[i, k - 1] + int(g[j] < 0)
                S[i, k] = S[i, k - 1] + g[j] * int(bad[j])
            a, b, c, d = radius(V[i], G[i], S[i], w)
            E[0, i] = a
            E[1, i] = b
            E[2, i] = c
            E[3, i] = d
        A, T = thresholds(E[0], E[1])
        C, Dd = thresholds(E[2], E[3])
        failures = 0
        for i in range(N):
            trace[it, i, :4] = E[:, i]
            trace[it, i, 4] = A[i]
            trace[it, i, 5] = T[i]
            trace[it, i, 6] = C[i]
            trace[it, i, 7] = Dd[i]
            assert A[i] * Dd[i] >= C[i] * T[i]
            for h in range(2):
                a, b = (A[i], T[i]) if h == 0 else (C[i], Dd[i])
                miss = E[2, i] * b > E[3, i] * a
                if h == 1:
                    failures += int(miss)
                for pr in range(P):
                    price = prices[pr] * 10000
                    v = V[i] - price * np.arange(B + 1)
                    k = choose(v, w, a, b)
                    if h == 0:
                        previous = k
                    if h == 1:
                        earlier = choose(v, w, A[i], T[i])
                        assert k >= earlier and v[k] >= v[earlier]
                    if pr == 0:
                        trace[it, i, 8 + h] = k
                    loss = G[i, k] < S[i, k] or G[i, k] * UNIT < price * k
                    assert not loss or miss
                    r = z[h, pr]
                    r[0] += k
                    r[1] += G[i, k]
                    r[2] += H[i, k]
                    r[3] += loss
                    r[4] += miss
                    r[5] += k == 0
                    r[6] += 0 < k < B
                    r[7] += k == B
                    r[8] += G[i, k] - price * k / UNIT
                    r[9] += v[k] / UNIT
                    r[10] += G[i, k] < S[i, k]
                    r[11] += C[i] * T[i] < A[i] * Dd[i]
                    r[12] += G[i, k] < 0
                    r[13] += G[i, k] * UNIT < price * k
        assert failures <= 1
    return z / (len(idx) * N), trace


def experiment():
    rows = []
    start = time.time()
    for j, d in enumerate(GROUPS):
        for i in range(5):
            n, ranks, probs, g, keep, safe = data(d, i)
            s = n // N
            rng = np.random.default_rng([20261226, 191, j, i + 101])
            x = np.rint((probs[:, 0] + probs[:, 1] - probs[:, 2]) * UNIT).astype(
                np.int64
            )
            ranks["ByGain"] = np.lexsort((ranks["Relative"], -x)).argsort()
            perm = np.stack(
                [rng.permutation(n)[: s * N].reshape(N, s) for _ in range(500)]
            )
            for key, rank in ranks.items():
                idx = np.take_along_axis(perm, rank[perm].argsort(2), 2)
                K = min(50, s)
                prices = np.array([0, 10, 20, 30], dtype=np.int64)
                z, tr = batch(idx, x, g * keep, safe, prices, K)
                for l, kind in enumerate(["Viable", "Surface"]):
                    for pr, a in enumerate(prices):
                        rows.append(
                            dict(
                                dataset=d,
                                seed=101 + i,
                                order=key,
                                B=K,
                                price=a / 100,
                                rule=kind,
                                **dict(
                                    zip(
                                        "calls gain harm risk simultaneous zero interior full utility predicted shortfall smaller negative negutility".split(),
                                        z[l, pr],
                                    )
                                )
                            )
                        )
        print(d, time.time() - start, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(D / "allcaps_seed.csv", index=False)
    q = df.groupby(["order", "price", "rule"], as_index=False).mean(numeric_only=True)
    print(q.query("order=='Relative'").round(4).to_string(index=False))


if __name__ == "__main__":
    experiment()
