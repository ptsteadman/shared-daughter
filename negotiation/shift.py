"""Check the support rate and transfer between human and AI historical games."""

import argparse
import json
import sqlite3
import zlib
from contextlib import closing
from pathlib import Path

from diplomacy import Game

from .history import expand
from .practice import dataset, stats
from .press_data import compare, flatten, opportunities, sample


def ai_groups(path):
    # Reserve the first 32 openings for the original evaluation. The last 32
    # form a separate calibration set. Neither enters the workshop sampler.
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if db.execute("SELECT source FROM provenance").fetchall() != [("ai_bench",)]:
            raise ValueError("Expected AI archive")
        blobs = db.execute("SELECT phases FROM games ORDER BY opening").fetchall()
    if len(blobs) != 200:
        raise ValueError("Expected 200 distinct benchmark games")
    engine = Game()
    train = []
    held = []
    direct = 0
    total = 0
    for i, (blob,) in enumerate(blobs[:32] + blobs[-32:]):
        phases = json.loads(zlib.decompress(blob))
        rows = list(opportunities(engine, phases, "ai_bench"))
        if not rows:
            raise ValueError("Empty game would change the evaluation split")
        if i >= 32:
            train.append(rows)
            continue
        held.append(rows)
        for p in phases:
            owners = {
                unit.split()[1].split("/")[0]: power
                for power, units in p["units"].items()
                for unit in units
            }
            pairs = set()
            for power, orders in p["orders"].items():
                for order in orders or []:
                    tokens = order.split()
                    if len(tokens) < 5 or tokens[2] != "S":
                        continue
                    other = owners.get(tokens[4].split("/")[0])
                    if other and other != power:
                        total += 1
                        pairs.add((power, other))
            direct += len(pairs)
    return (
        train,
        held,
        {
            "all_cross_power_orders": total,
            "directed_events_before_legality_checks": direct,
        },
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for field in ("games", "acl", "db", "ai"):
        p.add_argument(field, type=Path)
    args = p.parse_args()
    data = dataset(args.games)
    expand(data, args.acl)
    code = (Path(__file__).parent / "lab/v3.py.txt").read_text()
    train, held, counts = ai_groups(args.ai)
    checks = {"new_dev": sample(args.db, 32, held=True), "ai_dev": held}
    report = {
        "audit": counts,
        "ai_sample": stats(flatten(train)),
        "ai_dev": stats(flatten(held)),
    }
    reference = {}
    for name, rows in [
        ("original", data["train"]),
        ("original_plus_ai", data["train"] + flatten(train)),
        ("ai_only", flatten(train)),
    ]:
        report[name] = compare(rows, checks, code, reference)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
