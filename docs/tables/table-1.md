# Table 1 · Calibration scope and spending under a common ranking

[All tables](README.md) · [CSV](table-1.csv) · [LaTeX](table-1.tex) · [arXiv page 6](https://arxiv.org/pdf/2612.49050v1#page=6)

| Rule | Calibration scope | $B=K$, $c=0$<br>Calls | $B=K$, $c=0$<br>$G$ | $B=K$, $c=0$<br>Fail (%) | $B=K$, $c=0.20$<br>Calls | $B=K$, $c=0.20$<br>$U$ | $B=K$, $c=0.20$<br>Fail (%) | Any cap, fail (%)<br>Grid | Any cap, fail (%)<br>All prices |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full | None | 37.67 | 11.89 | 2.49 | 37.67 | 4.36 | 29.02 | 72.25 | – |
| Signed | None | 37.57 | 11.89 | 2.48 | 29.24 | 4.82 | 19.79 | 66.00 | – |
| Reach | One cap and price | 32.80 | 11.46 | 1.07 | 18.08 | 4.08 | 2.96 | 26.73 | – |
| Caps | All caps, one price | 31.81 | 11.31 | 0.90 | 12.54 | 3.10 | 2.35 | 11.40 | – |
| Surface | All caps and prices | 29.88 | 10.94 | 0.52 | 4.15 | 1.19 | 0.09 | 1.97 | 5.00 |
| Lower | All caps and prices | 25.98 | 9.82 | 0.44 | 5.34 | 1.58 | 1.29 | 3.87 | – |
| **Select** | **All caps and prices** | **30.30** | **11.03** | **0.52** | **9.27** | **2.59** | **0.81** | **4.48** | **5.00** |

The Relative ranking and screen are fixed. Columns at the largest cap report mean calls, realized gain or utility, and the percentage failing either comparison in Eq. (2). The last two columns count deployments with at least one failure across all caps, using four prices or every nonnegative price. A dash means the paper does not report that entry.

Surface, Lower and Select share the same calibration. Only Surface and Select have the joint event identity in Proposition 5. [Table 5](table-5.md) gives the underlying counts.

### Inputs

[menu.csv](../../data/summaries/menu.csv) · [certmenu.csv](../../data/summaries/certmenu.csv)
