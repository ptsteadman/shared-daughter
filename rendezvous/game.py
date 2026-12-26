"""A dispatch game with private crew readiness, separate processes and a simultaneous radio."""

import argparse
import json
from pathlib import Path

import numpy as np

from nextstudy.evaluate import private

HERE = Path(__file__).parent
N = 24
BITS = (0, 8, 32)


def sample(seed, n, city=None):
    rng = np.random.default_rng(seed)
    # Public estimates of both crews' travel and service times. A local delay affects only its owner.
    travel = rng.integers(5, 61, (n, N, 2))
    work = rng.integers(5, 46, (n, N, 2))
    road = rng.integers(0, 3, (n, N, 1))
    pub = np.concatenate([travel, work, road], axis=-1)
    delay = rng.normal(0, 10, (n, N, 2)) + rng.exponential(6, (n, N, 2))
    delayed = travel * (1 + road * 0.2) + work + delay
    if city is not None:
        # Some approaches take longer than the map suggests. The bias persists across days.
        bias = np.random.default_rng(city).uniform(-18, 18, (N, 3, 2))
        delayed += bias[np.arange(N), road[:, :, 0]] + rng.normal(0, 18, (n, N, 2))
    y = np.rint(np.clip(130 - delayed, 0, 100)).astype(int)
    return pub, y


def score(y, choices):
    a, b = choices
    ok = a == b
    v = np.min(y, axis=2)
    reward = ok * v[np.arange(len(y)), a]
    return {
        "mean": float(reward.mean()),
        "agreement": float(ok.mean()),
        "ceiling": float(v.max(1).mean()),
    }


def check(values, limit):
    a = np.asarray(values)
    if a.ndim != 1 or a.dtype.kind not in "iu" or np.any(a < 0) or np.any(a >= limit):
        raise ValueError("invalid radio symbol or destination")
    return a


def trial(code, practice, test, bits, runner=private, second=None):
    x, y = test
    assert bits in BITS

    def call(role, phase, packets):
        # Layout on each row: [role, bits, phase, sender 0, sender 1, public..., own...].
        meta = np.column_stack(
            [np.full(len(x), v) for v in (role, bits, phase)] + packets
        )
        views = np.column_stack([meta, x.reshape(len(x), -1), y[:, :, role]])
        local = practice if role == 0 or second is None else second
        out, _ = runner(code, local, views, 9271 + role + phase * 10)
        return check(out, 2**bits if phase == 0 else N)

    empty = [np.zeros(len(x), int)] * 2
    packets = [call(k, 0, empty) for k in range(2)] if bits else empty
    choices = [call(k, 1, packets) for k in range(2)]
    return score(y, choices)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("reviewed", type=Path)
    p.add_argument("--block", type=int, required=True, choices=range(1, 25))
    p.add_argument(
        "--fixture",
        action="store_true",
        help="Use development seeds and a small sample",
    )
    p.add_argument("--shuffled", action="store_true")
    args = p.parse_args()
    seed = (800 if args.fixture else 87000) + args.block * 3
    x, y = sample(seed, 4096, seed + 2)
    if args.shuffled:
        y = np.random.default_rng(seed + 2).permutation(y)
    test = sample(seed + 1, 96 if args.fixture else 1024, seed + 2)
    for b in BITS:
        print(
            json.dumps(
                [args.block, b, trial(args.reviewed.read_text(), (x, y), test, b)]
            ),
            flush=True,
        )


if __name__ == "__main__":
    main()
