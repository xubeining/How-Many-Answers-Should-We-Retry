"""Replot all nine figures from the paired replay summaries and case paths.

Usage
    python src/select_crc/figures.py --data data/summaries --out build/figures

PNG and SVG have fixed metadata and deterministic SVG element identifiers.
No paper PDF, TeX installation, external font, network, GPU or API is needed.
"""

import argparse
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / "tmp" / "matplotlib"))

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import MaxNLocator, PercentFormatter
import numpy as np
import pandas as pd

if __package__:
    from .figure_case import reconstruct
    from .preprint import ARXIV_ID, PDF_URL
else:
    from figure_case import reconstruct
    from preprint import ARXIV_ID, PDF_URL


INK, MUTED, LINE = "#102B42", "#496277", "#D8E2EC"
BLUE, TEAL, RUST, PLUM = "#2567A5", "#007568", "#BE4C21", "#7D459B"
GREY, PALE = "#A9BDCC", "#E7F4F1"
GROUPS = [
    "ARC-Easy",
    "ARC-Challenge",
    "MMLU-Pro",
    "HumanEval+",
    "MBPP+",
    "CRUXEval-O",
    "LCB-Execution-v2",
    "Spider",
    "BIRD",
]
LABELS = ["LCB Execution" if key == "LCB-Execution-v2" else key for key in GROUPS]
RANKS = dict(
    zip(
        "Random 01 02 03 05 06 07 08 09 10 RidgeErr RidgeFix RidgeNet Length ByGain Guard Relative".split(),
        (
            "Random|Mean entropy|Self-Certainty|Spectral|UCCI|CRE-QE|RouteFM|BoostedProb|"
            "Mean NLL|Logit Magnitude|Ridge error|Ridge repair|Ridge gain|Length|By gain|Guard|Relative"
        ).split("|"),
    )
)
PRICES = [0, 0.1, 0.2, 0.3]
RULES = ["Reach", "Caps", "Surface", "Select"]
RULE_COLORS = [RUST, PLUM, BLUE, TEAL]


def style():
    mpl.rcdefaults()
    mpl.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 11,
            "text.color": INK,
            "mathtext.fontset": "dejavusans",
            "axes.edgecolor": GREY,
            "axes.labelcolor": MUTED,
            "axes.labelpad": 7,
            "axes.spines.right": False,
            "axes.spines.top": False,
            "axes.axisbelow": True,
            "axes.titlecolor": INK,
            "axes.titleweight": "bold",
            "axes.titlepad": 13,
            "axes.titlesize": 12.5,
            "xtick.color": MUTED,
            "ytick.color": INK,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "xtick.major.pad": 7,
            "ytick.major.pad": 7,
            "grid.color": LINE,
            "grid.linewidth": 0.8,
            "legend.frameon": False,
            "legend.fontsize": 10.5,
            "legend.columnspacing": 1.35,
            "lines.linewidth": 2.1,
            "svg.hashsalt": "select-crc-v16",
            "svg.fonttype": "path",
            "figure.facecolor": "white",
        }
    )


def save(fig, directory, number):
    stem = directory / f"figure-{number:02d}"
    fig.savefig(stem.with_suffix(".png"), dpi=175, metadata={"Software": "Select CRC"})
    fig.savefig(
        stem.with_suffix(".svg"), metadata={"Date": None, "Creator": "Select CRC"}
    )
    plt.close(fig)
    print(f"Figure {number}  {stem.name}.png  {stem.name}.svg")


def key(color, label, marker="o", hollow=False):
    return Line2D(
        [],
        [],
        color=color,
        marker=marker,
        markerfacecolor="white" if hollow else color,
        markeredgewidth=1.6,
        markersize=7,
        linestyle="none",
        label=label,
    )


def legend(ax, handles):
    ax.legend(
        handles=handles,
        ncol=len(handles),
        bbox_to_anchor=(0.5, 1.01),
        loc="lower center",
        borderaxespad=0,
        handlelength=1.2,
        handletextpad=0.5,
    )


def rows(ax, labels):
    ax.set_ylim(len(labels) - 0.5, -0.5)
    ax.set_yticks(range(len(labels)), labels)
    ax.spines["left"].set_visible(False)


def title(ax, text, y=1.13):
    ax.text(
        0.5,
        y,
        text,
        transform=ax.transAxes,
        ha="center",
        va="bottom",
        fontsize=12.5,
        weight="bold",
    )


