"""Cross-check the reviewed Munich draft on practice data only, with no inference."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

from .helper import execute, practice_games

DRAFT = "4795e427ba3506518edd223c8778bb6e046b0fbcc1640411c3b2f798b09a6801"


def check(folder):
    code = (Path(__file__).parent / "munich" / "draft.py.txt").read_text()
    assert hashlib.sha256(code.encode()).hexdigest() == DRAFT
    games = list(practice_games(folder))
    assert len(games) == 34
    rows = np.array([r for game in games for r in game if r[1]])
    groups = np.array([i for i, game in enumerate(games) for r in game if r[1]])
    y = rows[:, -1]
    bucket = rows[:, 10] + 2 * rows[:, 13]
    pred = np.zeros(len(rows))
    simple = np.zeros(len(rows))
    for i in range(5):
        test = groups % 5 == i
        fit = execute(code, rows=rows[~test].tolist())
        x = rows[test]
        features = np.column_stack(
            (
                np.ones(len(x)),
                np.log1p(x[:, [2, 3, 8, 9, 11, 12]]),
                x[:, 10],
                x[:, 13],
                x[:, 10] * x[:, 13],
            )
        )
        pred[test] = 1 / (
            1
            + np.exp(-np.clip(((features - fit["mu"]) / fit["sd"]) @ fit["b"], -30, 30))
        )
        for k in range(4):
            train = (~test) & (bucket == k)
            simple[test & (bucket == k)] = (y[train].sum() + 1) / (train.sum() + 2)
    losses = {
        name: round(float(np.mean((y - v) ** 2)), 6)
        for name, v in [("zero", 0), ("draft", pred), ("four_rates", simple)]
    }
    fit = execute(code, rows=rows.tolist())
    example = {}
    for word in ("Yes", "No"):
        view = {
            "country": "GERMANY",
            "units": {"GERMANY": ["A MUN"], "FRANCE": ["A BUR"]},
            "mail": [
                [1, "GERMANY", "FRANCE", "Support Munich to Ruhr?"],
                [2, "FRANCE", "GERMANY", word + ", A BUR S A MUN - RUH."],
            ],
        }
        example[word] = (
            execute(
                code, state=fit, view=view, question="Will FRANCE support A MUN - RUH?"
            ).split("%")[0]
            + "%"
        )
    return {
        "fall_rows": len(y),
        "positive": int(y.sum()),
        "weights": fit["b"],
        "brier": losses,
        "example": example,
    }


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1])), indent=2))
