"""Illustrative rotation. Reproduce the public API using calibration paths only."""

from study import D, GROUPS, data, np, pd
from surface import calibrate, select, certify, allocate
from fractions import Fraction as F


def pickcase():
    j = 2
    i = 0
    d = GROUPS[j]
    n, ranks, p, g, live, bad = data(d, i)
    s = n // 20
    K = s // 2
    B = s * 3 // 10
    x = np.rint((p[:, 0] + p[:, 1] - p[:, 2]) * 1e6).astype(np.int64)
    rng = np.random.default_rng([20261226, 191, j, i + 101])
    perm = np.stack([rng.permutation(n)[: s * 20].reshape(20, s) for _ in range(500)])
    idx = np.take_along_axis(perm, ranks["Relative"][perm].argsort(2), 2)[:, :, :K]

    def prefix(a):
        return np.pad(np.cumsum(a[idx], axis=2), ((0, 0), (0, 0), (1, 0)))

    v = prefix(x)
    G = prefix(g * live)
    P = prefix(g * live * bad)
    from certify import radius as score, certificates, weights, thresholds

    w = weights(K)
    candidates = []
    for f in range(len(idx)):
        ends = np.array([score(v[f, l], G[f, l], P[f, l], w) for l in range(20)])
        xx, yy = thresholds(ends[:, 2], ends[:, 3])
        for h in range(20):
            l, r = certificates(v[f, h], w, xx[h], yy[h], bad[idx[f, h]])
            scoreline = np.where(np.minimum(l, r) >= 0, v[f, h], -1)
            a = scoreline[: B + 1].argmax()
            b = scoreline.argmax()
            z = G[f, h]
            if (
                a >= 2
                and b > a
                and b < K
                and z[b] > z[K]
                and z[b] >= l[b]
                and z[b] >= z[a]
            ):
                candidates.append(
                    (
                        int(l[b] > 0),
                        int(z[b] > z[a]),
                        int(G[f, h, K] < G[f, h, B]),
                        -f,
                        -h,
                    )
                )
    print(sorted(candidates, reverse=True)[:3])
    for _, _, _, f0, h0 in sorted(candidates, reverse=True):
        f, h = -f0, -h0
        paths = [
            ([F(int(w), 10**6) for w in v[f, l]], G[f, l].tolist(), P[f, l].tolist())
            for l in range(20)
        ]
        forecast = paths[h][0]
        radius = calibrate(paths[:h] + paths[h + 1 :])
        flags = bad[idx[f, h]].tolist()
        l, r = certify(forecast, flags, radius)
        a = select(forecast, flags, B, 0, radius)[0]
        b = select(forecast, flags, K, 0, radius)[0]
        z = G[f, h]
        assert (
            a >= 2 and b > a and b < K and z[b] > z[K] and z[b] >= l[b] and z[b] >= z[a]
        )
        out = pd.DataFrame(
            dict(
                partition=f,
                rotation=h,
                k=range(K + 1),
                forecast=v[f, h] * 1.0e-6,
                G=z,
                L=l,
                J=r,
                P=P[f, h],
                feasible=np.minimum(l, r) >= 0,
            )
        )
        print(f, h, a, b, radius)
        print(out.round(3).to_string(index=False))
        out.to_csv(D / "case.csv", index=False)
        from surface import critical

        scores = sorted(float(critical(*z)) * 1000 for z in paths[:h] + paths[h + 1 :])
        print("Figure 2 scores x 1000", ", ".join(f"{x:.3f}" for x in scores))
        assert (f, h, a, b) == (34, 16, 2, 16)
        assert out.k[out.feasible].tolist() == [0, 1, 2, 16]
        return
    raise RuntimeError("no example")


if __name__ == "__main__":
    pickcase()