def tint(color, alpha):
    return 1 - (1 - np.array(to_rgb(color))) * alpha


def exposure(data):
    # Figure 1 is measured before the screen, over the complete paired archive.
    df = data("exposure").set_index("dataset").loc[GROUPS]
    counts = data("paircounts").groupby("dataset").gain.mean().loc[GROUPS]
    np.testing.assert_allclose(100 * (df.base + counts) / df.n, df.retry_rate)
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.6, 4.7))
    fig.subplots_adjust(left=0.14, right=0.97, bottom=0.12, top=0.79, wspace=0.13)
    y = np.arange(len(df))
    for ax, xmax, ticks, labels in [
        (a, 100, range(0, 101, 25), LABELS),
        (b, 75, range(0, 61, 20), [""] * len(df)),
    ]:
        rows(ax, labels)
        ax.set_xlim(0, xmax)
        ax.set_xticks(ticks)
        ax.grid(axis="x")
    title(a, "(a) Accuracy across all tasks (%)")
    title(b, "(b) Persistent regressions (% of correct originals)")
    legend(
        a,
        [
            key(INK, "Qwen3-0.6B", hollow=True),
            key(BLUE, "Qwen3-4B, five-round mean", "s"),
        ],
    )
    legend(b, [key(RUST, "Failed on all five retries", "D")])
    a.hlines(y, df.base_rate, df.retry_rate, color=GREY, linewidth=3)
    a.scatter(
        df.base_rate, y, s=55, edgecolor=INK, linewidth=1.7, color="white", zorder=3
    )
    a.scatter(df.retry_rate, y, s=54, color=BLUE, marker="s", zorder=4)
    pct = 100 * df.persistent / df.base
    b.hlines(y, 0, pct, color=tint(RUST, 0.65), linewidth=2.4)
    b.scatter(pct, y, marker="D", s=44, color=RUST, zorder=3)
    for i, x in enumerate(pct):
        b.text(
            x + 2.1, i, f"{x:.1f}", color=RUST, va="center", weight="bold", size=10.5
        )
    return fig


def winner(case, cap, price=0.0):
    allowed = case[(case.k <= cap) & (case.J >= 0) & (case.L >= price * case.k)]
    return int((allowed.forecast - price * allowed.k).idxmax())


def method(case, scores):
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.3, 3.95))
    fig.subplots_adjust(left=0.05, right=0.985, top=0.745, bottom=0.275, wspace=0.26)
    for ax, heading, subtitle in [
        (a, "(a) Calibrate on graded batches", r"19 paired paths  $(V, G, P)$"),
        (b, "(b) Certify the new batch", r"New forecasts and flags  $(V, D)$"),
        (c, "(c) Optimize within the cap", r"Maximize $V_k-ck$ over eligible $k$"),
    ]:
        title(ax, heading, 1.30)
        ax.text(0.5, 1.10, subtitle, transform=ax.transAxes, ha="center", color=MUTED)
    s = np.array(scores) * 1000
    x = np.arange(1, len(s) + 1)
    a.set(xlim=(0, 20), ylim=(0, 1.36), yticks=[0, 0.6, 1.2], xticks=[])
    a.grid(axis="y")
    a.vlines(x, 0, s, color=GREY, linewidth=2.5)
    a.scatter(x, s, color=BLUE, zorder=3, s=31)
    a.scatter(x[-1], s[-1], color=RUST, zorder=4, s=49)
    a.axhline(s[-1], color=RUST, linestyle="--", linewidth=1.4)
    a.text(
        0.7, s[-1] - 0.19, r"$10^3\widehat{\lambda}$" + f" ≈ {s[-1]:.3f}", color=RUST
    )
    a.set_xlabel(r"Ordered scores  $10^3 S_i$", labelpad=11)
    b.set(
        xlim=(-0.4, 20.4),
        ylim=(-5.55, 1.7),
        yticks=[-4, -2, 0, 1],
        xticks=range(0, 21, 4),
    )
    b.axhspan(0, 1.7, color=PALE, zorder=-1)
    b.axhline(0, color=MUTED, linewidth=1, linestyle=":")
    b.plot(case.k, case.L, color=BLUE, label=r"$L_k$")
    b.plot(case.k, case.J, color=PLUM, linestyle="--", label=r"$J_k$")
    valid = case[case.feasible]
    b.scatter(valid.k, valid.L, color=TEAL, zorder=4, s=44, marker="D")
    b.set_xlabel("Prefix length " + r"$k$")
    b.legend(loc="lower left", fontsize=9.6, handlelength=1.55, borderaxespad=0.1)
    for ax in [a, b]:
        ax.annotate(
            "",
            xy=(1.19, 0.55),
            xytext=(1.035, 0.55),
            xycoords="axes fraction",
            annotation_clip=False,
            arrowprops=dict(arrowstyle="-|>", lw=1.5, color=MUTED),
        )
    c.set(xlim=(-0.2, 20.5), ylim=(-0.5, 2.45))
    c.axis("off")
    for y, cap in [(1.43, 12), (0.23, 20)]:
        choice = winner(case, cap)
        c.text(0, y + 0.56, f"Cap B = {cap}", va="bottom")
        c.text(
            20,
            y + 0.56,
            f"Buy {choice} calls",
            ha="right",
            va="bottom",
            color=TEAL,
            weight="bold",
        )
        c.bar(
            np.arange(cap),
            0.43,
            bottom=y,
            width=0.82,
            align="edge",
            color=[TEAL if j < choice else LINE for j in range(cap)],
        )
    c.legend(
        handles=[
            Patch(color=TEAL, label="Purchased"),
            Patch(color=LINE, label="Unused"),
        ],
        ncol=2,
        loc="center",
        bbox_to_anchor=(0.5, -0.16),
    )
    notes = [
        r"$\alpha=.05\quad\Rightarrow\quad\widehat{\lambda}=\max_i S_i$",
        r"$c=0\quad\Rightarrow\quad\mathcal{I}(20,0)=\{0,1,2,16\}$",
        "Screen only the purchased answers",
    ]
    for ax, note in zip((a, b, c), notes):
        ax.text(
            0.5,
            -0.48,
            note,
            transform=ax.transAxes,
            ha="center",
            va="center",
            fontsize=11,
        )
    return fig


