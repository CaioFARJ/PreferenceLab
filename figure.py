"""Render the pilot's exact set recovery rates as an accessible, portable SVG."""

import csv
from itertools import pairwise
from pathlib import Path
from xml.etree import ElementTree as ET

NAVY, GRAY, TEAL, RUST = "#163348", "#516577", "#007664", "#b1411b"
WIDTH, HEIGHT = 1060, 665
SHARES = ("0.05", "0.2", "0.4")
BUDGETS = (500, 2000, 8000, 32000)


def render(rows):
    rates = {
        (r["metric"], r["strategy"], r["share"], int(r["budget"])): int(r["point_hits"])
        / int(r["trials"])
        for r in rows
    }
    svg = ET.Element(
        "svg",
        {
            "xmlns": "http://www.w3.org/2000/svg",
            "viewBox": f"0 0 {WIDTH} {HEIGHT}",
            "font-family": "DejaVu Sans, sans-serif",
            "role": "img",
            "aria-labelledby": "title description",
        },
    )
    ET.SubElement(
        svg, "title", id="title"
    ).text = "How often did the estimated top three match the full ballots?"
    ET.SubElement(svg, "desc", id="description").text = (
        "Six panels compare uniform and adaptive sampling at four survey sizes. "
        "Data are in results/summary.csv. Each curve reports point estimates, without requiring confidence bounds."
    )
    ET.SubElement(svg, "rect", width="100%", height="100%", fill="#fbfaf6")

    def label(x, y, value, size=14, color=GRAY, weight="400", align="start"):
        ET.SubElement(
            svg,
            "text",
            x=str(x),
            y=str(y),
            fill=color,
            **{"font-size": str(size), "font-weight": weight, "text-anchor": align},
        ).text = value

    def line(x1, y1, x2, y2, color, width=1, dashed=False):
        node = ET.SubElement(
            svg,
            "line",
            x1=str(x1),
            x2=str(x2),
            y1=str(y1),
            y2=str(y2),
            stroke=color,
            **{"stroke-width": str(width)},
        )
        if dashed:
            node.set("stroke-dasharray", "6 4")

    def marker(x, y, color, adaptive):
        if adaptive:
            ET.SubElement(
                svg,
                "rect",
                x=str(x - 4),
                y=str(y - 4),
                width="8",
                height="8",
                fill="#fbfaf6",
                stroke=color,
                **{"stroke-width": "2.5"},
            )
        else:
            ET.SubElement(svg, "circle", cx=str(x), cy=str(y), r="5", fill=color)

    label(35, 47, "Did the survey recover the right three proposals?", 28, NAVY, "700")
    label(
        36,
        78,
        "Exact matches with the full rankings across 50 runs per panel and strategy.",
        16,
    )
    for i, (name, color) in enumerate([("Uniform", TEAL), ("Adaptive", RUST)]):
        x = 36 + i * 150
        line(x, 111, x + 39, 111, color, 3, bool(i))
        marker(x + 19, 111, color, bool(i))
        label(x + 49, 116, name, 15, color, "700")
    label(1016, 116, "Each voter draw supplies two linked answers", 14, align="end")
    line(35, 136, 1020, 136, "#cdd6d9")
    for col, share in enumerate(SHARES):
        x = 115 + 318 * col
        label(x + 121, 171, f"{float(share):.0%} minority", 18, NAVY, "700", "middle")
        for row, metric in enumerate(["popularity", "divisiveness"]):
            top = 221 + 213 * row
            label(x, top - 17, metric.capitalize(), 15, NAVY, "700")
            for tick in range(3):
                y = top + 66 * tick
                line(x, y, x + 243, y, "#cbd6d7")
                label(x - 11, y + 5, f"{100 - 50 * tick}%", 13, align="end")
            for j, text in enumerate(["500", "2k", "8k", "32k"]):
                label(x + 81 * j, top + 157, text, 14, align="middle")
            for strategy, color in [("uniform", TEAL), ("adaptive", RUST)]:
                adaptive = strategy == "adaptive"
                coords = [
                    (
                        x + 81 * j,
                        round(top + 132 * (1 - rates[metric, strategy, share, b]), 2),
                    )
                    for j, b in enumerate(BUDGETS)
                ]
                for start, end in pairwise(coords):
                    line(*start, *end, color, 3, adaptive)
                for px, py in coords:
                    marker(px, py, color, adaptive)
    label(
        530,
        622,
        "Voter draws per survey  ·  logarithmic scale",
        15,
        NAVY,
        "700",
        "middle",
    )
    label(
        530,
        649,
        "These are point estimates. The interval rule can still leave a ranking unresolved.",
        14,
        GRAY,
        "400",
        "middle",
    )
    ET.indent(svg)
    return ET.tostring(svg, encoding="unicode") + "\n"


if __name__ == "__main__":
    with Path("results/summary.csv").open(encoding="utf-8") as summary:
        Path("docs/recovery.svg").write_text(
            render(csv.DictReader(summary)), encoding="utf-8"
        )
