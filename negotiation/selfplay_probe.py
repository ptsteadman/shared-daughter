"""Exploratory forecasts on a fixed four-board training and two-board development split."""

import json
from collections import Counter
from statistics import mean

from .bench import FIT, cell, fit, score
from .helper import execute
from .selfplay_data import HERE, training


def through(rows, stage, *, mask=False):
    return [
        {
            **r,
            "view": {
                **r["view"],
                "mail": [
                    [*m[:3], "x" * len(m[3])] if mask else m
                    for m in r["view"]["mail"]
                    if m[0] <= stage
                ],
            },
        }
        for r in rows
    ]


def evaluate(train, dev):
    if {r["episode"] for r in train} & {r["episode"] for r in dev}:
        raise ValueError("Board reused across splits")
    code = (HERE.parents[1] / "negotiation/lab/v3.py.txt").read_text()
    base = mean(r["supported"] for r in train)
    table = score(train, dev, [base] * len(dev))
    results = {}
    for stage, mask in ((0, False), (1, False), (2, False), (1, True), (2, True)):
        # Fit a new model at each cutoff. Masking only at prediction changes the input distribution.
        state = fit(code, through(train, stage, mask=mask), [])["state"]
        preds = execute(
            code,
            worker=FIT,
            task="predict",
            state=state,
            views=[r["view"] for r in through(dev, stage, mask=mask)],
        )
        errors = [(p - r["supported"]) ** 2 for p, r in zip(preds, dev, strict=True)]
        results[str(stage) + ("_length_only" if mask else "")] = {
            "pooled": score(train, dev, preds)["submitted"],
            "boards": {
                k: round(
                    mean(
                        e for e, r in zip(errors, dev, strict=True) if r["episode"] == k
                    ),
                    6,
                )
                for k in sorted({r["episode"] for r in dev})
            },
        }
    return {
        "training_rate": base,
        "constant": table["submitted"],
        "always_no": table["always_no"],
        "four_rates": table["four_rates"],
        "v3_by_round": results,
    }


def counts(data):
    groups = Counter()
    for r in data:
        groups["opportunities"] += 1
        groups["positive"] += r["supported"]
        if any(cell(r["view"])):
            groups["mention"] += 1
            groups["positive_with_mention"] += r["supported"]
    return groups


def main():
    train = training()
    dev = [json.loads(line) for line in (HERE / "dev.jsonl").read_text().splitlines()]
    print(
        json.dumps(
            {"train": counts(train), "dev": counts(dev), "brier": evaluate(train, dev)},
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
