# Table 4 · Outcomes if every answer were replaced

[All tables](README.md) · [CSV](table-4.csv) · [LaTeX](table-4.tex) · [arXiv page 30](https://arxiv.org/pdf/2612.49050v1#page=30)

| Dataset | $N$ | First | Lost | Repairs | Regressions | Gain | $s$ | $K$ |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ARC-Easy | 2,376 | 1,487 | 39 | 789.8 | 41.2 | 748.6 | 118 | 50 |
| ARC-Challenge | 1,172 | 513 | 36 | 544.0 | 38.6 | 505.4 | 58 | 50 |
| MMLU-Pro | 5,000 | 964 | 339 | 1,398.0 | 362.0 | 1,036.0 | 250 | 50 |
| HumanEval+ | 164 | 43 | 2 | 71.2 | 2.0 | 69.2 | 8 | 8 |
| MBPP+ | 378 | 143 | 10 | 104.0 | 12.2 | 91.8 | 18 | 18 |
| CRUXEval-O | 800 | 138 | 58 | 107.8 | 67.4 | 40.4 | 40 | 40 |
| LCB Execution | 479 | 73 | 47 | 62.0 | 52.0 | 10.0 | 23 | 23 |
| Spider | 1,034 | 219 | 25 | 416.4 | 27.8 | 388.6 | 51 | 50 |
| BIRD | 1,534 | 109 | 16 | 485.2 | 20.0 | 465.2 | 76 | 50 |
| **Total** | **12,937** | **3,689** | **572** | **3,978.4** | **623.2** | **3,355.2** |  |  |

First counts correct originals. Lost counts those missed in every retry round. Repairs, regressions and gain are five-round means across all prompts before screening. The total sums counts across datasets. The batch size is the number of prompts divided by 20 and rounded down. The main horizon is the smaller of the batch size and 50.

### Inputs

[exposure.csv](../../data/summaries/exposure.csv) · [paircounts.csv](../../data/summaries/paircounts.csv)
