"""Calibration data for an optional team-authored helper. Never imports submitted code."""

import json
import math
import random
import re

from .plan import DATA


def tokens(s):
    return set(re.findall(r"[A-Za-z_][A-Za-z_0-9]{2,}", s.lower()))


def features(a, b):
    def overlap(s, t):
        return len(s & t) / max(1, len(s | t))

    x, y = tokens(a), tokens(b)

    def quoted(s):
        return set(re.findall(r"`([^`\n]+)`", s))

    u, v = quoted(a), quoted(b)
    return [
        math.log1p(min(len(x), len(y))),
        math.log1p(max(len(x), len(y))),
        overlap(x, y),
        len(x & y) / max(1, min(len(x), len(y))),
        overlap(u, v),
        math.log1p(len(u & v)),
    ]


def dataset():
    rows = []
    for r in json.loads((DATA / "gold_conflict_report.json").read_text())[
        "all_results"
    ]:
        if r["repo"] == "pallets_click_task" or any(
            r[k] for k in ("patch1_apply_failed", "patch2_apply_failed", "error")
        ):
            continue
        folder = DATA / r["repo"] / ("task" + str(r["task_id"]))
        a, b = [
            (folder / f"feature{r[key]}" / "feature.md").read_text()
            for key in ["f1", "f2"]
        ]
        rows.append((features(a, b), int(r["has_conflict"])))
    random.Random(718).shuffle(rows)
    assert len(rows) == 531 and sum(y for _, y in rows) == 404
    return rows


def smoke():
    rows = dataset()
    # Check a deliberately simple local predictor using cross-products. No test labels used.
    import numpy as np

    x = np.array([v for v, y in rows])
    y = np.array([y for _, y in rows])
    assert x.shape == (531, 6) and np.isfinite(x).all()
    x = np.column_stack((np.ones(len(x)), x))
    w = np.linalg.solve(x.T @ x + np.eye(7), x.T @ y)
    assert np.isfinite(w).all()
    print(
        len(x),
        "pairs outside Click,",
        int(y.sum()),
        "reference conflicts. Local fit smoke check passed.",
    )


if __name__ == "__main__":
    smoke()
