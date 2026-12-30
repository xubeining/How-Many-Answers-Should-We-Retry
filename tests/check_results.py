"""Check primary v16 claims independently of the table and figure exporters."""

from pathlib import Path
import argparse
import pandas as pd
import numpy as np

if not __debug__:
    raise RuntimeError("Enable Python assertions before verification")
parser = argparse.ArgumentParser()
parser.add_argument(
    "--data", type=Path, default=Path(__file__).resolve().parents[1] / "data/summaries"
)
D = parser.parse_args().data


def read(name):
    return pd.read_csv(D / (name + ".csv"))


t = pd.concat(
    [
        read("menu").query("cap==K"),
        read("certmenu").query("cap=='B50' and rule!='Surface'"),
    ]
)
assert (t.groupby(["rule", "price"]).size() == 45).all()
bench = read("benchmark")
c = read("certified_seed")
assert (c.groupby(["order", "price", "rule"]).size() == 45).all()
q = t.groupby(["rule", "price"]).mean(numeric_only=True)


def check(x, y, places=2):
    assert abs(x - y) < 0.5000001 * 10**-places, (x, y)


def verify():
    assert len(t) == 1260 and len(c) == 8640
    a = read("exposure").set_index("dataset")
    flags = read("flags").set_index("dataset")
    assert a.n.sum() == 12937 and (a.n == flags.loc[a.index].n).all()
    assert a.base.sum() == 3689 and a.persistent.sum() == 572 and a.never.sum() == 5004
    assert list(flags[["flag", "veto", "equal"]].sum()) == [686, 687, 17775]
    z = read("paircounts").groupby("dataset").mean(numeric_only=True)
    assert list(np.round(z[["fix", "harm", "gain"]].sum(), 1)) == [
        3978.4,
        623.2,
        3355.2,
    ]
    assert np.allclose(z.gain, z["fix"] - z.harm)
    r = read("case").set_index("k")
    assert list(r.index[(r.L >= 0) & (r.J >= 0)]) == [0, 1, 2, 16]
    assert r.loc[16].G == 1 and r.loc[18].G == 0 and r.loc[20].G == 0
    for _, a in read("balance").iterrows():
        h = r[(r.index <= a.B) & (r.L >= 0) & (r.J >= 0)]
        assert a.chosen_k == h.forecast.idxmax()
    for rule, row in [
        ("Reach", 120278),
        ("Caps", 51305),
        ("Surface", 8854),
        ("Select", 20175),
        ("Lower", 17402),
    ]:
        check(q.loc[rule, 0.3].grid * 450000, row, 0)
    assert (c.simultaneous == 0.05).all()
    s = c.query("order=='Relative' and rule=='Select' and price==0")
    check(s.below.mean() * 100, 1.36)
    check(s.lower.mean(), 3.34)
    check(100 * s.risk.mean(), 0.52)
    check(100 * q.loc["Select", 0].gain / q.loc["Full", 0].gain, 92.8, 1)
    check(100 * (1 - q.loc["Select", 0].calls / q.loc["Full", 0].calls), 19.5, 1)
    check(q.loc["Select", 0.2].utility, 2.59)
    check(q.loc["Lower", 0.2].utility, 1.58)
    check(q.loc["Surface", 0.2].utility, 1.19)
    check(100 * bench.query("order=='Relative' and rule=='Select'").dip.mean(), 35.41)
    check(100 * bench.query("order=='Relative' and rule=='Select'").anyneg.mean(), 0.59)
    assert (bench.query("rule=='Direct'").groupby("order").anyneg.mean() > 0).all()
    inside = read("interior").sum(numeric_only=True)
    assert inside.interior == 117479 and inside.n == 450000
    for field, y in [("better", 7.91), ("tied", 35.51), ("worse", 56.59)]:
        check(100 * inside[field] / inside.interior, y)
    check(inside.saved / inside.interior, 19.0)
    check(inside.delta / inside.interior, -1.61)
    shared = read("shared").query("price==0")
    out = shared.groupby("cap").mean(numeric_only=True)
    sweep = read("curves")
    z = shared.merge(
        sweep,
        on=["dataset", "seed", "K", "B"],
        suffixes=["", "_sweep"],
        validate="many_to_one",
    )
    assert len(z) == 90 and np.allclose(z.gain, z.gain_sweep)
    for cap, y in [
        (30, [21, 7.49, 17.99, 6.81, 2.01]),
        (50, [35.56, 11.64, 32.32, 11.03, 4.40]),
    ]:
        for field, item in zip(["B", "full_gain", "calls", "gain", "lower"], y):
            check(z[z.cap == cap][field].mean(), item)
    check(out.loc[50].gain - out.loc[30].gain, 4.22)
    check(out.loc[50].calls - out.loc[30].calls, 14.32)
    check(out.loc[50].less * 100, 0.42)
    check(out.loc[50].more * 100, 66.48)
    gr = sweep.groupby(["dataset", "B"]).mean(numeric_only=True).groupby(level=0)
    assert gr[["gain", "full_gain"]].diff().min().min() >= -1e-10
    tmp = t.groupby(["rule", "price", "seed"]).mean(numeric_only=True)
    for _, r in read("price_bands").iterrows():
        d = tmp.loc[r.rule, r.price]
        for field in ["calls", "utility", "grid"]:
            assert abs(d[field].mean() - r[field + "_mean"]) < 1e-10
            assert abs(d[field].std() - r[field + "_sd"]) < 1e-10
    # Group before comparing. Floating point at a tied mean must not create a win.
    d = (
        c.groupby(["dataset", "order", "price", "rule"])[
            ["utility", "calls", "predicted"]
        ]
        .mean()
        .unstack()
    )
    delta = d.utility.Select - d.utility.Surface
    assert (d.predicted.Select >= d.predicted.Surface - 1e-10).all()
    assert (d.calls.Select >= d.calls.Surface - 1e-10).all()
    assert (delta.groupby(["order", "price"]).mean() > 0).sum() == 64
    assert (
        (delta > 1e-10).sum(),
        (delta.abs() <= 1e-10).sum(),
        (delta < -1e-10).sum(),
    ) == (463, 69, 44)
    print(
        "Verified 12,937 prompts, 64 ranking-price averages, 576 conditional contrasts and the main results."
    )


if __name__ == "__main__":
    verify()
