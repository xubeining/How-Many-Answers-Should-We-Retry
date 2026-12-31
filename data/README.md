# Numerical records

[Project](../README.md) · [Training inputs](../refit/README.md) · [Paired replay](../replay/README.md) · [Coverage of the paper](../docs/REPRODUCE.md)

The collection consists of aligned arrays, one worked example and 16 reference CSV files. The benchmark keeps the same initial response and compares it separately with five samples from the larger model. The archived grades define correctness. Identifiers and answer text are unnecessary for this replay.

| Task | Datasets | Prompts |
| --- | --- | ---: |
| Question answering | ARC-Easy, ARC-Challenge, MMLU-Pro | 8,548 |
| Code generation | HumanEval+, MBPP+ | 542 |
| Execution prediction | CRUXEval-O, LiveCodeBench Execution v2 | 1,279 |
| Text-to-SQL | Spider, BIRD | 2,568 |
| **Total** | **9 datasets** | **12,937** |

## From inputs to a decision

For each dataset, [replay/inputs](../replay/inputs) stores per-item grades, masks, probabilities and priority ranks. The masked rows and the ordering used for screens and forecasts are described in [the refit protocol](../refit/README.md). The worked example in [case/paths.csv](case/paths.csv) consists of 20 ordered blocks times 20 positions. The first-pass predictor uses signed increments in millionths. Block 16 supplies the new batch, the other 19 supply calibration outcomes.

For the maximum cap each task can be retried once. Generate every proposal on the same signed path. A rejected retry costs a call. Only the historical grades inform the threshold. The new batch's grades enter retrospective evaluation.

## Summary files

Each link opens the reference CSV. Counts of events per setting can be recovered from the unrounded proportions before multiplying by 100 for display.

| Files in `summaries/` | What is recorded |
| --- | --- |
| [exposure](summaries/exposure.csv) · [paircounts](summaries/paircounts.csv) | Accuracy, persistent failures, repairs and regressions across the full prompts |
| [flags](summaries/flags.csv) | Numbers of flagged originals, vetoed retries and identified ties |
| [menu](summaries/menu.csv) · [certmenu](summaries/certmenu.csv) | Full, Signed, Reach, Caps, Surface, Lower and Select. Use `cap == K` in menu and `cap == "B50"` in certmenu. Surface appears in both |
| [crc_seed](summaries/crc_seed.csv) · [allcaps_seed](summaries/allcaps_seed.csv) | Fixed-setting and fixed-price calibration comparisons and supplementary controls |
| [benchmark](summaries/benchmark.csv) · [certified_seed](summaries/certified_seed.csv) | Screening and ordering checks, 16 rankings × 4 prices plus a separate random-order control at zero price |
| [shared](summaries/shared.csv) · [curves](summaries/curves.csv) | Two quotas and all intermediate integer caps under a common calibration horizon |
| [price_bands](summaries/price_bands.csv) · [curve_bands](summaries/curve_bands.csv) | Means and sample standard deviations over the five round means |
| [interior](summaries/interior.csv) | Consequences of spending a positive fraction strictly below the cap |
| [case](summaries/case.csv) · [balance](summaries/balance.csv) | Held-out path and decisions for each cap of the selected illustration |

The `grid` column accumulates failures through the current price. At the largest cap, use the final price 0.30 to count the union over all four prices. The `simultaneous` column in certmenu is the common band violation. Proposition 5 makes this the joint decision failure for Surface and Select. A corresponding equality for Lower would be incorrect.

The original benchmark releases and external tools retain their respective terms. [Appendix E on arXiv](https://arxiv.org/pdf/2612.49050v1#page=30) gives versions, splits and citations. See [preparation](../src/preparation/README.md) for the parts that precede the numerical archives.
