"""Rerun the archived v3 code on development games and inspect three assignment checks."""

import argparse
import json
from pathlib import Path

from diplomacy import Game

from .bench import FIT, fit, score
from .helper import execute
from .history import expand
from .practice import dataset

CHECKS = """
def build(rows):
    return {
        "conflicting_unit_accepted": _bundle(["A MUN H","A MUN - RUH"]) is not None,
        "reciprocal_conflict_accepted": _bundle(["A BUR S A MUN - RUH", "A MUN S A BUR - BEL"]) is not None,
        "opposite_coast_paired": bool(_compatible(_parse("F MAO S F POR - SPA/NC"),["F POR - SPA/SC"])),
        "unconfirmed_convoy_paired": bool(_compatible(_parse("A PIC S A LON - BEL"),["A LON - BEL VIA"])),
    }
"""


def coast_contest(coast):
    """Hold the move and opposition fixed. Vary the coast named in support."""
    game = Game()
    game.clear_units()
    orders = {
        "FRANCE": "F POR - SPA/SC",
        "ITALY": "A GAS - SPA",
        "ENGLAND": "F MAO S F POR - SPA/" + coast,
    }
    for power, order in orders.items():
        game.set_units(power, [" ".join(order.split()[:2])])
    for power, order in orders.items():
        game.set_orders(power, [order], expand=False)
    if game.error:
        raise ValueError(game.error)
    game.process()
    return game.get_state()["units"]["FRANCE"][0]


def evaluate(code, data):
    train = data["train"]
    views = [r for r in data["dev"] if r["view"]["possible"]]
    state = fit(code, train, [])["state"]
    probs = execute(
        code, worker=FIT, task="predict", state=state, views=[r["view"] for r in views]
    )
    return {
        **score(train, views, probs),
        "positive_with_mail": sum(
            r["supported"] and bool(r["view"]["mail"]) for r in train
        ),
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("games", type=Path)
    p.add_argument("acl", type=Path)
    args = p.parse_args()
    code = (Path(__file__).parent / "lab/v3.py.txt").read_text()
    data = dataset(args.games)
    original = evaluate(code, data)
    expand(data, args.acl)
    print(
        json.dumps(
            {
                "original": original,
                "expanded": evaluate(code, data),
                "fleet_after_support": {c: coast_contest(c) for c in ("NC", "SC")},
                "assignment_checks": execute(code + CHECKS, rows=[]),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