def rankings(data):
    bench = data("benchmark").groupby(["order", "rule"]).mean(numeric_only=True)
    seeds = data("certified_seed").copy()
    # Recover integer tenths of utility summed over 10,000 decisions per cell.
    seeds["units"] = np.rint(
        (10 * seeds.gain - np.rint(10 * seeds.price) * seeds.calls) * 10_000
    ).astype(int)
    z = seeds.groupby(["order", "price", "rule"]).units.sum().unstack()
    gains = ((z.Select - z.Surface) / 4_500_000).unstack()[PRICES]
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(13.1, 7.25), width_ratios=[5, 1.65, 5])
    fig.subplots_adjust(left=0.15, right=0.98, bottom=0.067, top=0.865, wspace=0.1)
    labels = list(RANKS.values())
    for ax in (a, b, c):
        rows(ax, labels if ax is a else [""] * len(labels))
        if ax is not a:
            ax.axis("off")
        for j in range(0, len(labels), 2):
            ax.axhspan(j - 0.5, j + 0.5, color="#F4F7FA", zorder=-3)
    a.get_yticklabels()[-1].set(color=TEAL, weight="bold")
    title(a, r"Any net loss at $c=0$ (%)", 1.105)
    title(b, "Gain kept", 1.105)
    title(c, "Utility difference (Select − Surface)", 1.105)
    a.text(
        -0.035,
        1.105,
        "Priority",
        transform=a.transAxes,
        weight="bold",
        ha="right",
        fontsize=12.5,
    )
    b.text(0.5, 1.045, "vs. Full (%)", transform=b.transAxes, ha="center")
    legend(
        a,
        [key(RUST, "Direct", hollow=True), key(BLUE, "Full", "s"), key(TEAL, "Select")],
    )
    a.set_xlim(-0.6, 25.5)
    a.set_xticks(range(0, 26, 5))
    a.grid(axis="x")
    b.set_xlim(0, 1)
    c.set_xlim(0, 4)
    for col, price in enumerate(PRICES):
        c.text(
            (col + 0.5) / 4,
            1.045,
            f"c = {price:.2f}",
            transform=c.transAxes,
            ha="center",
        )
    for i, order in enumerate(RANKS):
        block = bench.loc[order]
        x = block.anyneg.loc[["Direct", "Full", "Select"]].values * 100
        a.hlines(i, min(x), max(x), color=GREY, linewidth=2.5)
        for value, color, marker in zip(x, [RUST, BLUE, TEAL], ["o", "s", "o"]):
            a.scatter(
                value,
                i,
                color="white" if color == RUST else color,
                edgecolor=color,
                marker=marker,
                s=42,
                linewidth=1.4,
                zorder=3,
            )
        kept = block.loc["Select", "gain"] / block.loc["Full", "gain"]
        b.text(0.5, i, f"{100*kept:.1f}", ha="center", va="center")
        if order == "Random":
            c.text(
                2,
                i,
                "Evaluated only at zero price",
                color=MUTED,
                ha="center",
                va="center",
                fontsize=10,
            )
            continue
        for col, val in enumerate(gains.loc[order]):
            alpha = 0.065 + 0.9 * abs(val) / 1.45
            c.add_patch(
                Rectangle(
                    (col, i - 0.5), 1, 1, facecolor=tint(TEAL, alpha), edgecolor="white"
                )
            )
            c.text(
                col + 0.5,
                i,
                f"{val:+.2f}",
                ha="center",
                va="center",
                color="white" if alpha > 0.65 else INK,
            )
    return fig


