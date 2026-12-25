"""Offline tasks. No calls or execution of generated policies."""

from functools import lru_cache

import numpy as np

from coordination.tasks import game

TASKS = ("jobs", "paths", "radio")
BITS = (0, 4, 8, 15)


def start(task, wave, practice):
    if task not in TASKS or wave not in range(1, 5):
        raise ValueError
    return (
        3000000
        + TASKS.index(task) * 1000000
        + wave * 100000
        + (0 if practice else 50000)
    )


def binding(g):
    return g.optimum() > sum(map(min, g.costs))


def offer_view(g, k):
    return [
        [c, min((g.public[1 - k][j] for j in g.legal(k, i)), default=100)]
        for i, c in enumerate(g.costs[k])
    ]


def radio(seed, n):
    # Each district has a different response to weather and local conditions.
    # At t+1 both sides receive the delayed snapshot for t, even if no message was sent.
    rng = np.random.default_rng(seed)
    past = rng.integers(2, size=15)
    x = []
    y = []
    for step in range(n):
        if step % 32 == 0:
            past = rng.integers(2, size=15)
        weather = np.full(15, rng.integers(3))
        area = rng.integers(3, size=15)
        value = rng.integers(1, 6, size=15)
        prob = 1 / (
            1
            + np.exp(
                -(
                    -3.2
                    + 1.55 * past
                    + 0.8 * weather
                    + 1.1 * area
                    - 2.1 * past * (area == 2)
                )
            )
        )
        x.append(np.column_stack((past, weather, area, value)))
        past = (rng.random(15) < prob).astype(int)
        y.append(past)
    return np.array(x, float), np.array(y, float)


@lru_cache(maxsize=3)
def dataset(task, wave, practice=False):
    seed = start(task, wave, practice)
    if task == "radio":
        x, y = radio(seed, 4096 if practice else 2048)
        return x, y, None
    games = [game(task, seed + i) for i in range(2048 if practice else 1000)]
    x = np.asarray([offer_view(g, k) for g in games for k in range(2)], float)
    y = (
        np.array([g.labels(k) for g in games for k in range(2)], float)
        if practice
        else None
    )
    return x, y, games


def encode(p, actual, weight, bits, packed=False):
    if bits not in BITS:
        raise ValueError(bits)
    if bits == 15:
        return actual.astype(int)
    if packed:
        return actual[np.argsort(-weight, kind="stable")[:bits]].astype(int)
    wrong = (p >= 0.5) != actual
    # Four bits per symbol. Zero = padding, 1..15 toggle the prediction.
    return np.array(
        [
            i + 1 if wrong[i] else 0
            for i in np.argsort(-weight * wrong, kind="stable")[: bits // 4]
        ],
        int,
    )


def decode(p, packet, weight, bits, packed=False):
    if bits == 15:
        return packet
    out = (p >= 0.5).astype(int)
    if packed:
        out[np.argsort(-weight, kind="stable")[:bits]] = packet
    else:
        for j in packet:
            if j:
                out[j - 1] ^= 1
    return out


def channel(x, y, forecasts):
    p, q = map(np.asarray, forecasts)
    for a in (p, q):
        if a.shape != y.shape or not np.isfinite(a).all() or np.any((a < 0) | (a > 1)):
            raise ValueError("invalid forecasts")
    weights = x[:, :, 3]
    # Independent replicas must agree on the predicted bits.
    if not np.array_equal(p >= 0.5, q >= 0.5):
        raise ValueError("models disagree")
    out = {}
    for b in BITS:
        for packed in (False, True) if b in (4, 8) else (False,):
            key = ("packed" if packed else "bits") + str(b)
            decoded = [
                decode(z, encode(v, a, w, b, packed), w, b, packed)
                for v, z, a, w in zip(p, q, y, weights, strict=True)
            ]
            out[key] = float(np.sum(weights * (np.array(decoded) == y)) / weights.sum())
    return out


def offers(games, answers):
    if any(len(a) != len(games) for a in answers):
        raise ValueError
    wins = []
    bad = 0
    sub = []
    for i, g in enumerate(games):
        picks = [a[i] for a in answers]
        valid = all(
            isinstance(a, list)
            and len(a) == 2
            and all(type(k) is int and 0 <= k < len(g.costs[0]) for k in a)
            and a[0] != a[1]
            for a in picks
        )
        bad += int(not valid)
        win = int(valid and g.best(picks)[0] == g.optimum())
        wins.append(win)
        if g.task == "paths" and binding(g):
            sub.append(win)
    return {
        "wins": sum(wins),
        "games": len(wins),
        "invalid": bad,
        "binding_wins": sum(sub),
        "binding_games": len(sub),
    }


def check_old():
    gs = [game("paths", 90000 + i) for i in range(1000)]
    result = {}
    for name in ["own", "sum"]:
        answers = [
            [
                sorted(
                    range(10),
                    key=lambda i: sum(offer_view(g, k)[i][: 1 if name == "own" else 2]),
                )[:2]
                for g in gs
            ]
            for k in (0, 1)
        ]
        result[name] = offers(gs, answers)
    return result
