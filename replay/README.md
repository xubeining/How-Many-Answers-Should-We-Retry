# Numerical replay

Rebuild the 16 empirical summaries for the paper from the nine per-item archives in [inputs](inputs). These arrays contain the frozen rankings, forecasts, screen decisions and grades used for the reported Qwen3-0.6B / Qwen3-4B replays. This stage needs no network, model calls, source prompts, generated text or grader runtimes. It reproduces the allocation experiments conditional on the original generations and grading.

### Run from the repository root

Tested on CPython 3.12. Use a fresh environment and leave assertions enabled.

~~~sh
python -m pip install -r replay/requirements.txt
python -B replay/run.py --quick --out build/quick
python -B replay/run.py --out build/replay
python -B replay/export_case.py --out build/case_paths.csv
~~~

The quick run checks 5 CSVs. It replays Surface, Lower and Select for Relative with all five rounds, 500 partitions and 20 held-out batches, and verifies the worked example, initial grades and flags. The full run covers all rankings and checks 16 CSVs against [the reference summaries](../data/summaries). Each stage checks columns, row order, data types and numerical values with absolute tolerance 1e-9 and zero relative tolerance. The reference files are read only. Use a separate output directory since reruns replace their own generated files.

The third command after installation reconstructs the 400 ranked rows for Appendix G, verifies them against [the released paths](../data/case/paths.csv), and checks the cutoff and choices using rational arithmetic. The exercise uses CRUXEval-O, round 101, partition 34 and deployment block 16, indexing both from zero. The paper selected this illustration retrospectively.

### Where the numbers come from

| Paper | Script | Generated CSVs |
| --- | --- | --- |
| Table 1 and Appendix A | [crc.py](crc.py), [allcaps.py](allcaps.py), [menu.py](menu.py) | crc_seed, allcaps_seed, menu |
| Tables 1 and 5, Figures 3, 4 and 9 | [certify.py](certify.py), [certmenu.py](certmenu.py) | certified_seed, certmenu |
| Table 2 and Figure 7 | [shared.py](shared.py), [curves.py](curves.py) | shared, curves |
| Figures 1 and 3, Table 4 | [benchmark.py](benchmark.py) | paircounts, benchmark |
| Figure 8 | [interior.py](interior.py) | interior |
| Figures 2, 5 and 6 | [case.py](case.py) and [derived.py](derived.py) | case, balance |
| Figures 1, 7 and 9, Appendix F | [derived.py](derived.py) | exposure, flags, curve_bands, price_bands |

The analytic comparisons in Table 3 require no model data. [hull.py](hull.py) implements the fixed-setting endpoints, [allcaps.py](allcaps.py) computes the continuum score, and [surface.py](surface.py) implements the reference decisions using fractions. The numerical kernels retain the study's integer comparisons, short-prefix tie rule and two-pass propagation. The loader replaces dependencies on earlier archive layouts. Plotting, unused trace exports and earlier experiments are separate from this run.

### Per-item records

Each NPZ opens with NumPy and allow_pickle=False. For n prompts the first dimension of each round-dependent array follows offsets 101 through 105. The frozen index order determines the permutations.

| Key | Shape | Meaning |
| --- | --- | --- |
| base, bad | n | Initial binary grade and pre-purchase known-error flag |
| target | 5 × n | Binary grade of each retry |
| keep, same, veto | 5 × n | Screen acceptance, identifiable tie and invalid retry |
| prob | 5 × n × 4 | Probabilities of accepted flagged repair, unflagged repair, regression and unflagged tie |
| ranks | 5 × n × 15 | Zero-based priorities with smaller values first |

Columns of ranks follow [study.py](study.py). The first nine correspond to mean entropy, Self-Certainty, Spectral, UCCI, CRE-QE, RouteFM, BoostedProb, mean NLL and Logit Magnitude. The last six correspond to ridge gain, ridge error, ridge repair, Length, Guard and Relative. The code derives By gain from the rounded forecast increments and uses the random permutation itself for the zero-price Random control.

### Reading the checks

A round contributes 500 independent permutations of the same archived items. Within each permutation each of 20 equal blocks serves as the deployment batch once, with the other 19 calibrating its cutoff. Deployment grades enter evaluation only. All 450,000 decisions per primary setting reuse 64,685 retry outcomes.

In menu.csv, read the final cap at .30 to cover every cap on all four prices. In certmenu.csv the simultaneous column counts failures of the common band. This equals the continuous joint policy failure indicator for Surface and Select by Proposition 5. The paper makes no corresponding equality claim for Lower. For Table 2 use shared.csv and curves.csv, whose calibration horizon stays fixed at half the block size for both quotas. The two separately calibrated fractional rows in certmenu.csv measure different experiments.