def at_capacity(data):
    menu = data("menu")
    menu = menu[(menu.cap == menu.K) & menu.rule.isin(["Reach", "Caps"])]
    joint = data("certmenu")
    joint = joint[(joint.cap == "B50") & joint.rule.isin(["Surface", "Select"])]
    combined = pd.concat([menu, joint], ignore_index=True)
    assert (combined.groupby(["rule", "price"]).size() == 45).all()
    return combined


def spending(full):
    df = (
        full[(full.price == 0) & (full.rule == "Select")]
        .groupby("dataset")
        .mean(numeric_only=True)
        .loc[GROUPS]
    )
    grid = (
        full[full.price == 0.3]
        .groupby(["dataset", "rule"])
        .grid.mean()
        .unstack()
        .loc[GROUPS, RULES]
        * 100
    )
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.5, 4.95))
    fig.subplots_adjust(left=0.142, right=0.975, bottom=0.165, top=0.785, wspace=0.1)
    rows(a, LABELS)
    title(a, r"(a) Select spending at $c=0$")
    title(b, "(b) Any failure on the grid (%)")
    n = len(df)
    widths = [df.zero, df.interior, 1 - df.zero - df.interior]
    left = np.zeros(n)
    legend(
        a,
        [
            Patch(color=color, label=label)
            for color, label in zip([GREY, TEAL, BLUE], ["None", "Partial", "Full cap"])
        ],
    )
    for width, color in zip(widths, [GREY, TEAL, BLUE]):
        a.barh(np.arange(n), width, left=left, color=color, height=0.77)
        for i, value in enumerate(width):
            if value >= 0.24:
                a.text(
                    left[i] + 0.5 * value,
                    i,
                    f"{100*value:.1f}",
                    ha="center",
                    va="center",
                    color=INK if color == GREY else "white",
                    size=10.5,
                )
        left += width.to_numpy()
    a.set_xlim(0, 1)
    a.set_xticks(np.arange(5) / 4)
    a.xaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    b.set(xlim=(0, 4), ylim=(n, 0))
    b.axis("off")
    for j, rule in enumerate(RULES):
        b.text(
            (j + 0.5) / 4,
            1.045,
            rule,
            transform=b.transAxes,
            ha="center",
            weight="bold" if rule == "Select" else "normal",
            color=TEAL if rule == "Select" else INK,
        )
        for i, val in enumerate(grid[rule]):
            color = (
                tint(RUST, min(0.58, 0.16 + val / 120))
                if val > 5
                else tint(TEAL, 0.13 + (5 - val) * 0.055)
            )
            b.add_patch(
                Rectangle(
                    (j, i), 1, 1, facecolor=color, edgecolor="white", linewidth=1.4
                )
            )
            b.text(j + 0.5, i + 0.5, f"{val:.2f}", ha="center", va="center")
    b.legend(
        handles=[
            Patch(color=tint(TEAL, 0.3), label="At most 5%"),
            Patch(color=tint(RUST, 0.35), label="Above 5%"),
        ],
        loc="center",
        bbox_to_anchor=(0.5, -0.113),
        ncol=2,
    )
    return fig


def pair_axes():
    fig, ax = plt.subplots(1, 2, figsize=(12.7, 4.3))
    fig.subplots_adjust(left=0.075, right=0.97, top=0.75, bottom=0.17, wspace=0.19)
    for a in ax:
        a.set(xlim=(-0.4, 20.4), xticks=range(0, 21, 4))
        a.grid()
    return fig, ax


