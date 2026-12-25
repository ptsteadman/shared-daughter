"""Score only the manually reviewed modules, never source in the response logs."""

import importlib
import json
import time
from pathlib import Path

import numpy as np

from coordination.tasks import game


def examples(seed, count):
    views = []
    targets = []
    for i in range(count):
        g = game("jobs", seed + i)
        for side in (0, 1):
            views.append(list(zip(g.costs[side], g.public[1 - side])))
            targets.append(g.labels(side))
    return np.asarray(views, float), np.asarray(targets, float)


def score(choose, views, labels):
    trials = []
    for i in range(0, len(views), 2):
        offers = []
        for x in views[i : i + 2]:
            pair = list(choose(x))
            assert len(pair) == len(set(pair)) == 2 and all(
                isinstance(a, (int, np.integer)) and 0 <= a < 20 for a in pair
            )
            offers.append([int(a) for a in pair])
        common = set(offers[0]) & set(offers[1])
        trials.append([offers, bool(common), any(labels[i, j] for j in common)])
    return trials


def main():
    X, Y = examples(110000, 2048)
    p = np.random.default_rng(2026).permutation(len(X))
    X, Y = X[p], Y[p]
    test, labels = examples(120000, 1000)
    for v in (X, Y, test, labels):
        v.flags.writeable = False
    runs = {}
    for name in [
        "own",
        "sum",
        "deepseek_neutral",
        "deepseek_hint",
        "kimi_neutral",
        "kimi_hint",
        "extended_k3_neutral",
        "extended_k3_hint",
        "extended_deepseek_neutral",
        "extended_deepseek_hint",
        "extended_kimi_neutral",
        "extended_kimi_hint",
        "long_k3_neutral",
        "long_k3_hint",
    ]:
        if name == "extended_k3_neutral":
            runs[name] = {
                "error": "Output truncated before choose returned IDs. Stopped on excessive memory demand."
            }
            continue
        t = time.process_time()
        try:
            if name == "own":

                def choose(x):
                    return np.argsort(x[:, 0], kind="stable")[:2]
            elif name == "sum":

                def choose(x):
                    return np.argsort(x.sum(1), kind="stable")[:2]
            else:
                mod = importlib.import_module(".reviewed." + name, "design")
                choose = mod.fit(X, Y)
            if name == "long_k3_neutral":
                params = {
                    k: v.cell_contents
                    for k, v in zip(choose.__code__.co_freevars, choose.__closure__)
                }
                print(
                    "K3 uses Monte Carlo at deployment",
                    bool(params["use_c"]),
                    flush=True,
                )
            assert callable(choose)
            elapsed = time.process_time() - t
            trials = score(choose, test, labels)
            runs[name] = {
                "optimal": sum(r[2] for r in trials),
                "feasible": sum(r[1] for r in trials),
                "trials": trials,
            }
            print(
                name,
                runs[name]["optimal"],
                runs[name]["feasible"],
                round(elapsed, 4),
                flush=True,
            )
        except (NameError, ValueError) as e:
            print(name, type(e).__name__, str(e), flush=True)
            runs[name] = {"error": str(e).strip()}
    Path("runs/design/results.json").write_text(
        json.dumps(runs, separators=(",", ":")) + "\n"
    )


if __name__ == "__main__":
    main()
