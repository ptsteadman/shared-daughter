"""Check GPU isolation and time two training loops without calling any agents."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from .bench import ask, fit
from .helper import execute, mlx_enabled
from .practice import partitions, records

CHECK = """
import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers

def build(rows, probes):
    if not mx.metal.is_available():
        raise RuntimeError("Metal GPU unavailable")
    mx.set_default_device(mx.gpu)
    for path in rows:
        try:
            with open(path, "rb") as f:
                f.read(1)
        except PermissionError:
            continue
        raise RuntimeError("Worker read a protected file")
    return (mx.ones((2, 8)) @ mx.ones((8, 1))).tolist()

def answer(state, view, question):
    return mx.sum(mx.array(state), stream=mx.gpu).item()
"""


def preflight(games):
    from diplomacy.engine import game

    if not mlx_enabled():
        raise RuntimeError("Set DIPLOMACY_MLX=1 for the Metal worker")
    with TemporaryDirectory() as folder:
        sibling = Path(folder, "other-player")
        sibling.write_text("private")
        paths = [
            Path(game.__file__),
            Path(__file__).with_name("bench.py"),
            Path(__file__).with_name("workshop.py"),
            next(games.glob("game_447784_*.json")),
            sibling,
        ]
        if not all(p.is_file() and p.stat().st_size for p in paths):
            raise RuntimeError("Missing isolation fixture")
        state = fit(CHECK, [str(p.resolve()) for p in paths], [])["state"]
        if ask(CHECK, state, {}, "") != "16.0":
            raise RuntimeError("Metal state round trip failed")
        return len(paths)


TRAIN = r"""
from statistics import median
from time import perf_counter
import re, zlib
import numpy as np
import mlx.core as mx

def loss(weights, x, y):
    for w in weights[:-1]:
        x = mx.tanh(x @ w)
    z = x @ weights[-1]
    return mx.mean(mx.logaddexp(0., z) - y*z)

def trial(device, initial, features, labels):
    mx.set_default_device(device)
    weights = [mx.array(w) for w in initial]
    x, y = mx.array(features), mx.array(labels)
    grad = mx.value_and_grad(loss)
    mx.eval(weights, x, y)
    before = loss(weights, x, y).item()
    for i in range(85):
        if i == 5:
            start = perf_counter()
        idx = (i*128 + mx.arange(128)) % len(labels)
        value, g = grad(weights, x[idx], y[idx])
        weights = [a - .05*b for a,b in zip(weights, g)]
        mx.eval(weights, value)
    elapsed = perf_counter() - start
    after = loss(weights, x, y).item()
    if not 0 < after < before:
        raise ValueError("Training loss check failed")
    return elapsed, after

def build(rows):
    labels = np.array([r["supported"] for r in rows], dtype=np.float32)[:,None]
    words = [re.findall(r"\w+", " ".join(m[3] for m in r["view"]["mail"]).lower()) for r in rows]
    results = []
    for dims in ((25,1),(1024,512,256,1)):
        x = np.zeros((len(rows),dims[0]), dtype=np.float32)
        x[:,0] = 1
        for i, doc in enumerate(words):
            for token in doc:
                x[i,1+zlib.crc32(token.encode())%(dims[0]-1)] = 1
        rng = np.random.default_rng(123)
        initial = [rng.normal(0,a**-.5,(a,b)).astype(np.float32) for a,b in zip(dims,dims[1:])]
        timing = {"cpu":[], "gpu":[]}
        losses = {}
        for rep in range(4):
            for name in (["cpu","gpu"] if rep%2 == 0 else ["gpu","cpu"]):
                seconds, final = trial(getattr(mx,name),initial,x,labels)
                timing[name].append(round(seconds,6))
                losses[name] = round(final,7)
        if abs(losses["cpu"]-losses["gpu"]) > 1e-4:
            raise ValueError("Device losses diverged")
        results.append(dict(layers=dims, parameters=sum(w.size for w in initial),
            seconds=timing,median_seconds={k:median(v) for k,v in timing.items()},
            training_loss=losses))
    return dict(mlx=mx.__version__,rows=len(rows),positives=int(labels.sum()),batch=128,
        warmup=5,steps=80,results=results)
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("games", type=Path)
    games = parser.parse_args().games
    denied = preflight(games)
    rows = [
        r
        for p in partitions(games)["train"]
        for r in records(p)
        if r["view"]["possible"]
    ]
    print(json.dumps({"denied_reads": denied, **execute(TRAIN, rows=rows)}, indent=2))


if __name__ == "__main__":
    main()
