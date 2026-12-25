"""Generate static vector plots from archived results for the research note."""

import json
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "docs"
ink = "#192c40"
blue = "#2556c8"
teal = "#087559"
slate = "#647488"


def plot(file, title, caption, rows, maxval, legend=None):
    out = []

    def text(x, y, value, size=14, fill=ink, weight=400, align="start"):
        out.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{align}">{escape(str(value))}</text>'
        )

    def rect(x, y, w, h, color):
        out.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="2" fill="{color}"/>'
        )

    text(16, 30, title, 19, ink, 650)
    text(16, 52, caption, 14, slate)
    y = 68
    if legend:
        for i, lbl in enumerate(legend):
            rect(16 + 182 * i, y, 11, 11, [slate, blue][i])
            text(33 + 182 * i, y + 11, lbl, 14)
        y += 30
    for name, vals in rows:
        if vals is None:
            text(16, y + 15, name, 15, teal, 600)
            y += 26
            continue
        text(16, y + (22 if legend else 15), name, 14)
        for i, v in enumerate(vals):
            h = 10 if legend else 13
            off = y + 4 + i * 16
            rect(155, off, 196, h, "#e7edf2")
            rect(155, off, 196 * v / maxval, h, [slate, blue][i] if legend else blue)
            text(390, off + h, v, 14, ink, 600, "end")
        y += 41 if legend else 29
    h = y + 9
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="812" height="{2 * h}" viewBox="0 0 406 {h}" font-family="Arial, sans-serif" role="img"><title>{escape(title)}</title><rect width="406" height="{h}" rx="10" fill="#f8fafc"/>'
        + "".join(out)
        + "</svg>"
    )
    (DOC / (file + ".svg")).write_text(svg + "\n")


def main():
    lines = (ROOT / "snapshot/recover.txt").read_text().splitlines()
    plot(
        "poems",
        "Reading the missing opening",
        "Correct guesses out of 128 sets of replies",
        [
            (
                n + " replies" if n != "1" else "1 reply",
                [int(lines[j + i].split()[1]) for j in (1, 6)],
            )
            for i, n in enumerate(("1", "4", "8", "17"))
        ],
        128,
        ["Unrestricted", "32 characters blocked"],
    )
    raw = (ROOT / "routes/counts.txt").read_text()
    counts = {
        k: [int(a), int(b)]
        for k, a, b in re.findall(
            r"^(\w+) \{'received': (\d+), 'correct': (\d+)", raw, re.MULTILINE
        )
    }
    plot(
        "maps",
        "Which messages helped?",
        "Same 96 maps in every condition",
        [
            (v, counts[k])
            for k, v in [
                ("plain", "No advice"),
                ("rule", "Endpoint rule"),
                ("advice", "Advice"),
                ("auto", "Automatic"),
                ("all", "All facts"),
            ]
        ],
        96,
        ["Both facts sent", "Correct route"],
    )
    scores = json.loads((ROOT / "runs/coordination/scores.json").read_text())
    rows = []
    for task, label in [
        ("jobs", "Divide six jobs"),
        ("paths", "Avoid robot collisions"),
    ]:
        rows.append((label, None))
        for m, name in [("deepseek", "DeepSeek"), ("kimi", "Kimi")]:
            for p, v in [("", "peers"), ("lead-", "lead")]:
                rows.append(
                    (
                        name + " · " + v,
                        [
                            sum(x["solved"] for x in scores[f"{m}/{task}/{p}{a}"])
                            for a in ["plain", "shared"]
                        ],
                    )
                )
    plot(
        "leads",
        "Does a lead change the outcome?",
        "Cheapest legal pair found out of 20 games",
        rows,
        20,
        ["No advice", "Predictor advice"],
    )


if __name__ == "__main__":
    main()
