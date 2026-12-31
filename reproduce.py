"""Build the paper's exhibits in build/ without modifying any reference file."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import os
import subprocess
import sys

from src.select_crc.preprint import ARXIV_ID, read_pdf

ROOT = Path(__file__).resolve().parent
BUILD = ROOT / "build"


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def integrity():
    reviewed = set()
    for row in (ROOT / "checksums.sha256").read_text(encoding="utf-8").splitlines():
        h, rel = row.split("  ", 1)
        actual = digest(ROOT / rel)
        if h != actual:
            raise ValueError(f"Checksum mismatch: {rel}")
        reviewed.add(rel)
    print(
        f"Verified {len(reviewed)} released inputs and reference artifacts.", flush=True
    )


def run(script, *options):
    cmd = [sys.executable, "-B", script, *map(str, options)]
    print(f"\n>>> python -B {script} {' '.join(map(str,options))}", flush=True)
    subprocess.run(cmd, cwd=ROOT, check=True)


def compare(family, strict):
    source = ROOT / "docs" / family
    out = BUILD / family
    expected = sorted(p.name for p in source.iterdir() if p.is_file())
    changed = []
    for name in expected:
        a, b = source / name, out / name
        if not b.is_file() or not b.stat().st_size:
            raise FileNotFoundError(b)
        if digest(a) != digest(b):
            if b.suffix in {".svg", ".png"} and not strict:
                changed.append(name)
            else:
                raise ValueError(f"Reference mismatch: {b}")
    if changed:
        print(
            f"Different render bytes for {changed}. Compare rendering libraries and fonts."
        )
    print(f"{family}: {len(expected)-len(changed)} of {len(expected)} identical files.")
    return {"files": len(expected), "different_render_bytes": changed}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--full",
        action="store_true",
        help="Recompute all 16 summaries and the case from per-item arrays first.",
    )
    ap.add_argument(
        "--theory",
        action="store_true",
        help="Check the finite decision, projection and interval examples.",
    )
    ap.add_argument(
        "--check-paper",
        nargs="?",
        const="arxiv",
        metavar="PDF",
        help=f"Check arXiv:{ARXIV_ID} in memory or provide a local PDF. Requires PyMuPDF.",
    )
    ap.add_argument(
        "--strict",
        action="store_true",
        help="Also require byte-identical PNGs and SVGs on the reference platform.",
    )
    ap.add_argument(
        "--verify-only",
        action="store_true",
        help="Check the shipped files without running any experiments.",
    )
    args = ap.parse_args()
    if not __debug__:
        ap.error("Run without -O. Verification uses Python assertions.")
    integrity()
    if args.verify_only:
        return
    if args.check_paper:
        try:
            from tools.paper_figures import extract
        except ModuleNotFoundError as exc:
            if exc.name != "pymupdf":
                raise
            ap.error("Run python -m pip install -r requirements-audit.txt first.")
        from src.select_crc.tables import check_paper

        paper = read_pdf(args.check_paper)
    BUILD.mkdir(exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(BUILD / "mpl-cache"))
    os.environ["PYTHONUTF8"] = "1"
    data = ROOT / "data/summaries"
    case = ROOT / "data/case/paths.csv"
    if args.full:
        data = BUILD / "replay"
        case = BUILD / "paths.csv"
        run("replay/run.py", "--out", data)
        run("replay/export_case.py", "--out", case)
    run("tests/check_results.py", "--data", data)
    run("examples/decision.py")
    if args.theory:
        run("tests/check_events.py")
        run("tests/check_projection.py")
    run(
        "src/select_crc/tables.py",
        "--data",
        data,
        "--out",
        BUILD / "tables",
    )
    run(
        "src/select_crc/figures.py",
        "--data",
        data,
        "--case",
        case,
        "--out",
        BUILD / "figures",
    )
    run("tools/cover.py", "--data", data, "--out", BUILD / "overview.svg")
    if digest(BUILD / "overview.svg") != digest(ROOT / "docs/overview.svg"):
        raise ValueError("README example differs from the reference")
    cells = drawings = None
    if args.check_paper:
        cells = check_paper(BUILD / "tables", paper)
        drawings = extract(paper, BUILD / "paper-figures")
    status = {
        "input": "frozen per-item arrays" if args.full else "reference summaries",
        "arxiv_id": ARXIV_ID if args.check_paper else None,
        "numeric_cells_compared_with_pdf": cells,
        "vector_drawings_checked": drawings,
        "theory_checks": args.theory,
        "tables": compare("tables", args.strict),
        "figures": compare("figures", args.strict),
    }
    (BUILD / "verification.json").write_text(
        json.dumps(status, indent=2) + "\n", encoding="utf-8"
    )
    print("\nDone. Open build/tables/README.md and build/figures/README.md.")


if __name__ == "__main__":
    main()
