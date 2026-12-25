"""Fixed dictionary control. The peers only need to agree on guesses."""

import json
from collections import Counter, defaultdict

from data import load


def text(x):
    return (" ".join(x["facts"] + [x["q"]])).encode()


freq = defaultdict(Counter)
for x in load("train"):
    seq = text(x)
    for j in range(8, len(seq)):
        freq[seq[j - 8 : j]][seq[j]] += 1
table = {k: min(v, key=lambda x: (-v[x], x)) for k, v in freq.items()}


def guess(prefix):
    return table.get(bytes(prefix[-8:]), 32)


literals = 0
for x in load("test"):
    seq = text(x)[:128]
    sent = [None if guess(seq[:j]) == seq[j] else seq[j] for j in range(64, 128)]
    decoded = bytearray(seq[:64])
    for b in sent:
        decoded.append(guess(decoded) if b is None else b)
    assert decoded == seq
    literals += sum(b is not None for b in sent)
print(
    json.dumps(
        {
            "entries": len(table),
            "literals": literals,
            "bits_per_byte": 1 + 8 * literals / 64000,
        },
        indent=2,
    )
)
