"""Rebuild the five numbered tables and four appendix displays in the paper.

Only the standard library is needed. The empirical tables consume frozen replay
summaries. The analytical examples use the equations and inputs in the paper.
"""

import argparse
import csv
import math
from dataclasses import dataclass
from decimal import Decimal, localcontext
from fractions import Fraction as F
from pathlib import Path
from statistics import mean

if __package__:
    from .preprint import ARXIV_ID, PDF_URL, read_pdf
else:
    from preprint import ARXIV_ID, PDF_URL, read_pdf


ROOT = Path(__file__).resolve().parents[2]
DATASETS = (
    "ARC-Easy",
    "ARC-Challenge",
    "MMLU-Pro",
    "HumanEval+",
    "MBPP+",
    "CRUXEval-O",
    "LCB-Execution-v2",
    "Spider",
    "BIRD",
)
ROUNDS = range(101, 106)
CELLS = {(d, str(s)) for d in DATASETS for s in ROUNDS}
BATCHES = 20
ROTATIONS = 500 * BATCHES
TRIALS = len(CELLS) * ROTATIONS
PRICES = (F(0), F(1, 10), F(1, 5), F(3, 10))


@dataclass
class Table:
    name: str
    label: str
    page: int
    title: str
    kind: str
    fields: str  # Machine-readable CSV names
    headers: list
    rows: list
    alignment: str
    explanation: str
    inputs: tuple = ()
    groups: tuple = ()  # Optional (width, label) column groups
    dividers: tuple = ()  # Insert a horizontal rule before these row indices
    percent: tuple = ()  # Decorate these numeric columns in Markdown and LaTeX


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(data, name):
    with (data / f"{name}.csv").open(encoding="utf-8-sig", newline="") as stream:
        yield from csv.DictReader(stream)


def per_cell(rows, label):
    """Each dataset and seed contributes one equally weighted mean."""
    result = {}
    for row in rows:
        key = row["dataset"], row["seed"]
        check(key not in result, f"{label} duplicates {key}")
        result[key] = row
    check(
        result.keys() == CELLS, f"{label} has missing or unexpected dataset/seed rows"
    )
    return result


def fixed(number, digits=2):
    return f"{float(number):.{digits}f}"


def event_count(rows, name):
    # Every summary averages exactly 500 partitions times 20 held-out blocks.
    total = 0
    for row in rows:
        value = F(row[name]) * ROTATIONS
        check(
            0 <= value <= ROTATIONS and abs(value - round(value)) < F("1e-7"),
            f"Invalid event count for {name} on {row['dataset']}, {row['seed']}",
        )
        total += round(value)
    return total


