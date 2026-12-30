"""Recover all 20 paired paths for the illustration in Appendix G."""

import argparse
import csv
from fractions import Fraction
from pathlib import Path

import numpy as np

from surface import critical, certify, select


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("build/case_paths.csv"))
    out = parser.parse_args().out
    if out.resolve().is_relative_to(Path(__file__).resolve().parents[1] / "data"):
        parser.error("Choose an output file outside data/.")
    with np.load(
        Path(__file__).resolve().parent / "inputs" / "CRUXEval-O.npz",
        allow_pickle=False,
    ) as data:
        ranks = data["ranks"][0, :, -1]
        flags = data["bad"]
        p = data["prob"][0]
        predictions = np.rint(1e6 * (p[:, 0] + p[:, 1] - p[:, 2])).astype(np.int64)
        outcomes = (data["target"][0] - data["base"]) * data["keep"][0]

    rng = np.random.default_rng([20261226, 191, 2, 101])
    for _ in range(35):
        perm = rng.permutation(len(flags)).reshape(20, 40)
    idx = np.take_along_axis(perm, ranks[perm].argsort(1), 1)[:, :20]
    test = 16
    rows, scores = [], {}
    for b, order in enumerate(idx):
        forecast = [Fraction(0)]
        gain = [0]
        fallback = [0]
        for k, task in enumerate(order, 1):
            forecast.append(forecast[-1] + Fraction(int(predictions[task]), 10**6))
            gain.append(gain[-1] + int(outcomes[task]))
            fallback.append(fallback[-1] + int(outcomes[task] * flags[task]))
            rows.append(
                dict(
                    block=b,
                    rank=k,
                    predicted_gain_millionths=int(predictions[task]),
                    flag=int(flags[task]),
                    screened_gain=int(outcomes[task]),
                )
            )
        if b != test:
            scores[b] = critical(forecast, gain, fallback)
        else:
            V = forecast
            D = flags[order].tolist()

    cutoff = max(scores.values())
    assert scores[12] == cutoff == Fraction(5381567, 4472 * 10**6)
    L, J = certify(V, D, cutoff)
    assert [i for i in range(21) if L[i] >= 0 and J[i] >= 0] == [0, 1, 2, 16]
    assert [select(V, D, cap, 0, cutoff)[0] for cap in (12, 20)] == [2, 16]
    assert [i for i, flag in enumerate(D, 1) if flag] == [1, 2, 4, 8, 9]
    out.parent.mkdir(exist_ok=True, parents=True)
    with out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    with (Path(__file__).resolve().parents[1] / "data" / "case" / "paths.csv").open(
        newline="", encoding="utf-8"
    ) as f:
        reference = [{k: int(v) for k, v in r.items()} for r in csv.DictReader(f)]
    assert rows == reference, "Mismatch against published data/case/paths.csv"
    print(f"{len(rows)} rows, cutoff {cutoff}, data saved to {out}")


if __name__ == "__main__":
    main()
