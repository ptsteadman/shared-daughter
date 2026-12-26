"""Keep only movements, orders and bilateral mail from the paper's benchmark games."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from .archive import index, known


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("games", type=Path)
    p.add_argument("acl", type=Path)
    p.add_argument("human", type=Path)
    p.add_argument("extracted", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    paths = sorted(
        args.extracted.glob("data/sam-exp???-bench/runs/run_?????/lmvsgame.json")
    )
    if len(paths) != 200:
        raise ValueError("Expected 200 benchmark runs, excluding intervention replays")
    blocked = known(args.games, args.acl)
    with closing(
        sqlite3.connect(args.human.resolve().as_uri() + "?mode=ro", uri=True)
    ) as human:
        blocked.update(k for (k,) in human.execute("SELECT opening FROM games"))
    args.output.touch(mode=0o600, exist_ok=False)
    with closing(sqlite3.connect(args.output)) as db, db:
        print(
            json.dumps(
                index(
                    (path.read_bytes() for path in paths),
                    db,
                    blocked,
                    source="ai_bench",
                ),
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
