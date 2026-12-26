"""Check what a contested move prevented, holding other orders constant."""

import json
import sys
from pathlib import Path

from .records import adjudicate

GAME = "game_433761_ENGLAND_AG.json"


def check(folder):
    phases = json.loads((folder / GAME).read_text())["phases"]
    phase = next(p for p in phases if p["name"] == "F1901M")

    def play(austria="F ALB - GRE", turkey="A BUL - GRE", italy="F ION H"):
        moves = {
            "AUSTRIA": [austria],
            "TURKEY": [turkey, "A CON - BUL"],
            "ITALY": [italy],
        }
        result = adjudicate({"state": phase["state"], "orders": moves})
        if result is None:
            raise ValueError("Could not adjudicate orders")
        return {
            loc: next(
                (
                    p
                    for p, units in result.items()
                    if any(u.split()[1] == loc for u in units)
                ),
                None,
            )
            for loc in ("GRE", "RUM")
        }

    cases = {
        "contest": play(),
        "Austria stays home": play(austria="F ALB H"),
        "Turkey takes Rumania": play(turkey="A BUL - RUM"),
        "Italy backs Turkey": play(italy="F ION S A BUL - GRE"),
    }
    assert cases == {
        "contest": {"GRE": None, "RUM": None},
        "Austria stays home": {"GRE": "TURKEY", "RUM": None},
        "Turkey takes Rumania": {"GRE": "AUSTRIA", "RUM": "TURKEY"},
        "Italy backs Turkey": {"GRE": "TURKEY", "RUM": None},
    }
    return cases


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1])), indent=2))
