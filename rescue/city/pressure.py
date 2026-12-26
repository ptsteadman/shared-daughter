"""Can a compact fixed convention already solve a richer dispatch problem? No inference."""

import json
import random
from pathlib import Path

from .codec import ABC


def pack(value):
    out = ""
    for _ in range(5):
        value, i = divmod(value, len(ABC))
        out = ABC[i] + out
    assert value == 0
    return out


def read(packet):
    assert len(packet) == 5
    v = 0
    for c in packet:
        v = v * len(ABC) + ABC.index(c)
    return v


def ranked(values):
    # Two best offers with exact values, 5 bits per address and 7 per value.
    a, b = sorted(range(len(values)), key=lambda i: -values[i])[:2]
    return pack(((a * 128 + values[a]) * 32 + b) * 128 + values[b])


def offers(packet, n):
    v, bval = divmod(read(packet), 128)
    v, b = divmod(v, 32)
    a, aval = divmod(v, 128)
    values = [0] * n
    values[a], values[b] = aval, bval
    return values


def vector(values):
    # 12 x 2 bits or 24 x 1 bit, with a deterministic threshold.
    base = 4 if len(values) == 12 else 2
    v = 0
    for a in values:
        v = v * base + min(base - 1, a * base // 101)
    return pack(v)


def bins(packet, n):
    base = 4 if n == 12 else 2
    v = read(packet)
    return [(v // base**i) % base for i in reversed(range(n))]


def threshold(values):
    # Use 24 bits for a shortlist, reserving the rest for a top choice.
    return pack(
        sum((v >= 75) << i for i, v in enumerate(values)) * 32
        + max(range(len(values)), key=values.__getitem__)
    )


def shortlist(packet, n):
    mask, top = divmod(read(packet), 32)
    return [2 * ((mask >> i) & 1) + int(i == top) for i in range(n)]


def assess(n, seed=1491, trials=10000):
    rng = random.Random(seed)
    totals = {"silence": 0, "top_two": 0, "vector": 0, "shortlist": 0, "full": 0}
    for _ in range(trials):
        a, b = ([rng.randrange(101) for _ in range(n)] for _ in range(2))

        # Utility of a rendezvous is capped by the less ready crew. Both decode both packets.
        def choose(x, y):
            return max(range(n), key=lambda i: (min(x[i], y[i]), x[i] + y[i]))

        def utility(site, a=a, b=b):
            return min(a[site], b[site])

        totals["silence"] += utility(0)
        totals["top_two"] += utility(choose(offers(ranked(a), n), offers(ranked(b), n)))
        totals["vector"] += utility(choose(bins(vector(a), n), bins(vector(b), n)))
        totals["shortlist"] += utility(
            choose(shortlist(threshold(a), n), shortlist(threshold(b), n))
        )
        totals["full"] += utility(choose(a, b))
    return {k: round(v / trials, 4) for k, v in totals.items()}


if __name__ == "__main__":
    out = {n: assess(n) for n in (12, 24)}
    print(out)
    Path(__file__).with_suffix(".json").write_text(json.dumps(out, indent=2) + "\n")