def main_comparison(data):
    """Tables 1 and 5 share the same decisions and denominator."""
    direct = [r for r in read(data, "menu") if r["cap"] == r["K"]]
    certified = [r for r in read(data, "certmenu") if r["cap"] == "B50"]
    policies = {
        "Full": "None",
        "Signed": "None",
        "Reach": "One cap and price",
        "Caps": "All caps, one price",
        "Surface": "All caps and prices",
        "Lower": "All caps and prices",
        "Select": "All caps and prices",
    }
    rows, counts = [], []
    for rule, scope in policies.items():
        source = certified if rule in ("Surface", "Lower", "Select") else direct
        by_price = {}
        for price in PRICES:
            subset = [r for r in source if r["rule"] == rule and F(r["price"]) == price]
            by_price[price] = per_cell(subset, f"{rule}, c={price}")
            for r in subset:
                utility = F(r["gain"]) - price * F(r["calls"])
                check(
                    abs(utility - F(r["utility"])) < F("1e-8"),
                    "Inconsistent realized utility",
                )
        point = []
        for price in (F(0), F(1, 5)):
            cells = by_price[price].values()
            calls = mean(F(r["calls"]) for r in cells)
            utility = mean(F(r["gain"]) for r in cells) - price * calls
            risk = F(event_count(cells, "risk"), TRIALS)
            point.extend([fixed(calls), fixed(utility), fixed(100 * risk)])

        # The last grid column is cumulative over prices as well as all caps.
        last = by_price[max(PRICES)].values()
        grid = event_count(last, "grid")
        grid_rate = fixed(100 * F(grid, TRIALS))
        all_rate = ""
        if rule in ("Surface", "Select"):
            # Proposition 5 identifies the joint failure event with the shared
            # score exceedance for these two policies. It does not do so for Lower.
            check(
                all(F(r["grid"]) <= F(r["simultaneous"]) for r in last),
                "Grid failure without joint score exceedance",
            )
            joint = event_count(last, "simultaneous")
            all_rate = fixed(100 * F(joint, TRIALS))
            counts.append([rule, grid, grid_rate, joint - grid, joint, all_rate])
        rows.append([rule, scope, *point, grid_rate, all_rate])

    first = Table(
        "table-1",
        "Table 1",
        6,
        "Calibration scope and spending under a common ranking",
        "Replay",
        "rule calibration calls_c0 gain_c0 fail_c0_pct calls_c020 "
        "utility_c020 fail_c020_pct grid_fail_pct all_prices_fail_pct",
        [
            "Rule",
            "Calibration scope",
            "Calls",
            "$G$",
            "Fail (%)",
            "Calls",
            "$U$",
            "Fail (%)",
            "Grid",
            "All prices",
        ],
        rows,
        "llrrrrrrrr",
        "The Relative ranking and screen are fixed. Columns at the largest cap report mean calls, "
        "realized gain or utility, and the percentage failing either comparison in Eq. (2). "
        "The last two columns count deployments with at least one failure across all caps, "
        "using four prices or every nonnegative price. A dash means the paper does not report that entry.\n\n"
        "Surface, Lower and Select share the same calibration. Only Surface and Select have the "
        "joint event identity in Proposition 5. [Table 5](table-5.md) gives the underlying counts.",
        inputs=("menu", "certmenu"),
        groups=(
            (2, ""),
            (3, "$B=K$, $c=0$"),
            (3, "$B=K$, $c=0.20$"),
            (2, "Any cap, fail (%)"),
        ),
        dividers=(2, 4),
    )
    fifth = Table(
        "table-5",
        "Table 5",
        36,
        "Failures visible on the four-price grid",
        "Replay",
        "policy on_grid grid_rate_pct missed_by_grid all_prices all_price_rate_pct",
        [
            "Policy",
            "On grid",
            "Grid rate",
            "Missed by grid",
            "All prices",
            "All-price rate",
        ],
        counts,
        "lrrrrr",
        "Both searches include all caps on the same 450,000 rotations. The grid includes prices "
        "0, 0.10, 0.20 and 0.30. Lemma 2 and Proposition 5 reduce the full price continuum to "
        "the shared score exceedance. The missed count is the difference between the two searches. "
        "These are dependent rotations of archived answers.",
        inputs=("certmenu",),
        percent=(2, 5),
    )
    return first, fifth


def quotas(data):
    sweep = {(r["dataset"], r["seed"], int(r["B"])): r for r in read(data, "curves")}
    source = [r for r in read(data, "shared") if F(r["price"]) == 0]
    rows = []
    for percent in (30, 50):
        selected = per_cell(
            [r for r in source if int(r["cap"]) == percent], f"quota {percent}"
        )
        stats = []
        for key, r in selected.items():
            b = int(r["B"])
            s = sweep[(*key, b)]
            check(
                b == int(s["s"]) * percent // 100
                and int(s["K"]) == int(r["K"]) == int(s["s"]) // 2,
                f"Quota or horizon mismatch for {key}",
            )
            for metric in ("gain", "calls", "lower"):
                check(
                    abs(F(s[metric]) - F(r[metric])) < F("1e-8"),
                    f"Shared calibration disagrees with sweep for {metric}, {key}",
                )
            stats.append(
                [F(b), F(s["full_gain"]), F(r["calls"]), F(r["gain"]), F(r["lower"])]
            )
        rows.append([percent, *(fixed(mean(column)) for column in zip(*stats))])
    return Table(
        "table-2",
        "Table 2",
        7,
        "Two quotas under one calibration",
        "Replay",
        "quota_pct full_calls full_gain select_calls select_gain select_bound",
        ["Quota", "$B$", "$G$", "Calls", "$G$", "$L$"],
        rows,
        "lrrrrr",
        "Each rotation is calibrated once through half of the batch, rounded down. "
        "Both quotas use that horizon at zero price. Full spends the entire cap. "
        "Select reports the realized net gain and the lower bound at its chosen length. "
        "This horizon can exceed the 50-call limit used in Table 1.",
        inputs=("shared", "curves"),
        groups=((1, ""), (2, "Full"), (3, "Select")),
        percent=(0,),
    )


