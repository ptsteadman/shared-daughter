"""Sample whole archived games, reconstruct legal menus, and compare fixed predictors."""

import argparse
import json
import sqlite3
import zlib
from contextlib import closing
from itertools import permutations
from pathlib import Path

import numpy as np
from diplomacy import Game

from .bench import FIT, fit, score
from .helper import execute
from .history import expand
from .practice import dataset, stats
from .records import province, supports


def opportunities(game, phases, source):
    for phase in phases:
        units = phase["units"]
        game.set_state({k: phase[k] for k in ("name", "units", "centers")})
        menus = game.get_all_possible_orders()
        legal = {}
        for power, army in units.items():
            orders = phase["orders"].get(power)
            if not army or not orders or len(orders) != len(army):
                continue
            options = {o for u in army for o in menus[u[2:]] if o.startswith(u + " ")}
            if not set(orders) <= options or {
                " ".join(o.split()[:2]) for o in orders
            } != set(army):
                continue
            legal[power] = sorted(options)
        for me, other in permutations(sorted(legal), 2):
            mine = {province(u[2:]) for u in units[me]}
            possible = supports(legal[other], mine)
            if not possible:
                continue
            issued = phase["orders"][other]
            view = {
                "phase": phase["name"],
                "country": me,
                "other": other,
                "units": units,
                "centers": phase["centers"],
                "legal": legal[other],
                "possible": possible,
                "mail": [m for m in phase["mail"] if {m[1], m[2]} == {me, other}],
            }
            yield {
                "source": source,
                "view": view,
                "orders": issued,
                "own_orders": phase["orders"][me],
                "supported": bool(supports(issued, mine)),
            }


def sample(path, n, *, held=False, source="dipnet"):
    if n < 1:
        raise ValueError("Choose a positive number of games")
    engine = Game()
    result = []
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("SELECT source FROM provenance").fetchall() != [(source,)]:
            raise ValueError("Archive source mismatch")
        # Hash prefixes 0 and 1 are permanently unavailable to the training loader.
        query = (
            "SELECT phases FROM games WHERE opening "
            + ("<" if held else ">=")
            + " '2' ORDER BY opening"
        )
        if source == "ai_bench":
            if not held:
                raise ValueError(
                    "Use the separate AI calibration split in negotiation.shift"
                )
            query = "SELECT phases FROM games ORDER BY opening"
        for (blob,) in db.execute(query):
            rows = list(
                opportunities(engine, json.loads(zlib.decompress(blob)), source)
            )
            if rows:
                result.append(rows)
            if len(result) == n:
                return result
    raise ValueError("Not enough eligible games")


def flatten(groups):
    return [r for group in groups for r in group]


def paired(loss, base):
    """Average games equally and resample paired games, keeping both fits fixed."""
    delta = np.array(loss) - np.array(base)
    draws = np.random.default_rng(502).choice(delta, (10000, len(delta))).mean(axis=1)
    return {
        "games": len(delta),
        "lower_error": int((delta < 0).sum()),
        "mean_change": round(float(delta.mean()), 7),
        "interval": np.quantile(draws, [0.025, 0.975]).round(7).tolist(),
    }


def compare(train, held, code, reference):
    state = fit(code, train, [])["state"]
    results = {}
    for name, groups in held.items():
        rows = flatten(groups)
        probs = execute(
            code,
            worker=FIT,
            task="predict",
            state=state,
            views=[r["view"] for r in rows],
        )
        result = score(train, rows, probs)
        if len(groups) > 1:
            errors = [
                (p - r["supported"]) ** 2 for p, r in zip(probs, rows, strict=True)
            ]
            losses = [
                float(e.mean())
                for e in np.split(errors, np.cumsum([len(g) for g in groups])[:-1])
            ]
            if name in reference:
                result["vs_original_fit"] = paired(losses, reference[name])
            else:
                reference[name] = losses
        results[name] = result
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("games", type=Path)
    p.add_argument("acl", type=Path)
    p.add_argument("db", type=Path)
    p.add_argument("--ai", type=Path)
    args = p.parse_args()
    data = dataset(args.games)
    expand(data, args.acl)
    code = (Path(__file__).parent / "lab/v3.py.txt").read_text()
    held = {
        "original_dev": [[r for r in data["dev"] if r["view"]["possible"]]],
        "new_dev": sample(args.db, 32, held=True),
    }
    if args.ai:
        held["ai_dev"] = sample(args.ai, 32, held=True, source="ai_bench")
    groups = sample(args.db, 128)
    extra = flatten(groups)
    report = {
        "source": "dipnet",
        "extra_train": stats(extra),
        "new_dev": stats(flatten(held["new_dev"])),
        "extra_support_with_mail": sum(
            r["supported"] and bool(r["view"]["mail"]) for r in extra
        ),
    }
    reference = {}
    for n in [0, 32, 128]:
        rows = data["train"] + flatten(groups[:n])
        report[f"added_{n}"] = compare(rows, held, code, reference)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
