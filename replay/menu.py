"""Joint event over the displayed grid. Compares one radius per cell, per price, and for the continuum."""

from allcaps import *
from hull import calibrate

LABELS = ["Full", "Signed", "Reach", "Caps", "Surface"]


@njit
def atprice(v, w, loss):
    a, b = 0, 1
    for k in range(1, len(v)):
        if loss[k]:
            x = v[k]
            y = w[k]
            if x * b <= a * y:
                continue
            for j in range(1, k):
                if (v[k] - v[j]) * y < x * (w[k] - w[j]):
                    x = v[k] - v[j]
                    y = w[k] - w[j]
                if x * b <= a * y:
                    break
            if x * b > a * y:
                a = x
                b = y
    return a, b


@njit
def scan(indices, p, g, bad, K):
    w = weights(K)
    z = np.zeros((4, K, 5, 8))
    for ix in indices:
        V = np.zeros((N, K + 1), np.int64)
        G = V.copy()
        S = V.copy()
        H = V.copy()
        A = np.zeros(N, np.int64)
        T = A.copy()
        for i in range(N):
            for k in range(1, K + 1):
                j = ix[i, k - 1]
                V[i, k] = V[i, k - 1] + p[j]
                G[i, k] = G[i, k - 1] + g[j]
                S[i, k] = S[i, k - 1] + g[j] * int(bad[j])
                H[i, k] = H[i, k - 1] + int(g[j] < 0)
            _, _, A[i], T[i] = radius(V[i], G[i], S[i], w)
        X, Y = thresholds(A, T)
        anyfail = np.zeros((N, 5), np.int64)
        for l in range(4):
            price = l * 100000
            v = V - price * np.arange(K + 1)
            loss = (G < S) | (G * UNIT < price * np.arange(K + 1))
            for i in range(N):
                A[i], T[i] = atprice(v[i], w, loss[i])
            D, E = thresholds(A, T)
            for i in range(N):
                assert D[i] * Y[i] <= X[i] * E[i]
            curr = np.zeros((N, 5), np.int64)
            for B in range(1, K + 1):
                for i in range(N):
                    _, _, A[i], T[i] = calibrate(
                        v[i, : B + 1], w[: B + 1], loss[i, : B + 1]
                    )
                U, W = thresholds(A, T)
                point = 0
                for i in range(N):
                    assert U[i] * E[i] <= D[i] * W[i]
                    last = B
                    for h in range(5):
                        k = B
                        if h == 1:
                            k = choose(v[i, : B + 1], w, 0, 1)
                        if h == 2:
                            k = choose(v[i, : B + 1], w, U[i], W[i])
                        if h == 3:
                            k = choose(v[i, : B + 1], w, D[i], E[i])
                        if h == 4:
                            k = choose(v[i, : B + 1], w, X[i], Y[i])
                        assert k <= last
                        last = k
                        if loss[i, k]:
                            curr[i, h] = 1
                            anyfail[i, h] = 1
                            if h == 2:
                                point += 1
                        r = z[l, B - 1, h]
                        r[0] += k
                        r[1] += G[i, k]
                        r[2] += H[i, k]
                        r[3] += int(loss[i, k])
                        r[4] += int(0 < k < B)
                        r[5] += int(k == 0)
                        r[6] += curr[i, h]
                        r[7] += anyfail[i, h]
                assert point <= 1
            assert curr[:, 3].sum() <= 1
        assert anyfail[:, 4].sum() <= 1
    return z / (N * len(indices))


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
            idx = np.take_along_axis(perm, ranks["Relative"][perm].argsort(2), 2)
            K = min(50, s)
            z = scan(idx, x, g * live, bad, K)
            for l in range(4):
                for B in range(1, K + 1):
                    for h, rule in enumerate(LABELS):
                        rows.append(
                            dict(
                                dataset=d,
                                seed=i + 101,
                                K=K,
                                price=l / 10,
                                cap=B,
                                rule=rule,
                                **dict(
                                    zip(
                                        "calls gain harm risk interior zero anycap grid".split(),
                                        z[l, B - 1, h],
                                    )
                                )
                            )
                        )
        print(d, time.time() - start, flush=True)
    df = pd.DataFrame(rows)
    df["utility"] = df.gain - df.price * df.calls
    df.to_csv(D / "menu.csv", index=False)
    t = df.query("cap==K")
    for fn, which in [
        ("allcaps_seed", ["Surface"]),
        ("crc_seed", ["Reach", "Signed", "Full"]),
    ]:
        q = pd.read_csv(D / (fn + ".csv")).query("order=='Relative' and rule in @which")
        if "cap" in q:
            q = q.query("cap=='B50'")
        m = ["dataset", "seed", "price", "rule"]
        keys = ["calls", "gain", "harm", "risk", "interior", "zero", "utility"]
        assert np.allclose(
            q.set_index(m)[keys].sort_index(),
            t.query("rule in @which").set_index(m)[keys].sort_index(),
        )
    print(
        t.groupby(["price", "rule"])[
            ["calls", "gain", "utility", "risk", "anycap", "grid"]
        ]
        .mean()
        .round(5)
    )


if __name__ == "__main__":
    experiment()
