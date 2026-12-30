"""The worked CRUXEval-O decision. Run with plain Python from any directory."""

import csv
from fractions import Fraction as F
from itertools import accumulate
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from select_crc import allocate, calibrate, project, select


def cumulative(values):
    return [0, *accumulate(values)]


def observed(rows):
    forecast = cumulative(F(int(r["predicted_gain_millionths"]), 10**6) for r in rows)
    flags = [bool(int(r["flag"])) for r in rows]
    return forecast, flags


def graded(rows):
    V, flags = observed(rows)
    g = [int(r["screened_gain"]) for r in rows]
    return V, cumulative(g), cumulative(x * bad for x, bad in zip(g, flags))


def main():
    blocks = [[] for _ in range(20)]
    with (ROOT / "data/case/paths.csv").open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            blocks[int(row["block"])].append(row)
    deployment = blocks.pop(16)
    cutoff = calibrate([graded(b) for b in blocks], alpha="0.05")
    V, D = observed(deployment)
    bands = project(V, D, cutoff)
    print(f"19 calibration blocks, cutoff = {cutoff}")
    print(f"At zero price, eligible purchases = {bands.eligible(20,0)}")
    print("cap   price   Surface   Select   certified utility")
    proposals = []
    for cap, c in [(12, "0"), (20, "0"), (20, ".05"), (20, ".0625"), (20, ".07")]:
        a = allocate(V, cap, c, cutoff)
        k, L, J = select(V, D, cap, c, cutoff)
        print(f"{cap:3} {float(c):7.4f} {a:9} {k:8} {float(L-F(c)*k):18.2f}")
        proposals.append(k)
    print(
        "Theorem 8, extra utility at .05:",
        tuple(map(float, bands.increment(0, 16, ".05"))),
    )
    # Reveal the deployment outcomes only after making the decisions.
    _, G, _ = graded(deployment)
    print("Realized net gains at 16, 18 and 20 retries:", [G[k] for k in [16, 18, 20]])
    assert cutoff == F(5381567, 4472000000)
    assert proposals == [2, 16, 16, 16, 0]
    assert bands.increment(2, 16) == (0, 14)
    assert bands.increment(0, 16, ".05") == (F(1, 5), F(76, 5))


if __name__ == "__main__":
    main()