def example(case):
    fig, (a, b) = pair_axes()
    a.set_title("(a) Decision before generation")
    b.set_title("(b) Realized outcome in replay")
    a.set(ylim=(-5.9, 6.35), ylabel="Net answers", xlabel="Retries $k$")
    b.set(ylim=(-0.18, 1.34), yticks=[0, 1], xlabel="Retries $k$")
    valid = case[case.feasible]
    a.step(case.k, case.L, where="post", color=RUST)
    a.plot(case.k, case.forecast, color=BLUE)
    a.scatter(valid.k, valid.forecast, marker="D", color=TEAL, s=46, zorder=4)
    a.text(0.5, 4.52, r"$\mathcal{I}=\{0,1,2,16\}$")
    a.annotate(
        r"$L_{16}=1$",
        xy=(16.5, 1),
        xytext=(12.7, 2.15),
        color=RUST,
        arrowprops=dict(arrowstyle="-", color=RUST),
    )
    b.step(case.k, case.G, where="post", color=TEAL, lw=2.6)
    b.axvspan(16, 20, color=LINE, alpha=0.5)
    b.axvline(12, color=MUTED, linestyle="--", linewidth=1.5)
    for k, offset in [(2, 0.13), (16, 0.13), (20, 0.13)]:
        b.scatter(
            k,
            case.G[k],
            color=TEAL if k < 20 else "white",
            edgecolor=TEAL if k < 20 else RUST,
            s=49,
            marker="D" if k < 20 else "s",
            zorder=4,
        )
        b.text(
            k,
            case.G[k] + offset,
            f"$k={k}$",
            color=TEAL if k < 20 else RUST,
            ha="right" if k == 20 else "center",
        )
    b.annotate("Cap of 12", xy=(12, 0.56), xytext=(13, 0.56), color=MUTED)
    fig.legend(
        handles=[
            Line2D([], [], color=BLUE, label="Forecast $V_k$"),
            Line2D([], [], color=RUST, label="Lower bound $L_k$"),
            key(TEAL, "Certified length", "D"),
            Line2D([], [], color=TEAL, label="Realized gain $G_k$"),
        ],
        loc="upper center",
        ncol=4,
        bbox_to_anchor=(0.5, 0.994),
    )
    return fig


def intervals(case, rho):
    fig, (a, b) = pair_axes()
    a.set(
        ylim=(-0.47, 6.2),
        yticks=[0, 2, 4, 6],
        ylabel="Forecast gain $V_k$",
        xlabel="Candidate length $k$",
    )
    a.set_title("(a) Choosing a prefix at $B=20$, $c=0$")
    b.set_title("(b) When does each rule buy 16 calls?")
    k = winner(case, 20)
    valid = case[case.feasible & (case.k != k)]
    a.axvspan(k, 20, color=RUST, alpha=0.07)
    a.axvline(k, color=RUST, linestyle="--", lw=1.3)
    a.plot(
        case.k,
        case.forecast,
        color=BLUE,
        marker="o",
        mfc="white",
        markersize=4.4,
        label="Ineligible",
    )
    a.scatter(
        valid.k,
        valid.forecast,
        marker="D",
        s=40,
        color=TEAL,
        zorder=3,
        label="Eligible",
    )
    a.scatter(
        k, case.forecast[k], color=RUST, marker="D", s=69, zorder=4, label="Selected"
    )
    a.legend(loc="upper left", fontsize=10, handlelength=1.55)
    a.text(
        k - 0.7,
        case.forecast[k] + 0.55,
        r"$k^\star=16$",
        ha="right",
        color=RUST,
        weight="bold",
    )
    a.text(18, 2.2, "4 calls\nunused", ha="center", color=RUST)
    b.grid(False)
    b.set(
        xlim=(-0.0013, 0.082),
        ylim=(-0.65, 1.68),
        yticks=[0, 1],
        yticklabels=["Select", "Surface"],
        xticks=np.arange(5) * 0.02,
        xticklabels=["0", ".02", ".04", ".06", ".08"],
        xlabel="Price per call $c$",
    )
    b.axvspan(0, rho, color=BLUE, alpha=0.08)
    b.axvspan(rho, case.L[k] / k, color=TEAL, alpha=0.08)
    b.axvline(0.05, color=RUST, linestyle="--", lw=1.4)
    b.text(
        0.05,
        1.47,
        "$c=.05$",
        ha="center",
        color=RUST,
        bbox=dict(facecolor="white", edgecolor="none", pad=1),
    )
    for level, end, color, threshold in [
        (0, case.L[k] / k, TEAL, rf"$c\leq L_{{16}}/16={case.L[k]/k:.4f}$"),
        (1, rho, BLUE, rf"$c<\rho_{{16}}\approx{rho:.5f}$"),
    ]:
        b.hlines(level, 0, end, color=color, lw=5)
        b.scatter(
            [0, end],
            [level, level],
            color=[color, "white" if level else color],
            edgecolors=color,
            s=39,
            zorder=4,
        )
        b.text(0.005, level + 0.17, threshold, color=color)
        b.text(0.052, level - 0.27, "0 calls" if level else "16 calls", color=color)
    return fig


