# Release verification

[Project](../README.md) · [Reproduction guide](REPRODUCE.md) · [Input and exhibit checksums](../checksums.sha256)

We checked this artifact on Windows using CPython 3.12.7. The reference environment used NumPy 1.26.4, pandas 2.2.2, Matplotlib 3.9.2, Numba 0.60.0, SciPy 1.13.1 and scikit-learn 1.5.1. Model inference and benchmark execution were not repeated.

## Numerical replay

| Test | Observed result |
| --- | --- |
| [Full replay](../replay/run.py) | All 16 summary CSVs from per-item arrays matched the archive. The release machine also produced identical CSV bytes on the first complete run. |
| [Worked example](../replay/export_case.py) | Recovered 400 ranked positions, 19 calibration scores and the two zero-price decisions. |
| [Figures](figures/README.md) | Rebuilt 9 PNGs, 9 SVGs and the index. All 19 files matched byte for byte in a clean checkout. |
| [Tables](tables/README.md) | Rebuilt 9 Markdown, 9 CSV and 9 LaTeX files plus the index. All 28 files matched byte for byte. All nine LaTeX fragments compiled. |
| [PDF comparison](../src/select_crc/tables.py) | 190 of 190 numeric cells agreed with [arXiv:2612.49050v1](https://arxiv.org/pdf/2612.49050v1). Table 3 and Appendix C.2 are symbolic transcriptions. |
| [Vector drawings](../tools/paper_figures.py) | The content streams and bounding boxes of all nine exported drawings matched the original figures in the arXiv PDF. The arXiv watermark is excluded. |
| [Model refits](../refit/run.py) | 45 of 45 dataset–round fits passed. Exact agreement for Guard and Relative order, screen decisions and rounded forecast increments. Four probabilities agreed to absolute tolerance 1e-12. |
| [Preparation](../src/preparation/test_preparation.py) | Six tests passed using synthetic inputs. |

The full replay checks shape, columns, row order and values with absolute tolerance 1e-9. The visual byte check is specific to the original plotting environment. The web plots share data with the original figures and have their own layout.

The [refit comparison](refit-checks.csv) was computed from the separately fitted arrays. Recreate those files with `python refit/run.py --all`, then run `python tools/refit_checks.py`. The reported rank and screen disagreements count individual entries.

## Finite checks

| Computation | Cases checked |
| --- | ---: |
| Path and threshold combinations | 50,843 |
| Price events, including boundaries and open intervals | 736,092 |
| Spending and forecast comparisons | 192,408 |
| Exchangeable rank examples | 4,002 |
| Projected feasible sets | 11,226 |
| Exact incremental gain intervals | 27,546 |

The [event checks](../tests/check_events.py) and [projection checks](../tests/check_projection.py) enumerate small cases. The preprint contains the general proofs. The [summary tests](../tests/check_results.py) separately reproduce 64 aggregated comparisons and the 463 wins, 69 ties and 44 losses over 576 dataset-specific comparisons.

## Interpreting the evidence

The 450,000 rotations reuse the same 64,685 retry outcomes. The reported failure rates describe a randomized replay of a fixed archive. Surface and Select share the continuum event, with 22,500 positive cases. Checking four prices detects 8,854 of these for Surface and 20,175 for Select. The latter comparison is sensitive to the grid. The 5% marginal bound assumes exchangeable batches and fixed decision inputs.

Run `python reproduce.py --full --theory --strict` for the offline comparison on the reference platform. To include arXiv, install [the audit dependencies](../requirements-audit.txt) and follow the [PDF comparison instructions](REPRODUCE.md#compare-directly-with-the-preprint). Refitting is a separate stage.