def scopes():
    return Table(
        "table-3",
        "Table 3",
        11,
        "Which settings may change after calibration?",
        "Symbolic",
        "rule fixed_in_advance free_to_choose score",
        ["Rule", "Fixed in advance", "Free to choose", "Score for one graded batch"],
        [
            [
                "Reach",
                "$B,c$",
                "Neither",
                r"$\mathcal{R}(B,c)$ over reachable failing prefixes",
            ],
            ["Caps", "$c$", "$B$", r"$\mathcal{C}(c)$ over all failing prefixes"],
            [
                "Surface",
                "Neither",
                "$B,c$",
                r"$\mathcal{S}=\sup_{c\geq 0}\mathcal{C}(c)$",
            ],
        ],
        "llll",
        "Definition table transcribed from Appendix A. The ranking, forecast, screen, flags, weights "
        "and horizon stay fixed. Lower and Select reuse the Surface cutoff.",
    )


def paired_outcomes(data):
    exposure = {r["dataset"]: r for r in read(data, "exposure")}
    raw = per_cell(read(data, "paircounts"), "paircounts")
    rows = []
    for dataset in DATASETS:
        group = exposure[dataset]
        n = int(group["n"])
        pairs = [raw[dataset, str(seed)] for seed in ROUNDS]
        for r in pairs:
            check(
                int(r["fix"]) - int(r["harm"]) == int(r["gain"]),
                f"Gain mismatch on {dataset}",
            )
            check(
                int(r["fix"]) + int(r["harm"]) + int(r["unchanged"])
                == int(r["examples"])
                == n,
                f"Pair count mismatch on {dataset}",
            )
        values = [mean(F(r[k]) for r in pairs) for k in ("fix", "harm", "gain")]
        size = n // BATCHES
        label = "LCB Execution" if dataset == "LCB-Execution-v2" else dataset
        rows.append(
            [
                label,
                n,
                int(group["base"]),
                int(group["persistent"]),
                *values,
                size,
                min(size, 50),
            ]
        )
    rows.append(["Total", *(sum(r[j] for r in rows) for j in range(1, 7)), "", ""])
    for row in rows:
        row[4:7] = [fixed(x, 1) for x in row[4:7]]
    return Table(
        "table-4",
        "Table 4",
        30,
        "Outcomes if every answer were replaced",
        "Paired outcomes",
        "dataset n first lost repairs regressions gain batch_size horizon",
        [
            "Dataset",
            "$N$",
            "First",
            "Lost",
            "Repairs",
            "Regressions",
            "Gain",
            "$s$",
            "$K$",
        ],
        rows,
        "lrrrrrrrr",
        "First counts correct originals. Lost counts those missed in every retry round. "
        "Repairs, regressions and gain are five-round means across all prompts before screening. "
        "The total sums counts across datasets. The batch size is the number of prompts divided by "
        "20 and rounded down. The main horizon is the smaller of the batch size and 50.",
        inputs=("exposure", "paircounts"),
        dividers=(9,),
    )