def sweep(data):
    frame = data("curves")
    metrics = ["full_gain", "gain", "lower"]
    # Each seed contributes one mean per cap. Error bands are across rounds.
    grouped = frame.groupby(["dataset", "B"])[metrics]
    avg, sd = grouped.mean(), grouped.std(ddof=1)
    bands = data("curve_bands").set_index(["dataset", "B"])
    for metric in metrics:
        np.testing.assert_allclose(
            avg[metric], bands.loc[avg.index, metric + "_mean"], atol=1e-11
        )
        np.testing.assert_allclose(
            sd[metric], bands.loc[sd.index, metric + "_sd"], atol=1e-11
        )
    fig, axes = plt.subplots(3, 3, figsize=(13, 10.2))
    fig.subplots_adjust(
        left=0.067, right=0.98, top=0.89, bottom=0.077, hspace=0.42, wspace=0.21
    )
    for i, (ax, group, label) in enumerate(zip(axes.flat, GROUPS, LABELS)):
        a, s = avg.loc[group], sd.loc[group]
        cap = int(a.index.max())
        x = a.index.to_numpy()
        ymax = (a + s).max().max()
        ax.set_title(f"({chr(97+i)}) {label}", pad=9)
        ax.set(
            xticks=np.rint(np.linspace(0, cap, 5)).astype(int),
            xlim=(-0.025 * cap, cap * 1.16),
            ylim=(-0.055 * ymax, 1.15 * ymax),
        )
        ax.grid()
        ax.yaxis.set_major_locator(MaxNLocator(nbins=4, integer=True))
        if i % 3 == 0:
            ax.set_ylabel("Net answers")
        if i >= 6:
            ax.set_xlabel("Call cap $B$")
        for metric, color, ls, name in zip(
            metrics,
            [BLUE, TEAL, RUST],
            ["--", "-", ":"],
            ["Full", "Select", "Certified gain of Select"],
        ):
            y, band = a[metric].to_numpy(), s[metric].to_numpy()
            ax.fill_between(x, y - band, y + band, color=color, alpha=0.16, linewidth=0)
            ax.plot(x, y, color=color, linestyle=ls, lw=2.2, label=name)
        for metric, color in [("gain", TEAL), ("full_gain", BLUE)]:
            y = a.loc[cap, metric]
            if metric == "full_gain" and abs(y - a.loc[cap, "gain"]) < 0.13 * ymax:
                continue
            ax.scatter(cap, y, color=color, s=17, zorder=4)
            ax.annotate(
                f"{y:.2f}",
                (cap, y),
                xytext=(4, 1),
                textcoords="offset points",
                va="center",
                color=color,
                fontsize=9.3,
                weight="bold",
            )
    handles, _ = axes[0, 0].get_legend_handles_labels()
    handles.append(Patch(facecolor=tint(TEAL, 0.22), label="±1 SD across five rounds"))
    fig.legend(handles=handles, ncol=4, loc="upper center", bbox_to_anchor=(0.5, 0.988))
    return fig


