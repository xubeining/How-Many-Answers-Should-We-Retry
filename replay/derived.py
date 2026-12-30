"""Derive the two bands, case choices and audits from the experimental outputs."""

from study import D, ROOT, GROUPS, np, pd


def read(name):
    return pd.read_csv(D / (name + ".csv"))


def audit():
    flags = []
    rows = []
    for idx in (0, 1, 4, 7, 8, 2, 3, 5, 6):
        taskname = GROUPS[idx]
        with np.load(ROOT / "inputs" / (taskname + ".npz"), allow_pickle=False) as f:
            y = f["base"].astype(int)
            r = f["target"].astype(int)
            assert set(np.unique(y)) == set(np.unique(r)) == {0, 1}
            assert not np.any(f["bad"] & y.astype(bool))
            assert not np.any(f["veto"] & r.astype(bool))
            assert not np.any(f["same"] & (r != y))
            assert (
                np.sort(f["ranks"], axis=1) == np.arange(len(y))[None, :, None]
            ).all()
            flags.append(
                [
                    taskname,
                    len(y),
                    int(f["bad"].sum()),
                    int(f["veto"].sum()),
                    int(f["same"].sum()),
                ]
            )
            failed = r.sum(0) == 0
            nfail = int((failed * y).sum())
            rows.append(
                dict(
                    dataset=taskname,
                    n=len(y),
                    base=int(y.sum()),
                    base_rate=y.mean() * 100,
                    retry_rate=r.mean() * 100,
                    persistent=nfail,
                    fraction=100 * nfail / y.sum(),
                    never=int((failed * (1 - y)).sum()),
                )
            )
    a = pd.DataFrame(rows)
    a.to_csv(D / "exposure.csv", index=False)
    pd.DataFrame(flags, columns=["dataset", "n", "flag", "veto", "equal"]).to_csv(
        D / "flags.csv", index=False
    )


def balance():
    # The selector sees only pre-purchase quantities, never the realized G or P.
    d = read("case")[["k", "forecast", "L", "J"]]
    k = d.k.to_numpy()
    v = d.forecast.to_numpy()
    assert np.array_equal(k, np.arange(21))
    good = (d.L.to_numpy() >= 0) & (d.J.to_numpy() >= 0)
    u = np.where(good, v, -np.inf)
    picked = np.array([np.argmax(u[: B + 1]) for B in k])
    assert picked[12] == 2 and picked[20] == 16
    assert np.array_equal(k[good], [0, 1, 2, 16])
    assert (d.J.iloc[17:21] < 0).all()
    b = pd.DataFrame(
        {
            "B": k,
            "forecast_at_B": v,
            "L_at_B": d.L,
            "J_at_B": d.J,
            "eligible_at_B": good,
            "chosen_k": picked,
            "best_eligible_forecast": v[picked],
            "unused": k - picked,
        }
    )
    b.to_csv(D / "balance.csv", index=False)


def pooled():
    m = read("menu").query("cap==K")
    c = read("certmenu").query("cap=='B50' and rule=='Select'").copy()
    c["cap"] = c.K
    return pd.concat([m, c], ignore_index=True)


def trade():
    m = pooled()
    t = m.groupby(["rule", "price", "seed"])[["calls", "utility", "grid"]].mean()
    avg = t.groupby(["rule", "price"]).mean()
    sd = t.groupby(["rule", "price"]).std(ddof=1)
    frames = pd.concat([avg.add_suffix("_mean"), sd.add_suffix("_sd")], axis=1)
    frames.to_csv(D / "price_bands.csv")


def bands():
    df = read("curves")
    cols = ["gain", "full_gain", "lower"]
    a = df.groupby(["dataset", "B"])[cols]
    m = a.mean()
    s = a.std(ddof=1)
    assert (a.count() == 5).all().all()
    pd.concat([m.add_suffix("_mean"), s.add_suffix("_sd")], axis=1).to_csv(
        D / "curve_bands.csv"
    )
