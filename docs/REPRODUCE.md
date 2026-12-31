# Reproduce the results in [arXiv:2612.49050](https://arxiv.org/abs/2612.49050)

[Project](../README.md) · [Data dictionary](../data/README.md) · [Figures](figures/README.md) · [Tables](tables/README.md) · [Checks](VERIFICATION.md)

## Start here

Download the [main branch ZIP](https://github.com/xubeining/How-Many-Answers-Should-We-Retry/archive/refs/heads/main.zip) and extract it, or clone the repository. Open a terminal in the folder containing `reproduce.py`. Run `python --version` and check that it reports Python 3.12. We tested CPython 3.12.7 on Windows with a CPU.

```bash
python -m venv .venv
```

Activate the environment with `.\.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS or Linux. If activation is unavailable, replace `python` in the commands below with `.\.venv\Scripts\python.exe` on Windows or `.venv/bin/python` on macOS or Linux. Leave Python assertions enabled.

```bash
python -m pip install -r requirements.txt
python reproduce.py --verify-only
python reproduce.py
```

The integrity check should report 73 verified files. The default run finishes with `Done.` and writes [figures](figures/README.md) and [tables](tables/README.md) under `build/`. Repeated runs update only generated files. After installing dependencies, you can reproduce all numerical results and plots offline without the PDF. The optional [paper comparison](#compare-directly-with-the-preprint) can use an online or local PDF.

## Choose a starting point

| Command | Input | Result |
| --- | --- | --- |
| `python examples/decision.py` | 400 ranked positions, standard library only | Exact threshold, choices, margins and realized gains for the case in Appendix G |
| `python reproduce.py --verify-only` | Checksums and released files, standard library only | File integrity check |
| `python reproduce.py` | 16 summary CSVs and Appendix G paths | 9 tables, 9 figures and the README illustration |
| `python replay/run.py --quick --out build/quick` | Individual frozen arrays | Five summary checks including all Relative rotations |
| `python reproduce.py --full` | Individual frozen arrays | Regenerates all 16 CSVs, the held-out example and all exhibits. Allow several minutes for CPU replay and Numba compilation |
| `python reproduce.py --theory` | Small enumerated populations plus summaries | Decision identities, projected sets, interval checks and exhibits |
| `python refit/run.py --all` | Numerical feature matrices, donor masks and grades | 45 fits checked against per-item rankings, screening and forecasts. Install [refit requirements](../refit/requirements.txt) separately |

The full replay starts at the numerical records. A separate refit tests that the feature matrices reproduce the inputs to those records. [Preparation](../src/preparation/README.md) documents how model outputs entered the study. Neither the refit nor the replay regenerates the original text. No API calls or new benchmark executions take place.

## Compare directly with the preprint

The page links and checks use [arXiv:2612.49050v1](https://arxiv.org/pdf/2612.49050v1) because later versions can move the tables. The repository contains no paper PDF. To read the published PDF into memory and check the reproduced tables and original figures, run

```bash
python -m pip install -r requirements-audit.txt
python reproduce.py --check-paper
```

**Offline option.** Download [the v1 PDF](https://arxiv.org/pdf/2612.49050v1) separately and pass its path after `--check-paper`. For example, if you saved it one directory above the repository, run

```bash
python reproduce.py --check-paper "../2612.49050v1.pdf"
```

The check compares 190 numeric cells in seven tables and exports nine vector drawings to `build/paper-figures/`. It checks each drawing's PDF content stream and bounding box against the source. The PNG and SVG files in `build/figures/` are always drawn from numerical records. The page links in the [tables](tables/README.md) and [figures](figures/README.md) open the corresponding arXiv pages.

Add `--full --theory` to include the per-item replay and finite checks. A successful paper comparison records `numeric_cells_compared_with_pdf` equal to 190 and `vector_drawings_checked` equal to 9 in `build/verification.json`. Both fields are null when you omit `--check-paper`.

Add `--strict` to require identical bytes for the regenerated PNG and SVG files on the reference platform. Other platforms can write different line endings, rasterization or font metadata. Without this switch, the verifier reports byte differences for the two rendering formats. It still requires the same tables, successful numerical assertions and a complete output set. Review `build/verification.json` after a run.

## Map the paper to code

| Paper | Material | Starting point |
| --- | --- | --- |
| Eq. (4), Lemma 2, Eq. (10) | Surface selection, score and rank calibration | [policy.py](../src/select_crc/policy.py) |
| Theorem 4, Proposition 5, Eq. (16) | Exact set, evaluated rule and forecast ordering | [policy.py](../src/select_crc/policy.py) · [check_events.py](../tests/check_events.py) |
| Theorem 8, Appendix D.17 | Exact utility increments for any two prefixes | [check_projection.py](../tests/check_projection.py) · [worked example](../examples/decision.py) |
| Tables 1–2, Figures 3–4 and 7–9 | Spending, screening, rankings, prices and shared budgets | [per-item replay](../replay/README.md) |
| Table 3, Appendix B.1 and C.2 | Calibration scopes, finite example and symbolic projection | [table derivations](../src/select_crc/tables.py) |
| Table 4 and Figure 1 | Paired outcomes before screening | [derived.py](../replay/derived.py) · [benchmark.py](../replay/benchmark.py) |
| Table 5 and Appendix J | Four-price grid and the complete continuum | [certmenu.py](../replay/certmenu.py) |
| Figures 2, 5 and 6 | CRUXEval-O case, partition 34, block 16 | [export_case.py](../replay/export_case.py) · [figure_case.py](../src/select_crc/figure_case.py) |
| Appendix D.12 and D.17 | Closed-form rank risks and two purchase comparisons | [numeric derivations](../src/select_crc/tables.py) |
| Appendices E–F | Acquisition, flags, observations and cross-fitting | [preparation](../src/preparation/README.md) · [refit](../refit/README.md) |

## Interpret the two designs

**Main comparison.** Within each dataset and round, take 500 permutations. Drop the remainder after forming 20 equal blocks. Each block serves as the new batch once. The other 19 provide the calibration cutoff at risk target 0.05. The horizon is the smaller of 50 and the block size. Keep ranking, forecasts, screen, weights and possible retry outcomes fixed as the cap and price change. The 16 ranking comparisons recalibrate each order separately.

**Quota sweep.** The horizon in Table 2 and Figure 7 is half the block size, rounded down. Compare the 30% and 50% caps at this common cutoff. The largest cap can exceed 50 here. The flags can restrict the feasible set even at zero price. Every replay uses Eq. (16), which may be conservative at positive prices compared with Eq. (15).

## Use the policy in a new application

```python
from src.select_crc import calibrate, select

# Each historical triple contains cumulative forecast V, gain G and fallback P.
# This tiny example illustrates the interface, using repeated synthetic records.
history = [([0, "0.6", "0.8"], [0, 1, 1], [0, 0, 0])] * 19
cutoff = calibrate(history, alpha="0.05")
k, gain_floor, margin_floor = select(
    [0, "0.6", "0.8"], [False, False], cap=2, price="0.10", threshold=cutoff
)
print(k, gain_floor, margin_floor)
```

Use decimal strings or exact fractions. V, G and P include position zero. The flags describe positions 1 through K. A flag must certify an incorrect original under the grader. If none is available, leave all flags false. The new batch's hidden grades never enter the decision. The optional `exact=True` computes the refined projection in Theorem 4. The experiments use the default.