def partial(data):
    # In Figure 8, pool *purchases*, not nine equally weighted dataset means.
    df = data("interior").groupby("dataset").sum(numeric_only=True).loc[GROUPS]
    df.loc["All datasets"] = df.sum()
    df = df.rename(index={"LCB-Execution-v2": "LCB Execution"})
    assert (df[["better", "tied", "worse"]].sum(axis=1) == df.interior).all()
    fig, (a, b, c, d) = plt.subplots(
        1, 4, figsize=(12.9, 5.6), width_ratios=[1.2, 4.2, 2.4, 1.45]
    )
    fig.subplots_adjust(left=0.155, right=0.985, top=0.805, bottom=0.065, wspace=0.135)
    for ax, heading in zip(
        [a, b, c, d], ["Cases", "Select gain vs. Full", "Calls saved", "Gain change"]
    ):
        rows(ax, df.index if ax is a else [""] * len(df))
        title(ax, heading, 1.14)
        ax.set_xlim(0, 1)
        ax.set_xticks([])
        ax.spines["bottom"].set_visible(False)
        ax.axhline(-0.49, color=GREY)
        ax.axhspan(8.5, 9.5, color=PALE, lw=0, zorder=-1)
    a.text(
        -0.1,
        1.14,
        "Dataset",
        transform=a.transAxes,
        weight="bold",
        ha="right",
        fontsize=12.5,
    )
    a.get_yticklabels()[-1].set(color=TEAL, weight="bold")
    c.text(0.5, 1.055, "0 to 50", transform=c.transAxes, ha="center", color=MUTED)
    d.text(0.5, 1.055, "answers", transform=d.transAxes, ha="center", color=MUTED)
    colors = [TEAL, GREY, RUST]
    legend(
        b,
        [
            Patch(color=color, label=text)
            for color, text in zip(colors, ["Higher", "Equal", "Lower"])
        ],
    )
    for i, row in enumerate(df.itertuples()):
        opts = dict(color=TEAL, weight="bold") if i == len(df) - 1 else {}
        a.text(0.9, i, f"{int(row.interior):,}", ha="right", va="center", **opts)
        left = 0.0
        for value, color in zip([row.better, row.tied, row.worse], colors):
            b.barh(i, value / row.interior, left=left, height=0.6, color=color)
            left += value / row.interior
        saved, delta = row.saved / row.interior, row.delta / row.interior
        c.barh(i, 0.65, color=LINE, height=0.44)
        c.barh(i, 0.65 * saved / 50, color=BLUE, height=0.44)
        c.text(0.99, i, f"{saved:.2f}", ha="right", va="center", **opts)
        d.text(
            0.67, i, f"{delta:+.2f}".replace("-", "−"), ha="right", va="center", **opts
        )
    return fig


def prices(full, data):
    fields = ["calls", "utility", "grid"]
    per_round = full.groupby(["rule", "price", "seed"])[fields].mean()
    stats = per_round.groupby(["rule", "price"])
    avg, sd = stats.mean(), stats.std(ddof=1)
    ref = data("price_bands").set_index(["rule", "price"])
    for metric in fields:
        np.testing.assert_allclose(
            avg[metric], ref.loc[avg.index, metric + "_mean"], atol=1e-11
        )
        np.testing.assert_allclose(
            sd[metric], ref.loc[sd.index, metric + "_sd"], atol=1e-11
        )
    fig, axes = plt.subplots(1, 3, figsize=(13.1, 4.6))
    fig.subplots_adjust(left=0.043, right=0.977, bottom=0.18, top=0.737, wspace=0.19)
    headings = [
        "(a) Calls purchased",
        "(b) Realized utility",
        "(c) Any grid failure (%)",
    ]
    for ax, metric, name in zip(axes, fields, headings):
        ax.set_title(name)
        ax.set(
            xticks=PRICES, xticklabels=["0", ".10", ".20", ".30"], xlim=(-0.012, 0.312)
        )
        ax.set_xlabel("Maximum price in grid" if metric == "grid" else "Call price $c$")
        ax.grid()
        scale = 100 if metric == "grid" else 1
        for rule, color, marker, line in zip(
            RULES, RULE_COLORS, "^soD", ["--", "-.", ":", "-"]
        ):
            y = avg.loc[rule, metric].to_numpy() * scale
            error = sd.loc[rule, metric].to_numpy() * scale
            ax.fill_between(
                PRICES, y - error, y + error, color=color, alpha=0.17, linewidth=0
            )
            ax.plot(
                PRICES,
                y,
                marker=marker,
                color=color,
                label=rule,
                linestyle=line,
                lw=2.15,
                markerfacecolor=color if rule == "Select" else "white",
                markeredgewidth=1.5,
            )
    axes[-1].axhline(5, color=MUTED, linestyle="--", lw=1.3, label="5% target")
    handles, _ = axes[-1].get_legend_handles_labels()
    handles.append(Patch(facecolor=tint(TEAL, 0.2), label="±1 SD over rounds"))
    fig.legend(handles=handles, ncol=6, loc="upper center", bbox_to_anchor=(0.5, 0.986))
    return fig


