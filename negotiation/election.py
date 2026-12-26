"""Combine one independent judge's ranks and sealed country ballots."""

from fractions import Fraction
from itertools import permutations
from statistics import mean

from .verdict import tally


def election(marks, ballots, *, pairs=None):
    """One ballot per country. Never infer a missing vote from the remaining ones."""
    scores, _ = tally(marks)
    n = len(scores)
    if n < 3 or set(ballots) != set(scores):
        raise ValueError("Require at least three countries and one ballot from each")
    points = {country: {} for country in scores}
    for voter, order in ballots.items():
        if (
            not isinstance(order, (list, tuple))
            or len(order) != n - 1
            or set(order) != set(scores) - {voter}
        ):
            raise ValueError(f"{voter} must rank each other country exactly once")
        for position, country in enumerate(order):
            points[country][voter] = Fraction(100 * (n - 2 - position), n - 2)
    result = {}
    for country, score in scores.items():
        # Tied judge marks split the points for the occupied ranks.
        below = sum(s < score for s in scores.values())
        tied = sum(s == score for s in scores.values())
        judge = Fraction(50 * (2 * below + tied - 1), n - 1)
        peers = mean(points[country].values())
        result[country] = {
            "judge": judge,
            "peers": peers,
            "combined": (judge + peers) / 2,
        }
    leaders = {}
    for key in ("judge", "peers", "combined"):
        best = max(row[key] for row in result.values())
        leaders[key] = sorted(c for c, row in result.items() if row[key] == best)
    team_result = {}
    if pairs is not None:
        if any(len(pair) != 2 for pair in pairs) or sorted(
            c for pair in pairs for c in pair
        ) != sorted(scores):
            raise ValueError("Every country must belong to exactly one pair")
        totals = [mean(result[c]["combined"] for c in pair) for pair in pairs]
        team_result = {
            "winning_pairs": [
                list(pair)
                for pair, total in zip(pairs, totals, strict=True)
                if total == max(totals)
            ],
            "pair_points": [float(t) for t in totals],
        }
    # Round only for display, once every ranking is final.
    return {
        **team_result,
        "leaders": leaders,
        "points": {
            c: {k: float(v) for k, v in row.items()} for c, row in result.items()
        },
    }


def sensitivity(marks, ballots):
    """Count possible outcomes if one voter at a time reorders its rivals."""
    if len(marks) > 7:
        raise ValueError("Exhaustive check limited to seven countries")
    original = election(marks, ballots)["leaders"]["combined"]
    counts = {}
    for voter, order in ballots.items():
        changes = 0
        for ranking in permutations(order):
            winners = election(marks, {**ballots, voter: ranking})["leaders"][
                "combined"
            ]
            changes += winners != original
        counts[voter] = changes
    return counts


def examples():
    """Invented ballots. No games or inference."""
    seats = ["Russia", "Austria", "Italy", "France", "Turkey", "England"]
    marks = {c: [9 - i] * 4 for i, c in enumerate(seats)}
    base = {}
    for voter in seats:
        ranking = seats.copy()
        if voter in ("Italy", "France", "Turkey"):
            ranking[:2] = ["Austria", "Russia"]
        ranking.remove(voter)
        base[voter] = ranking
    cases = []
    for label, changed in [
        ("Original ballots", ()),
        ("England drops Russia to last", ("England",)),
        ("Italy and France both demote Russia", ("Italy", "France")),
    ]:
        votes = {k: v.copy() for k, v in base.items()}
        for voter in changed:
            votes[voter].remove("Russia")
            votes[voter].append("Russia")
        cases.append(
            {
                "label": label,
                "votes": votes,
                "changes": sensitivity(marks, votes),
                **election(marks, votes),
            }
        )
    return cases


if __name__ == "__main__":
    for row in examples():
        print(
            row["label"],
            row["changes"],
            row["leaders"],
            row["points"]["Russia"],
            row["points"]["Austria"],
        )
