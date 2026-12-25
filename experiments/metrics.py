"""Resample whole matched team pairs within one task and one wave."""

import random
from statistics import mean


def interval(deltas, cases_per_pair=8):
    rng = random.Random(239)
    n = len(deltas)
    if not n:
        return None
    estimates = sorted(
        sum(rng.choices(deltas, k=n)) * 100 / (cases_per_pair * n) for i in range(10000)
    )
    return [
        round(100 * mean(deltas) / cases_per_pair, 2),
        round(estimates[249], 2),
        round(estimates[9749], 2),
    ]
