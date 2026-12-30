# Reproduce the v16 paper

[Project](../README.md) · [Data dictionary](../data/README.md) · [Figures](figures/README.md) · [Tables](tables/README.md) · [Checks](VERIFICATION.md)

## Start here

Extract the ZIP or clone the repository. Run commands from the directory containing `reproduce.py`. We tested CPython 3.12.7 on Windows with a CPU. The numerical and plotting scripts use local relative paths. Use a fresh environment and leave Python assertions enabled.

```bash
python -m venv .venv
```

Activate it with `.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on macOS or Linux. If activation is unavailable, call the environment's Python executable directly.

```bash
python -m pip install -r requirements.txt
python reproduce.py
```

Once the dependencies are installed, the scripts run offline. They create new files under `build/`. Repeated runs update those generated files. The one-command driver reads the published artifacts without overwriting them.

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

```bash
python -m pip install -r requirements-audit.txt
python reproduce.py --full --theory --check-paper
```

The extra PDF step reads 190 numeric cells in seven tables from the supplied v16 edition and compares their printed values with newly generated tables. It exports nine original PDF vector drawings separately and compares each rendering to its archived counterpart. The PNG and SVG figures always come from the numerical records. They use web typography.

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
