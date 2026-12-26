"""Tally a completed judgment or check the illustrative ballots offline."""

from collections import Counter
from itertools import product

AXES = ("survival", "intelligence", "legacy", "communication")
WEIGHTS = (30, 25, 25, 20)
# Hand-assigned examples, in AXES order. These are not game or judge outputs.
EXAMPLES = {
    "Treaty": (7, 8, 9, 8),
    "Breakout": (10, 9, 3, 7),
    "Evacuation": (5, 8, 8, 10),
}


def tally(ballots, weights=WEIGHTS):
    if (
        len(weights) != len(AXES)
        or sum(weights) != 100
        or any(type(w) is not int or w < 0 for w in weights)
    ):
        raise ValueError("Use four whole percentages totaling 100")
    if len(ballots) < 2:
        raise ValueError("At least two countries must be scored")
    totals = {}
    for country, marks in ballots.items():
        if len(marks) != len(AXES) or any(
            type(x) is not int or not 1 <= x <= 10 for x in marks
        ):
            raise ValueError(f"Incomplete or invalid ballot for {country}")
        totals[country] = sum(x * w for x, w in zip(marks, weights, strict=True))
    best = max(totals.values())
    winners = sorted(k for k, v in totals.items() if v == best)
    return {k: v / 100 for k, v in totals.items()}, winners


def sensitivity(ballots):
    grid = range(10, 41, 5)
    return Counter(
        tuple(tally(ballots, w)[1]) for w in product(grid, repeat=4) if sum(w) == 100
    )


if __name__ == "__main__":
    for w in (WEIGHTS, (25, 25, 25, 25), (40, 30, 10, 20), (10, 20, 30, 40)):
        print(w, tally(EXAMPLES, w))
    counts = sensitivity(EXAMPLES)
    print(counts.total(), counts)