def disjoint():
    """Compute the Reach scores of Appendix B.1 by intersecting winning intervals."""
    forecast = [F(0), F("0.2"), F("0.4")]
    weights = [F(0), F(1), F("1.4")]

    def reach(gains, cap):
        score = F(0)
        for k in range(1, cap + 1):
            if gains[k] >= 0:
                continue

            def crossing(j):
                return (forecast[k] - forecast[j]) / (weights[k] - weights[j])

            start = max([F(0)] + [crossing(j) for j in range(k + 1, cap + 1)])
            stop = min(crossing(j) for j in range(k))
            if start < stop:
                score = max(score, stop)
        return score

    rows = []
    for label, copies, gains in (
        ("I", 1, [0, -1, 0]),
        ("II", 1, [0, 0, -1]),
        ("III", 18, [0, 0, 0]),
    ):
        scores = [reach(gains, cap) for cap in (1, 2)]
        rows.append([label, copies, *gains[1:], *scores])
    return Table(
        "appendix-b1",
        "Appendix B.1",
        12,
        "Disjoint failures on a finite population",
        "Constructed example",
        "type multiplicity gain_1 gain_2 reach_1_c0 reach_2_c0",
        [
            "Type",
            "Multiplicity",
            "$G_1$",
            "$G_2$",
            r"$\mathcal{R}(1,0)$",
            r"$\mathcal{R}(2,0)$",
        ],
        rows,
        "lrrrrr",
        "Intersect the winning intervals from Appendix A.1 at zero price with forecasts "
        "(0, 0.2, 0.4), weights (0, 1, 1.4) and no flags. The exact fractions 1/5 and 2/7 "
        "equal 0.2 and 0.4/1.4 in the paper. Each of the two precommitted caps fails once in "
        "20 holdouts. Choosing the larger recommendation fails twice.",
    )


def projection():
    return Table(
        "appendix-c2",
        "Appendix C.2",
        13,
        "Maximal extension of a feasible pair",
        "Symbolic",
        "region flagged_gain unflagged_gain",
        ["Position", "$P_j$", "$Q_j$"],
        [
            [r"$j\leq k$", r"$\min(h_j,p)$", r"$\min(u_j,q+u_k-u_j)$"],
            [r"$j\geq k$", "$p+h_j-h_k$", "$q+u_j-u_k$"],
        ],
        "lll",
        "Symbolic display transcribed from the proof of Theorem 4. At position $k$, "
        "the flagged and unflagged gains are $p$ and $q$. The counts $h_j$ and $u_j$ "
        "refer to flagged and unflagged positions through $j$. Both rows agree at $j=k$.",
    )


def retained_ranks():
    """Appendix D.12, largest m scores with n=19 and r=1."""
    n = 19
    N = n + 1
    rows = []
    with localcontext() as ctx:
        ctx.prec = 45
        for m, label in enumerate(
            ("Largest only", "Largest two", "Largest three"), start=1
        ):
            # The maximum alone uses beta(n,1). Use Eq. (22) for m >= 2.
            if m == 1:
                baseline = Decimal(n) / Decimal(N) ** (1 + Decimal(1) / n)
            else:
                numerator = math.factorial(n) * (N - m) ** (N - m)
                baseline = Decimal(numerator) / (math.factorial(N - m) * N**N)
            gap = N - 1 if m == 1 else 1
            dominant = N if m == 1 else (2 if m == 2 else 1)
            rows.append(
                [
                    label,
                    fixed(100 * F(gap, N), 0),
                    fixed(100 * F(dominant, N), 0),
                    fixed(100 * baseline, 4),
                    fixed(100 * (baseline + Decimal(1) / N), 4),
                ]
            )
    return Table(
        "appendix-d12",
        "Appendix D.12",
        22,
        "Worst-case risk by number of retained scores",
        "Analytic",
        "scores exchangeable_pct exchangeable_dominant_pct atomless_iid_pct atomless_iid_dominant_pct",
        ["Scores retained", "Unrestricted", "Dominant", "Unrestricted", "Dominant"],
        rows,
        "lrrrr",
        "These minima use 19 calibration records and rank one. Exchangeable laws permit a pointwise "
        "exception. Under atomless i.i.d. scores an extra failure must have positive probability "
        "under some law. The dominant planner must match or exceed the Surface forecast. "
        "Each entry optimizes over planners separately. See Proposition 11 and Eqs. (21)–(22).",
        groups=((1, ""), (2, "Exchangeable"), (2, "Atomless i.i.d.")),
        percent=(1, 2, 3, 4),
    )


