"""Measure exact recovery with a deliberately synchronized omission code."""

import json
from pathlib import Path

import mlx.core as mx
import numpy as np

from data import SEED, load
from scale import fit

models = [fit(s)[0] for s in (SEED, SEED + 1)]
stream = np.array(
    [list((" ".join(x["facts"] + [x["q"]])).encode())[:128] for x in load("test")],
    dtype=np.int32,
)
assert stream.shape == (1000, 128)
gold = stream[:, 64:]


def predictions(m, short):
    if short:
        # Each window ends immediately before the byte to predict.
        tokens = np.lib.stride_tricks.sliding_window_view(stream[:, :127], 8, axis=1)[
            :, 56:
        ].reshape(-1, 8)
        return np.concatenate(
            [
                np.array(mx.argmax(m(mx.array(tokens[i : i + 512]))[:, -1, :], axis=-1))
                for i in range(0, len(tokens), 512)
            ]
        ).reshape(1000, 64)
    return np.concatenate(
        [
            np.array(mx.argmax(m(mx.array(stream[i : i + 32, :127])), axis=-1))[:, 63:]
            for i in range(0, len(stream), 32)
        ]
    )


pred = [predictions(m, False) for m in models]
out = []
for i in range(2):
    send = pred[i] != gold
    row = {
        "sender": i,
        "literal_bytes": int(send.sum()),
        "bits_per_byte": float(1 + 8 * send.mean()),
        "conditions": {},
    }
    for name, guess in [
        ("matched", pred[i]),
        ("other_seed", pred[1 - i]),
        ("same_last_8", predictions(models[i], True)),
    ]:
        # For exact strings, it suffices to check for the FIRST divergence on the
        # true prefix. Until then, that prefix equals the receiver's reconstruction.
        ok = send | (guess == gold)
        row["conditions"][name] = {
            "exact": int(np.all(ok, axis=1).sum()),
            "teacher_forced_correct": int(ok.sum()),
        }
    out.append(row)
    print(row, flush=True)
    models[i].save_weights("byte-" + str(i) + ".safetensors")
Path("swap.json").write_text(json.dumps(out, indent=2) + "\n")
