"""Disjoint, random equal sized blocks conditional on a fixed archive. Rotation is evaluation only."""

from study import *
from hull import *

N = 20
METHOD = ["Full", "Signed", "All", "Reach", "Oracle"]
cols = "calls gain harm risk shortfall negative loss_util utility predicted zero interior full lower anchor save_gain saved vsAll vsFull front unfunded".split()


@njit
def simulate(sel, p, g, bad, cent, B):
    # g is used for calibration rotations only, held-block selection reads no held signs.
    w = weights(B)
    costs = (cent * 10000) * np.arange(B + 1)
    r = np.zeros((N, 5, 20))
    trace = np.zeros((len(sel), N, 11))
    for it in range(len(sel)):
        V = np.zeros((N, B + 1), np.int64)
        G = V.copy()
        H = V.copy()
        S = V.copy()
        endpoints = np.zeros((4, N), np.int64)
        for i in range(N):
            for k in range(1, B + 1):
                x = sel[it, i, k - 1]
                V[i, k] = V[i, k - 1] + p[x] - cent * 10000
                G[i, k] = G[i, k - 1] + g[x]
                H[i, k] = H[i, k - 1] + int(g[x] < 0)
                S[i, k] = S[i, k - 1] + g[x] * int(bad[x])
            a, b, c, d = calibrate(V[i], w, (G[i] < S[i]) | (G[i] * UNIT < costs))
            endpoints[0, i] = a
            endpoints[1, i] = b
            endpoints[2, i] = c
            endpoints[3, i] = d
        U, T = thresholds(endpoints[0], endpoints[1])
        A, Dd = thresholds(endpoints[2], endpoints[3])
        for i in range(N):
            k0 = choose(V[i], w, 0, 1)
            k1 = choose(V[i], w, U[i], T[i])
            k2 = choose(V[i], w, A[i], Dd[i])
            ko = choose(G[i] * UNIT - costs, w, 0, 1)
            assert k1 <= k2 <= k0 and V[i, k1] <= V[i, k2] <= V[i, k0]
            trace[it, i, 0] = k1
            trace[it, i, 1] = k2
            trace[it, i, 2] = k0
            trace[it, i, 3] = ko
            trace[it, i, 4] = G[i, k2]
            trace[it, i, 5] = G[i, B]
            trace[it, i, 6] = G[i, k1]
            trace[it, i, 7] = U[i]
            trace[it, i, 8] = T[i]
            trace[it, i, 9] = A[i]
            trace[it, i, 10] = Dd[i]
            for j, k in enumerate((B, k0, k1, k2, ko)):
                z = r[i, j]
                score = G[i, k]
                cost = costs[k] / UNIT
                miss = score < S[i, k] or score * UNIT < costs[k]
                z[0] += k
                z[1] += score
                z[2] += H[i, k]
                z[3] += miss
                z[4] += score < S[i, k]
                z[5] += score < 0
                z[6] += score < cost
                z[7] += score - cost
                z[8] += V[i, k] / UNIT
                z[9] += k == 0
                z[10] += 0 < k < B
                z[11] += k == B
                z[12] += A[i] * T[i] < U[i] * Dd[i]
                z[13] += S[i, k]
                z[14] += score - G[i, B]
                z[15] += B - k
                z[16] += k != k1
                z[17] += k != B
                z[18] += score > G[i, B]
                z[19] += score < G[i, B]
    # Because the calibration maximum excludes at most one strictly largest endpoint.
    for j in (2, 3):
        assert np.sum(r[:, j, 3]) <= len(sel)
    return r.sum(axis=0) / (N * len(sel)), trace


def main():
    folder = D
    rows = []
    tic = time.time()
    for j, d in enumerate(GROUPS):
        for i in range(5):
            n, ranks, p, g, live, bad = data(d, i)
            s = n // N
            x = np.rint((p[:, 0] + p[:, 1] - p[:, 2]) * UNIT).astype(np.int64)
            rng = np.random.default_rng([20261226, 191, j, i + 101])
            reps = 500
            perm = np.stack(
                [rng.permutation(n)[: s * N].reshape(N, s) for _ in range(reps)]
            )
            ranks["ByGain"] = np.lexsort((ranks["Relative"], -x)).argsort()
            for key, rank in ranks.items():
                sel = np.take_along_axis(perm, rank[perm].argsort(2), 2)
                for limit, B in [
                    ("B50", min(s, 50)),
                    ("30", 3 * s // 10),
                    ("50", s // 2),
                ]:
                    if key != "Relative" and limit != "B50":
                        continue
                    for price in [0, 10, 20, 30] if key == "Relative" else [0, 10]:
                        z, t = simulate(sel, x, g * live, bad, price, B)
                        for rule, row in zip(METHOD, z):
                            rows.append(
                                dict(
                                    dataset=d,
                                    seed=i + 101,
                                    order=key,
                                    cap=limit,
                                    B=B,
                                    n=s,
                                    price=price / 100,
                                    rule=rule,
                                    **dict(zip(cols, row))
                                )
                            )
        print(d, time.time() - tic, flush=True)
    df = pd.DataFrame(rows)
    df.to_csv(folder / "crc_seed.csv", index=False)
    q = df.groupby(["order", "cap", "price", "rule"], as_index=False).mean(
        numeric_only=True
    )
    print(
        q.query("order=='Relative' and cap=='B50'")[
            [
                "price",
                "rule",
                "calls",
                "gain",
                "harm",
                "risk",
                "utility",
                "lower",
                "vsAll",
                "interior",
            ]
        ]
        .round(4)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