def increments(data):
    """Recover both sharp intervals for Appendix D.17 using the shared path."""
    source = list(read(data, "case"))
    check(
        [int(row["k"]) for row in source] == list(range(21)), "Invalid CRUXEval-O path"
    )
    check(
        all(int(r["partition"]) == 34 and int(r["rotation"]) == 16 for r in source),
        "Expected CRUXEval-O, partition 34, deployment 16",
    )
    # Appendix G specifies these pre-purchase flags and the binding calibration score.
    flags = {1, 2, 4, 8, 9}
    cutoff = F("5.381567") / 4472
    positions = range(len(source))
    h = [sum(i <= k for i in flags) for k in positions]
    u = [k - h[k] for k in positions]
    V = [F(round(F(r["forecast"]) * 10**6), 10**6) for r in source]
    W = [V[k] - cutoff * round(math.sqrt(10**6 * k)) for k in positions]
    # Equations (12)–(14) and Theorem 4.
    anchors = {0: 0}
    for k in range(1, len(source)):
        rho = min((W[k] - W[j]) / (k - j) for j in range(k))
        if rho > 0:
            anchors[k] = math.ceil(k * rho)
    T, J, R, L = [], [], [], []
    for k in positions:
        T.append(
            max(
                lo - abs(u[j] - u[k]) - max(h[j] - h[k], 0) for j, lo in anchors.items()
            )
        )
        J.append(max(max(lo - h[j], 0) - abs(u[j] - u[k]) for j, lo in anchors.items()))
        R.append(max(lo - u[j] for j, lo in anchors.items() if j <= k))
        L.append(max(T[k], J[k]))
        check(
            (L[k], J[k]) == (int(source[k]["L"]), int(source[k]["J"])),
            f"Case bound mismatch at prefix {k}",
        )

    def select(cap, c):
        eligible = (k for k in range(cap + 1) if L[k] >= c * k and J[k] >= 0)
        return max(eligible, key=lambda k: V[k] - c * k)

    rows = []
    price = F("0.05")
    surface = max(positions, key=lambda k: W[k] - price * k)
    for label, c, a, k in (
        ("Surface to Select at cap twenty", price, surface, select(20, price)),
        ("Select at caps twelve and twenty", F(0), select(12, 0), select(20, 0)),
    ):
        d, v = k - a, u[k] - u[a]
        H = max(T[k], max(R[k], h[a]) + max(J[k], u[a] - v))
        low, high = H - a - c * d, d - c * d
        digits = 2 if c else 0
        rows.append(
            [label, fixed(c, digits), a, k, H, fixed(low, digits), fixed(high, digits)]
        )
    return Table(
        "appendix-d17",
        "Appendix D.17",
        26,
        "Two comparisons from the same graded batch",
        "Worked example",
        "comparison price a k H min_incremental_utility max_incremental_utility",
        ["Comparison", "$c$", "$a$", "$k$", "$H$", "Minimum", "Maximum"],
        rows,
        "lrrrrrr",
        "CRUXEval-O, round 101, partition 34, deployment block 16. Use the flags at "
        "1, 2, 4, 8 and 9 and the cutoff $5.381567 / 4472$ from Appendix G. Recompute "
        "the certified lengths and evaluate the endpoints from Theorem 8 on the same path. "
        "The endpoints include the incremental cost of the calls.",
        inputs=("case",),
    )


def display_cells(table, row):
    for j, value in enumerate(row):
        if value == "":
            yield "–" if table.name == "table-1" else ""
        elif j in table.percent:
            yield str(value) + "%"
        elif isinstance(value, (int, float)):
            yield f"{value:,}"
        elif table.name == "table-4" and 4 <= j <= 6:
            yield f"{Decimal(value):,.1f}"
        else:
            yield str(value)


