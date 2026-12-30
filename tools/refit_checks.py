"""Summarize the 45 independent refits against the released decisions."""

import argparse
import csv
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def check(source, out):
    rows = []
    for path in sorted((ROOT / "replay/inputs").glob("*.npz")):
        with np.load(path, allow_pickle=False) as ref:
            for i in range(5):
                name = f"{path.stem}_{101+i}.npz"
                with np.load(source / name, allow_pickle=False) as candidate:
                    p, q = candidate["prob"], ref["prob"][i]
                    error = float(np.abs(p - q).max())
                    np.testing.assert_allclose(p, q, rtol=0, atol=1e-12)
                    counts = {}
                    for key, a in [
                        ("guard", ref["ranks"][i, :, -2]),
                        ("relative", ref["ranks"][i, :, -1]),
                        ("keep", ref["keep"][i]),
                    ]:
                        np.testing.assert_array_equal(candidate[key], a)
                        counts[key] = int((candidate[key] != a).sum())

                    def dv(x):
                        return np.rint(1e6 * (x[:, 0] + x[:, 1] - x[:, 2])).astype(
                            np.int64
                        )

                    np.testing.assert_array_equal(dv(p), dv(q))
                    rows.append(
                        [
                            path.stem,
                            i + 101,
                            len(p),
                            *counts.values(),
                            int((dv(p) != dv(q)).sum()),
                            format(error, ".12g"),
                        ]
                    )
    if len(rows) != 45 or sum(x[2] for x in rows) != 64685:
        raise ValueError("Incomplete refit")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "dataset",
                "seed",
                "n",
                "guard_diff",
                "relative_diff",
                "screen_diff",
                "forecast_diff",
                "max_prob_abs_error",
            ]
        )
        writer.writerows(rows)
    print(f"Verified {len(rows)} fits and {sum(x[2] for x in rows):,} paired outcomes.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "build/refit")
    parser.add_argument("--out", type=Path, default=ROOT / "build/refit-checks.csv")
    args = parser.parse_args()
    check(args.input, args.out)
