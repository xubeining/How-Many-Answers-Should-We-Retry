<div align="center">

# How Many Answers Should We Retry?

### The Limits of Re-optimization after Conformal Calibration

**Beining Xu · Sichen Wang · Chenxi Kuang · Yixin Yang · Zhiyuan Wang · Kaidi Xu**

[Paper](paper/Select-CRC-v16.pdf) &nbsp; / &nbsp; [All figures](docs/figures/README.md) &nbsp; / &nbsp; [All tables](docs/tables/README.md) &nbsp; / &nbsp; [Reproduction guide](docs/REPRODUCE.md) &nbsp; / &nbsp; [中文说明](README.zh-CN.md)

</div>

[![In a 40-question batch, retrying 16 answers gains one correct answer. The 18th retry erases the gain.](docs/overview.svg)](examples/decision.py)

A coding assistant has enough credits to retry 20 of 40 answers. **Should it use all 20?** In this CRUXEval-O batch, Select certifies a net gain of at least one answer at 16 calls. The 18th retry spoils a correct answer. Spending the full budget leaves the batch exactly where it started. [Run the example](examples/decision.py) with just Python.

**Select** uses one conformal calibration to compare retry counts across spending caps and prices. It then picks the certified count with the highest predicted utility. All decisions use the same ranking and screening rule.

## Reproduce the paper

<table>
<tr><td align="center"><strong>12,937</strong><br>prompts</td><td align="center"><strong>9</strong><br>datasets</td><td align="center"><strong>64,685</strong><br>paired retries</td><td align="center"><strong>5</strong><br>rounds</td><td align="center"><strong>450,000</strong><br>rotations per setting</td></tr>
</table>

From the repository root, use a fresh Python 3.12 environment. The supplied numerical records support offline replication on a CPU. No API key, model download or TeX installation is needed.

```bash
python examples/decision.py
python -m pip install -r requirements.txt
python reproduce.py
```

Open `build/figures/README.md` and `build/tables/README.md`. The script checks the release files, recomputes the headline comparisons and rebuilds every exhibit in a separate directory.

| Goal | Command |
| --- | --- |
| Inspect the original inputs and artifacts | `python reproduce.py --verify-only` |
| Recompute all 16 summary CSVs from individual records, then draw every exhibit | `python reproduce.py --full` |
| Check decision equivalence and exact gain intervals on finite cases | `python reproduce.py --theory` |
| Check 190 numeric table cells against the paper | Install `requirements-audit.txt`, then run `python reproduce.py --check-paper` |
| Refit ranking, screening and forecasting models | [Optional refit instructions](refit/README.md) |

## What changes after calibration?

At the largest cap, a call costs 0.20 correct answers in this comparison. Select spends 5.12 additional calls and gains 1.40 units of realized utility on average over Surface. Their **joint failure event is identical** when every integer cap and nonnegative price is available. At one particular price, their failure rates can differ.

| Rule | Mean calls | Net utility | Failure at this setting | Failure on four-price grid | All caps and prices |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Full | 37.67 | 4.36 | 29.02% | 72.25% | — |
| Signed | 29.24 | 4.82 | 19.79% | 66.00% | — |
| Reach | 18.08 | 4.08 | 2.96% | 26.73% | — |
| Caps | 12.54 | 3.10 | 2.35% | 11.40% | — |
| Surface | 4.15 | 1.19 | 0.09% | 1.97% | 5.00% |
| Lower | 5.34 | 1.58 | 1.29% | 3.87% | — |
| **Select** | **9.27** | **2.59** | **0.81%** | **4.48%** | **5.00%** |

[Table 1, including free credits](docs/tables/table-1.md) · [Machine-readable results](docs/tables/table-1.csv) · [Which failures the grid misses](docs/tables/table-5.md)

A dash marks an unreported result. A failure means the purchase either fails to cover its cost or earns less than accepting only screened repairs of known errors on the same purchased calls.

[![Calls, realized utility and joint failure as the price grid expands](docs/figures/figure-09.png)](docs/figures/figure-09.svg)

When credits expire, Select retains **92.8%** of Full's net gain while using **19.5% fewer** retries. At this price some batches still lose answers. The gain can also fall when the cap increases. [Explore the nine budget sweeps](docs/figures/figure-07.svg).

## How Select works

[![Calibrating on 19 graded batches, propagating the bounds and choosing a purchase](docs/figures/figure-02.png)](docs/figures/figure-02.svg)

1. **Calibrate.** Each graded batch gives a single score for failure anywhere across all settings. With 19 calibration batches at a 5% target, the largest score sets Surface's penalty.
2. **Certify.** A shared outcome path relates neighboring retry counts. Propagating the gain and fallback constraints gives simultaneous bounds even for choices Surface never makes.
3. **Choose.** At a requested cap and price, maximize predicted utility over certified lengths. Abstention is always available. Generate only the purchased retries, then screen them.

[Exact arithmetic implementation](src/select_crc/policy.py) · [Algorithm 1](paper/Select-CRC-v16.pdf#page=13) · [Projection and interval checks](tests/check_projection.py)

> The guarantee is marginal over exchangeable calibration and deployment batches. The ranking, flags, screening rule, forecasts and horizon are fixed before calibration. The observed 5% comes from one strict exceedance per group of 20 rotations. Individual answers can regress. The rotations reuse archived generations.

## Artifact index

| Directory | Contents |
| --- | --- |
| [Figures 1–9](docs/figures/README.md) | Replotted PNG and SVG, with [original vector figures](paper/figures) alongside the preprint |
| [Tables 1–5 and four appendix displays](docs/tables/README.md) | Markdown, CSV and LaTeX, with the data or derivation for each |
| [Numerical data](data/README.md) | Results, case paths and the mapping from arrays to experiments |
| [Replay](replay/README.md) | Per-item grades, scores and original decision kernels |
| [Refit](refit/README.md) | Numeric features, donor exclusion masks and training code |
| [Preparation](src/preparation/README.md) | Prompt and grading rules, feature examples and the upstream dependencies |
| [Verification](docs/VERIFICATION.md) | Checks performed, tolerances and limits of reproduction |

The study uses Qwen3-0.6B and Qwen3-4B. The replay starts from frozen numerical records. Raw prompts, generated text, model weights and external grading runtimes are outside this distribution. The budget counts large-model retries. Auxiliary samples, grading and latency are excluded.

## Citation

```bibtex
@misc{xu2026retry,
  title  = {How Many Answers Should We Retry? The Limits of Re-optimization after Conformal Calibration},
  author = {Xu, Beining and Wang, Sichen and Kuang, Chenxi and Yang, Yixin and Wang, Zhiyuan and Xu, Kaidi},
  year   = {2026},
  note   = {Preprint, version 16},
  url    = {https://github.com/xubeining/How-Many-Answers-Should-We-Retry}
}
```
