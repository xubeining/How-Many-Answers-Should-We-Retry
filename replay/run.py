"""Rebuild the v16 replay from numerical per-item inputs and compare to frozen CSVs."""

import argparse
import os
import time
from pathlib import Path


def main():
    if not __debug__:
        raise RuntimeError("Enable Python assertions for the replay checks.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("build/replay"))
    parser.add_argument(
        "--quick",
        action="store_true",
        help="Relative only, plus the case and flag audit.",
    )
    args = parser.parse_args()
    expected = Path(__file__).resolve().parents[1] / "data" / "summaries"
    dest = args.out.resolve()
    if dest.is_relative_to(expected.resolve()):
        parser.error("Choose a separate output folder. Reference CSVs are read-only.")
    os.environ["SELECT_CRC_REPLAY_OUT"] = str(dest)
    import pandas as pd
    import allcaps, benchmark, case, certmenu, certify, crc, curves, derived, interior, menu, shared

    stages = [
        (derived.audit, "flags exposure"),
        (case.pickcase, "case"),
        (derived.balance, "balance"),
    ]
    if not args.quick:
        stages += [
            (crc.main, "crc_seed"),
            (allcaps.experiment, "allcaps_seed"),
            (menu.experiment, "menu"),
            (certify.experiment, "certified_seed"),
        ]
    stages += [(lambda: certmenu.run(check_ranks=not args.quick), "certmenu")]
    if not args.quick:
        stages += [
            (shared.main, "shared"),
            (curves.main, "curves"),
            (benchmark.main, "benchmark paircounts"),
            (interior.main, "interior"),
            (derived.trade, "price_bands"),
            (derived.bands, "curve_bands"),
        ]
    t0 = time.monotonic()
    count = 0
    for stage, names in stages:
        print(f"Rebuilding {names} ...", flush=True)
        stage()
        for key in names.split():
            name = key + ".csv"
            actual = pd.read_csv(dest / name, float_precision="round_trip")
            reference = pd.read_csv(expected / name, float_precision="round_trip")
            pd.testing.assert_frame_equal(
                actual, reference, rtol=0, atol=1e-9, check_exact=False
            )
            print(f"PASS {name}, {len(actual):,} rows", flush=True)
            count += 1
    print(f"Verified {count} CSVs in {time.monotonic() - t0:.1f}s. Output: {dest}")


if __name__ == "__main__":
    main()