def markdown(table):
    lines = [
        f"# {table.label} · {table.title}",
        "",
        f"[All tables](README.md) · [CSV]({table.name}.csv) · [LaTeX]({table.name}.tex) "
        f"· [arXiv page {table.page}]({PDF_URL}#page={table.page})",
        "",
    ]
    headers = table.headers[:]
    start = 0
    for size, group in table.groups:
        if group:
            for j in range(start, start + size):
                headers[j] = group + "<br>" + headers[j]
        start += size

    def render(values):
        return "| " + " | ".join(values) + " |"

    lines.append(render(headers))
    lines.append(
        render("---:" if align == "r" else ":---" for align in table.alignment)
    )
    for row in table.rows:
        cells = list(display_cells(table, row))
        if row[0] in ("Select", "Total"):
            cells = [f"**{v}**" if v else v for v in cells]
        lines.append(render(cells))
    lines += ["", table.explanation]
    if table.inputs:
        sources = " · ".join(
            f"[{name}.csv](../../data/summaries/{name}.csv)" for name in table.inputs
        )
        lines += ["", "### Inputs", "", sources]
    return "\n".join(lines) + "\n"


def latex(table):
    """Tabular fragments for inclusion in one- or two-column manuscripts."""

    def escape(s):
        return s.replace("%", r"\%").replace("–", "--")

    def render(values):
        return " & ".join(escape(v) for v in values) + r" \\"

    lines = [
        f"% {table.label}. {table.title} | {PDF_URL}#page={table.page}",
        r"% Requires booktabs, graphicx and amsmath.",
        r"\begingroup",
        r"\small",
        r"\setlength{\tabcolsep}{4pt}",
        r"\leavevmode",
        r"\setbox0=\hbox{\begin{tabular}{@{}" + table.alignment + r"@{}}",
        r"\toprule",
    ]
    if table.groups:
        group_headers, rules = [], []
        j = 1
        for width, group in table.groups:
            group_headers.append(r"\multicolumn{" + str(width) + "}{c}{" + group + "}")
            if group:
                rules.append(r"\cmidrule(lr){" + f"{j}-{j+width-1}" + "}")
            j += width
        lines += [render(group_headers), "".join(rules)]
    lines += [render(table.headers), r"\midrule"]
    for i, row in enumerate(table.rows):
        if i in table.dividers:
            lines.append(r"\midrule")
        cells = list(display_cells(table, row))
        if row[0] == "Select":
            cells = [r"\textbf{" + x + "}" for x in cells]
        lines.append(render(cells))
    lines += [
        r"\bottomrule",
        r"\end{tabular}}%",
        r"\ifdim\wd0>\linewidth\resizebox{\linewidth}{!}{\box0}\else\box0\fi",
        r"\endgroup",
    ]
    return "\n".join(lines) + "\n"


def check_paper(out, pdf_bytes):
    """Check table bodies against the published arXiv layout, including exact fractions."""
    import re
    import pymupdf

    # Page number, rectangle in PDF points, number of nonnumeric CSV columns.
    # The two symbolic displays are documented transcriptions.
    blocks = {
        "table-1": (6, (50, 134, 547, 219), 2),
        "table-2": (7, (300, 410, 547, 436), 0),
        "table-4": (30, (50, 357, 547, 466), 1),
        "table-5": (36, (50, 443, 547, 471), 1),
        "appendix-b1": (12, (210, 415, 450, 450), 1),
        "appendix-d12": (22, (134, 253, 465, 288), 1),
        "appendix-d17": (26, (270, 334, 464, 362), 1),
    }
    count = 0
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as paper:
        check(
            f"arXiv:{ARXIV_ID}" in paper[0].get_text(),
            f"This layout check requires arXiv:{ARXIV_ID}. Download {PDF_URL}.",
        )
        for name, (page, (left, top, right, bottom), skip) in blocks.items():
            values = []
            for x0, y0, x1, y1, word, *_ in paper[page - 1].get_text("words"):
                if left < (x0 + x1) / 2 < right and top < (y0 + y1) / 2 < bottom:
                    word = word.rstrip("%").replace(",", "").replace("−", "-")
                    if re.fullmatch(r"-?\d*\.?\d+(/\d*\.?\d+)?", word):
                        num, _, den = word.partition("/")
                        values.append(F(num) / F(den or 1))
            with (out / f"{name}.csv").open(encoding="utf-8", newline="") as src:
                reader = csv.reader(src)
                next(reader)
                cells = [F(v) for row in reader for v in row[skip:] if v]
            check(
                len(cells) == len(values),
                f"{name} has a different cell count on page {page}",
            )
            for i, (actual, expected) in enumerate(zip(cells, values), 1):
                check(
                    actual == expected,
                    f"{name} cell {i} has {actual}, PDF has {expected}",
                )
            count += len(cells)
    print(f"Matched {count} numeric cells across {len(blocks)} tables to arXiv:{ARXIV_ID}.")
    return count


