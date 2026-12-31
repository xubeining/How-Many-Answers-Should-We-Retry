# Select · Paper figures

[Overview](../../README.md) · [Tables](../tables/README.md) · [Plotting code](../../src/select_crc/figures.py) · [Replay protocol](../../replay/README.md)

Page links open the original figures in [arXiv:2612.49050v1](https://arxiv.org/pdf/2612.49050v1). These plots use the underlying data and a layout adapted for the web. Each SVG remains sharp when enlarged.

![Calibration on 19 graded batches and two decisions from the same cutoff](figure-02.png)

| Figure | Page | Plot | Inputs | Files |
| --- | ---: | --- | --- | --- |
| 1 | [2](https://arxiv.org/pdf/2612.49050v1#page=2) | [Accuracy and persistent regressions](figure-01.png) | [exposure](../../data/summaries/exposure.csv) · [paircounts](../../data/summaries/paircounts.csv) | [PNG](figure-01.png) · [SVG](figure-01.svg) |
| 2 | [4](https://arxiv.org/pdf/2612.49050v1#page=4) | [One calibration, two budgets](figure-02.png) | [paths](../../data/case/paths.csv) · [case](../../data/summaries/case.csv) | [PNG](figure-02.png) · [SVG](figure-02.svg) |
| 3 | [7](https://arxiv.org/pdf/2612.49050v1#page=7) | [Screening, ranking and spending](figure-03.png) | [benchmark](../../data/summaries/benchmark.csv) · [certified_seed](../../data/summaries/certified_seed.csv) | [PNG](figure-03.png) · [SVG](figure-03.svg) |
| 4 | [8](https://arxiv.org/pdf/2612.49050v1#page=8) | [Spending and exposure by dataset](figure-04.png) | [menu](../../data/summaries/menu.csv) · [certmenu](../../data/summaries/certmenu.csv) | [PNG](figure-04.png) · [SVG](figure-04.svg) |
| 5 | [33](https://arxiv.org/pdf/2612.49050v1#page=33) | [CRUXEval-O before and after purchase](figure-05.png) | [paths](../../data/case/paths.csv) · [case](../../data/summaries/case.csv) | [PNG](figure-05.png) · [SVG](figure-05.svg) |
| 6 | [33](https://arxiv.org/pdf/2612.49050v1#page=33) | [When sixteen retries cover their cost](figure-06.png) | [paths](../../data/case/paths.csv) · [case](../../data/summaries/case.csv) | [PNG](figure-06.png) · [SVG](figure-06.svg) |
| 7 | [34](https://arxiv.org/pdf/2612.49050v1#page=34) | [Budget sweeps within each dataset](figure-07.png) | [curves](../../data/summaries/curves.csv) · [curve_bands](../../data/summaries/curve_bands.csv) | [PNG](figure-07.png) · [SVG](figure-07.svg) |
| 8 | [35](https://arxiv.org/pdf/2612.49050v1#page=35) | [Gains and losses on partial purchases](figure-08.png) | [interior](../../data/summaries/interior.csv) | [PNG](figure-08.png) · [SVG](figure-08.svg) |
| 9 | [36](https://arxiv.org/pdf/2612.49050v1#page=36) | [Price sensitivity and failures on the grid](figure-09.png) | [menu](../../data/summaries/menu.csv) · [certmenu](../../data/summaries/certmenu.csv) · [price_bands](../../data/summaries/price_bands.csv) | [PNG](figure-09.png) · [SVG](figure-09.svg) |

## Rebuild

From the repository root, install the [dependencies](../../requirements.txt) and run

```sh
python src/select_crc/figures.py --data data/summaries --out build/figures
```

The generator works offline. It checks the means and standard deviations in Figures 7 and 9 against the archived summaries. Shading covers one sample standard deviation across five round means. These bands describe variation across rounds of the same tasks.

To reconstruct the example directly from the per-item replay inputs, run

```sh
python replay/export_case.py --out build/case_paths.csv
python src/select_crc/figures.py --case build/case_paths.csv --out build/figures
```

## Reading the comparisons

- **Figures 2, 5 and 6** follow one CRUXEval-O batch. In round 101, partition 34, block 16 is held out. The [worked example](../../src/select_crc/figure_case.py) computes 19 scores using rational arithmetic. Their maximum gives the cutoff. The held-out gains enter only when checking the results.
- **Figure 3** records whether net gain falls below zero at any cap. **Figures 4 and 9** also check the fallback and the cost of the calls. The four-price grid can miss failures between prices. [Table 5](../tables/table-5.md) gives the continuous comparison.
- **Figure 7** uses one common horizon of half the batch size to compare budgets. **Figure 8** uses the main horizon and pools only the 117,479 partial purchases. The dataset weights therefore differ from [Table 1](../tables/table-1.md).
