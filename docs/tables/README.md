# Select · Paper tables

Five numbered tables and four unnumbered displays from [arXiv:2612.49050v1](https://arxiv.org/pdf/2612.49050v1). Open a table for its assumptions and inputs, or use the CSV and LaTeX files directly.

| Paper | Page | Table | Source | Files |
| :--- | ---: | :--- | :--- | :--- |
| Table 1 | [6](https://arxiv.org/pdf/2612.49050v1#page=6) | [Calibration scope and spending under a common ranking](table-1.md) | Replay | [CSV](table-1.csv) · [TeX](table-1.tex) |
| Table 2 | [7](https://arxiv.org/pdf/2612.49050v1#page=7) | [Two quotas under one calibration](table-2.md) | Replay | [CSV](table-2.csv) · [TeX](table-2.tex) |
| Table 3 | [11](https://arxiv.org/pdf/2612.49050v1#page=11) | [Which settings may change after calibration?](table-3.md) | Symbolic | [CSV](table-3.csv) · [TeX](table-3.tex) |
| Table 4 | [30](https://arxiv.org/pdf/2612.49050v1#page=30) | [Outcomes if every answer were replaced](table-4.md) | Paired outcomes | [CSV](table-4.csv) · [TeX](table-4.tex) |
| Table 5 | [36](https://arxiv.org/pdf/2612.49050v1#page=36) | [Failures visible on the four-price grid](table-5.md) | Replay | [CSV](table-5.csv) · [TeX](table-5.tex) |
| Appendix B.1 | [12](https://arxiv.org/pdf/2612.49050v1#page=12) | [Disjoint failures on a finite population](appendix-b1.md) | Constructed example | [CSV](appendix-b1.csv) · [TeX](appendix-b1.tex) |
| Appendix C.2 | [13](https://arxiv.org/pdf/2612.49050v1#page=13) | [Maximal extension of a feasible pair](appendix-c2.md) | Symbolic | [CSV](appendix-c2.csv) · [TeX](appendix-c2.tex) |
| Appendix D.12 | [22](https://arxiv.org/pdf/2612.49050v1#page=22) | [Worst-case risk by number of retained scores](appendix-d12.md) | Analytic | [CSV](appendix-d12.csv) · [TeX](appendix-d12.tex) |
| Appendix D.17 | [26](https://arxiv.org/pdf/2612.49050v1#page=26) | [Two comparisons from the same graded batch](appendix-d17.md) | Worked example | [CSV](appendix-d17.csv) · [TeX](appendix-d17.tex) |

## Rebuild

Run from the repository root with Python 3.10 or newer.

```sh
python src/select_crc/tables.py --data data/summaries --out build/tables
```

The [generator](../../src/select_crc/tables.py) uses only the Python standard library to rebuild tables. It rebuilds replay tables from equally weighted dataset and round summaries. The main design has nine datasets, five rounds and 500 partitions with 20 holdouts per partition. The 450,000 decisions per setting reuse archived outputs. Table 4 counts unique tasks and averages paired outcomes before screening.

Table 3 and Appendix C.2 record symbolic definitions. Appendix B.1 evaluates winning intervals. Appendix D.12 evaluates the analytical risk formulas. Appendix D.17 recomputes the bound on the worked example using the flags and cutoff in Appendix G.

### Check the numbers against the paper

With PyMuPDF installed, compare 190 numeric cells in seven tables with the [arXiv PDF](https://arxiv.org/pdf/2612.49050v1). The command reads the PDF in memory. For an offline check, append the path to your downloaded copy of this version after `--check-paper`.

    python src/select_crc/tables.py --check-paper

## Formats

- CSV files use percentage points in fields ending in `_pct`. Empty fields preserve unreported or inapplicable entries. The example in Appendix B.1 stores exact fractions.
- LaTeX files contain tabular fragments. Load `booktabs`, `graphicx` and `amsmath`. Inside a centered table use `\input{docs/tables/table-1.tex}`. Wide tables fit best in a two-column span.
