"""Generate the README illustration from the held-out CRUXEval-O case."""

import argparse
import csv
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]


def render(data):
    def read(name):
        with (data / name).open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))

    gains = [int(r["G"]) for r in read("case.csv")]
    entry = read("balance.csv")[-1]
    k, cap = int(entry["chosen_k"]), int(entry["B"])
    assert (len(gains), k, cap, gains[k], gains[cap]) == (21, 16, 20, 1, 0)
    x = lambda i: 474 + 24 * i
    y = lambda g: 188 - 77 * g
    bg, ink, white, teal, coral, line = (
        "#0c2336",
        "#a4bed1",
        "#f5faff",
        "#52e3c4",
        "#ffac76",
        "#315168",
    )
    items = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="260" viewBox="0 0 1000 260" role="img">',
        "<title>In this CRUXEval-O replay, 16 retries gain one answer. All 20 gain zero.</title>",
        f'<rect width="1000" height="260" rx="16" fill="{bg}"/>',
    ]

    def text(x0, y0, label, size, color=white, bold=400, anchor="start"):
        items.append(
            f'<text x="{x0}" y="{y0}" font-family="Arial, sans-serif" font-size="{size}" fill="{color}" font-weight="{bold}" text-anchor="{anchor}">{escape(str(label))}</text>'
        )

    def stroke(path, color, width=1):
        items.append(
            f'<path d="{path}" stroke="{color}" stroke-width="{width}" fill="none" stroke-linejoin="round"/>'
        )

    text(38, 42, "CRUXEval-O    /    40 requests    /    Free credits", 15, ink, 600)
    text(38, 96, f"{k} of {cap} retries", 38, white, 700)
    for i in range(cap):
        fill = teal if i < k else line
        items.append(
            f'<rect x="{39+16*i}" y="119" width="12" height="30" rx="2" fill="{fill}"/>'
        )
    text(39, 188, "Select", 17, teal, 600)
    text(183, 188, f"+{gains[k]} correct answer", 17, white, 600)
    text(39, 217, "Full budget", 17, ink, 500)
    text(183, 217, "No net change", 17, ink)
    stroke("M403 32 V227", line)
    text(449, 42, "Net gain in correct answers", 17, white, 600)
    for g in [0, 1]:
        stroke(f"M{x(0)} {y(g)} H{x(cap)}", line)
        text(457, y(g) + 5, "+1" if g else "0", 14, ink, 500, "end")
    for i in range(0, cap + 1, 4):
        text(
            x(i), 213, i, 14, teal if i == k else ink, 600 if i == k else 400, "middle"
        )
    text(715, 241, "Number of retries", 14, ink, 400, "middle")

    def trace(a, b, c):
        path = f"M{x(a)} {y(gains[a])}" + "".join(
            f" H{x(i)} V{y(gains[i])}" for i in range(a + 1, b + 1)
        )
        stroke(path, c, 3.5)

    trace(0, k, teal)
    trace(k, cap, coral)
    stroke(f"M{x(k)} 106 V88", teal)
    text(x(k), 79, "Select", 15, teal, 600, "middle")
    for i, c in [(k, teal), (cap, coral)]:
        items.append(
            f'<circle cx="{x(i)}" cy="{y(gains[i])}" r="6" fill="{c}" stroke="{bg}" stroke-width="2"/>'
        )
    items.append("</svg>")
    return "\n".join(items) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/summaries")
    parser.add_argument("--out", type=Path, default=ROOT / "build/overview.svg")
    args = parser.parse_args()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(render(args.data).encode("utf-8"))
