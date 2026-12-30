# Preprint and vector artwork

[Read the 36-page preprint](Select-CRC-v16.pdf) · [Rebuild the plots from data](../docs/figures/README.md) · [Table source files](../docs/tables/README.md)

This directory preserves the supplied December 29, 2026 preprint. Each PDF below contains the standalone vector drawing embedded in that edition. The main numerical reproduction independently plots the data with Matplotlib. Use these PDFs when the original typesetting matters.

| Figure | Page | Original | From numerical inputs |
| --- | ---: | --- | --- |
| 1 · Paired accuracy | 2 | [PDF](figures/figure-01.pdf) | [SVG](../docs/figures/figure-01.svg) |
| 2 · Calibration and choice | 4 | [PDF](figures/figure-02.pdf) | [SVG](../docs/figures/figure-02.svg) |
| 3 · Ranking and allocation | 7 | [PDF](figures/figure-03.pdf) | [SVG](../docs/figures/figure-03.svg) |
| 4 · Spending and failure | 8 | [PDF](figures/figure-04.pdf) | [SVG](../docs/figures/figure-04.svg) |
| 5 · Decision and outcome | 33 | [PDF](figures/figure-05.pdf) | [SVG](../docs/figures/figure-05.svg) |
| 6 · Price intervals | 33 | [PDF](figures/figure-06.pdf) | [SVG](../docs/figures/figure-06.svg) |
| 7 · Budget sweeps | 34 | [PDF](figures/figure-07.pdf) | [SVG](../docs/figures/figure-07.svg) |
| 8 · Partial purchases | 35 | [PDF](figures/figure-08.pdf) | [SVG](../docs/figures/figure-08.svg) |
| 9 · Price sensitivity | 36 | [PDF](figures/figure-09.pdf) | [SVG](../docs/figures/figure-09.svg) |

Run `python tools/paper_figures.py` from the root with PyMuPDF installed to export the PDF drawings again. That utility is specific to the embedded vector objects of this edition. The main paper is supplied as a PDF. The repository also contains LaTeX fragments for all tables and editable plotting code.
