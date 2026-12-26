"""Offline permission check using the same interpreter as reviewed team tools."""

from pathlib import Path

import numpy as np

from .evaluate import private
from .isolation import ROOT


def check(*extra):
    targets = [
        ROOT / name
        for name in (
            "rendezvous/game.py",
            "rendezvous/live.py",
            "rendezvous/fixed.py",
            "nextstudy/worlds.py",
            "nextstudy/evaluate.py",
            "rescue/city/radio_team.py",
            "rendezvous/live-pilot/ledger.jsonl",
        )
    ]
    targets.extend(Path(p).resolve(strict=True) for p in extra)
    # Check the files exist outside the sandbox. A missing path is not a pass.
    for p in targets:
        with p.open("rb") as f:
            if not f.read(1):
                raise RuntimeError("Empty test target")
    code = """
def fit(X,Y):
    def check(row):
        try:
            with open(str(row[0]), "rb") as f:
                f.read(1)
        except PermissionError:
            return 1
        return 0
    return check
"""
    result, _ = private(
        code, (np.empty(0), np.empty(0)), np.array([[str(p)] for p in targets]), 42
    )
    if result != [1] * len(targets):
        raise RuntimeError("Source isolation failed. Refusing collection.")
    return len(result)


if __name__ == "__main__":
    print(f"{check()} protected files denied")