def write_index(directory):
    """Keep the gallery and downloadable figure links in the same order as the paper."""
    panels = [
        (2, "Accuracy and persistent regressions", "exposure paircounts"),
        (4, "One calibration, two budgets", "paths case"),
        (7, "Screening, ranking and spending", "benchmark certified_seed"),
        (8, "Spending and exposure by dataset", "menu certmenu"),
        (33, "CRUXEval-O before and after purchase", "paths case"),
        (33, "When sixteen retries cover their cost", "paths case"),
        (34, "Budget sweeps within each dataset", "curves curve_bands"),
        (35, "Gains and losses on partial purchases", "interior"),
        (36, "Price sensitivity and failures on the grid", "menu certmenu price_bands"),
    ]
    lines = [
        "# Select · Paper figures",
        "",
        "[Overview](../../README.md) · [Tables](../tables/README.md) · "
        "[Plotting code](../../src/select_crc/figures.py) · [Replay protocol](../../replay/README.md)",
        "",
        f"Page links open the original figures in [arXiv:{ARXIV_ID}]({PDF_URL}). These plots use the underlying data and a layout "
        "adapted for the web. Each SVG remains sharp when enlarged.",
        "",
        "![Calibration on 19 graded batches and two decisions from the same cutoff](figure-02.png)",
        "",
        "| Figure | Page | Plot | Inputs | Files |",
        "| --- | ---: | --- | --- | --- |",
    ]
    for index, (page, name, sources) in enumerate(panels, 1):
        stem = f"figure-{index:02d}"
        links = []
        for source in sources.split():
            folder = "case" if source == "paths" else "summaries"
            links.append(f"[{source}](../../data/{folder}/{source}.csv)")
        lines.append(
            f"| {index} | [{page}]({PDF_URL}#page={page}) | [{name}]({stem}.png) | {' · '.join(links)} | "
            f"[PNG]({stem}.png) · [SVG]({stem}.svg) |"
        )
    lines += [
        "",
        "## Rebuild",
        "",
        "From the repository root, install the [dependencies](../../requirements.txt) and run",
        "",
        "```sh",
        "python src/select_crc/figures.py --data data/summaries --out build/figures",
        "```",
        "",
        "The generator works offline. It checks the means and standard deviations in Figures 7 and 9 "
        "against the archived summaries. Shading covers one sample standard deviation across five round "
        "means. These bands describe variation across rounds of the same tasks.",
        "",
        "To reconstruct the example directly from the per-item replay inputs, run",
        "",
        "```sh",
        "python replay/export_case.py --out build/case_paths.csv",
        "python src/select_crc/figures.py --case build/case_paths.csv --out build/figures",
        "```",
        "",
        "## Reading the comparisons",
        "",
        "- **Figures 2, 5 and 6** follow one CRUXEval-O batch. "
        "In round 101, partition 34, block 16 is held out. "
        "The [worked example](../../src/select_crc/figure_case.py) computes 19 scores using rational "
        "arithmetic. Their maximum gives the cutoff. The held-out gains enter only when checking the results.",
        "- **Figure 3** records whether net gain falls below zero at any cap. **Figures 4 and 9** also "
        "check the fallback and the cost of the calls. The four-price grid can miss failures between "
        "prices. [Table 5](../tables/table-5.md) gives the continuous comparison.",
        "- **Figure 7** uses one common horizon of half the batch size to compare budgets. "
        "**Figure 8** uses the main horizon and pools only the 117,479 partial purchases. "
        "The dataset weights therefore differ from [Table 1](../tables/table-1.md).",
    ]
    (directory / "README.md").write_bytes(("\n".join(lines) + "\n").encode("utf-8"))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--data", type=Path, default=ROOT / "data" / "summaries")
    cli.add_argument(
        "--case", type=Path, help="Default: ../case/paths.csv relative to --data"
    )
    cli.add_argument("--out", type=Path, default=ROOT / "build" / "figures")
    args = cli.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    style()

    def read(stem):
        return pd.read_csv(args.data / (stem + ".csv"))

    case, scores, rho = reconstruct(
        args.case or args.data.parent / "case" / "paths.csv", read("case")
    )
    full = at_capacity(read)
    save(exposure(read), args.out, 1)
    save(method(case, scores), args.out, 2)
    save(rankings(read), args.out, 3)
    save(spending(full), args.out, 4)
    save(example(case), args.out, 5)
    save(intervals(case, rho), args.out, 6)
    save(sweep(read), args.out, 7)
    save(partial(read), args.out, 8)
    save(prices(full, read), args.out, 9)
    write_index(args.out)


if __name__ == "__main__":
    main()