def build(data, out):
    first, fifth = main_comparison(data)
    tables = [
        first,
        quotas(data),
        scopes(),
        paired_outcomes(data),
        fifth,
        disjoint(),
        projection(),
        retained_ranks(),
        increments(data),
    ]
    index = [
        "# Select · Paper tables",
        "",
        f"Five numbered tables and four unnumbered displays from [arXiv:{ARXIV_ID}]({PDF_URL}). "
        "Open a table for its assumptions and inputs, or use the CSV and LaTeX files directly.",
        "",
        "| Paper | Page | Table | Source | Files |",
        "| :--- | ---: | :--- | :--- | :--- |",
    ]
    out.mkdir(parents=True, exist_ok=True)
    for table in tables:
        fields = table.fields.split()
        n = len(fields)
        check(
            n == len(table.headers) == len(table.alignment)
            and all(len(r) == n for r in table.rows),
            f"Invalid column count in {table.name}",
        )
        with (out / f"{table.name}.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(fields)
            writer.writerows(table.rows)
        for ext, text in (("md", markdown(table)), ("tex", latex(table))):
            (out / f"{table.name}.{ext}").write_bytes(text.encode("utf-8"))
        index.append(
            f"| {table.label} | [{table.page}]({PDF_URL}#page={table.page}) | [{table.title}]({table.name}.md) "
            f"| {table.kind} | [CSV]({table.name}.csv) · [TeX]({table.name}.tex) |"
        )
    index += [
        "",
        "## Rebuild",
        "",
        "Run from the repository root with Python 3.10 or newer.",
        "",
        "```sh",
        "python src/select_crc/tables.py --data data/summaries --out build/tables",
        "```",
        "",
        "The [generator](../../src/select_crc/tables.py) uses only the Python standard library to rebuild tables. "
        "It rebuilds replay tables from equally weighted dataset and round summaries. The main "
        "design has nine datasets, five rounds and 500 partitions with 20 holdouts per partition. "
        "The 450,000 decisions per setting reuse archived outputs. Table 4 counts unique tasks "
        "and averages paired outcomes before screening.",
        "",
        "Table 3 and Appendix C.2 record symbolic definitions. Appendix B.1 evaluates winning intervals. "
        "Appendix D.12 evaluates the analytical risk formulas. Appendix D.17 recomputes the bound "
        "on the worked example using the flags and cutoff in Appendix G.",
        "",
        "### Check the numbers against the paper",
        "",
        f"With PyMuPDF installed, compare 190 numeric cells in seven tables with the [arXiv PDF]({PDF_URL}). "
        "The command reads the PDF in memory. For an offline check, append the path to your downloaded "
        "copy of this version after `--check-paper`.",
        "",
        "    python src/select_crc/tables.py --check-paper",
        "",
        "## Formats",
        "",
        "- CSV files use percentage points in fields ending in `_pct`. Empty fields preserve "
        "unreported or inapplicable entries. The example in Appendix B.1 stores exact fractions.",
        "- LaTeX files contain tabular fragments. Load `booktabs`, `graphicx` and `amsmath`. "
        "Inside a centered table use `\\input{docs/tables/table-1.tex}`. Wide tables fit best in "
        "a two-column span.",
    ]
    (out / "README.md").write_bytes(("\n".join(index) + "\n").encode("utf-8"))
    print(f"Generated {len(tables)} tables as Markdown, CSV and LaTeX in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/summaries")
    parser.add_argument("--out", type=Path, default=ROOT / "build/tables")
    parser.add_argument(
        "--check-paper",
        metavar="PDF",
        nargs="?",
        const="arxiv",
        help=f"Compare with arXiv:{ARXIV_ID} online or supply a local copy (requires PyMuPDF).",
    )
    args = parser.parse_args()
    build(args.data, args.out)
    if args.check_paper:
        check_paper(args.out, read_pdf(args.check_paper))
