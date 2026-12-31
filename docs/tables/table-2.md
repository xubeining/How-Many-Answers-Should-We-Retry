# Table 2 · Two quotas under one calibration

[All tables](README.md) · [CSV](table-2.csv) · [LaTeX](table-2.tex) · [arXiv page 7](https://arxiv.org/pdf/2612.49050v1#page=7)

| Quota | Full<br>$B$ | Full<br>$G$ | Select<br>Calls | Select<br>$G$ | Select<br>$L$ |
| :--- | ---: | ---: | ---: | ---: | ---: |
| 30% | 21.00 | 7.49 | 17.99 | 6.81 | 2.01 |
| 50% | 35.56 | 11.64 | 32.32 | 11.03 | 4.40 |

Each rotation is calibrated once through half of the batch, rounded down. Both quotas use that horizon at zero price. Full spends the entire cap. Select reports the realized net gain and the lower bound at its chosen length. This horizon can exceed the 50-call limit used in Table 1.

### Inputs

[shared.csv](../../data/summaries/shared.csv) · [curves.csv](../../data/summaries/curves.csv)
