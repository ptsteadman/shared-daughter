"""Count prospective Fall bargaining positions using only the public board."""

import itertools
import json
import sys
from pathlib import Path

from diplomacy import Game

from .records import adjudicate, province


def contests(phase, min_units=2):
    state = phase["state"]
    game = Game()
    game.set_state(state)
    legal = game.get_all_possible_orders()
    units = state["units"]
    orders = {
        p: {o for u in us for o in legal[u.split()[1]] if o.startswith(u + " ")}
        for p, us in units.items()
    }
    for power in sorted(units):
        if len(units[power]) < min_units:
            continue
        for move in sorted(orders[power]):
            tok = move.split()
            if len(tok) != 4 or tok[2] != "-":
                continue
            target = province(tok[3])
            if target not in game.map.scs or target in state["centers"][power]:
                continue
            for ally, rival in itertools.permutations(sorted(set(units) - {power}), 2):
                supports = [
                    o
                    for o in orders[ally]
                    if " S " in o
                    and o.split()[4:5] == [tok[1]]
                    and " - " in o
                    and province(o.split()[-1]) == target
                ]
                approaches = [
                    o
                    for o in orders[rival]
                    if len(o.split()) == 4
                    and " - " in o
                    and province(o.split()[-1]) == target
                ]
                if supports and approaches:
                    for s, t in itertools.product(sorted(supports), sorted(approaches)):
                        yield power, ally, rival, move, s, t


def resolve(phase, powers, moves, skip):
    a, b, c = powers
    x, s, t, y, r, u = moves
    actions = {a: [x, r], b: [y, s], c: [t, u]}
    after = adjudicate({"state": phase["state"], "orders": actions}, skip)
    if after is None:
        return None
    return [
        province(o.split()[-1]) in {province(unit.split()[1]) for unit in after[p]}
        for o, p in [(x, a), (y, b)]
    ]


def exchange(phase, options):
    """Two distinct contested supply centers with reciprocal, pivotal support."""
    for a, b, c, x, s, t in options:
        for d, e, f, y, r, u in options:
            if (d, e, f) != (b, a, c) or province(x.split()[-1]) == province(
                y.split()[-1]
            ):
                continue
            orders = [x, s, t, y, r, u]
            if len({province(o.split()[1]) for o in orders}) != 6:
                continue

            def outcome(skip, powers=(a, b, c), moves=orders):
                return resolve(phase, powers, moves, skip)

            if (
                outcome(None) == [True, True]
                and outcome(s) == [False, True]
                and outcome(r) == [True, False]
            ):
                return {"powers": [a, b, c], "orders": orders}
    return None


def screen(folder):
    n = eligible = 0
    games = set()
    swaps = []
    open_example = None
    for path in sorted(folder.glob("game_*.json")):
        for phase in json.loads(path.read_text())["phases"]:
            if not (phase["name"].startswith("F") and phase["name"].endswith("M")):
                continue
            n += 1
            options = list(contests(phase))
            if options:
                eligible += 1
                games.add(path.name)
                if open_example is None:
                    occupied = {
                        province(u.split()[1])
                        for units in phase["state"]["units"].values()
                        for u in units
                    }
                    empty = [
                        v for v in options if province(v[3].split()[3]) not in occupied
                    ]
                    pair = exchange(phase, empty)
                    if pair:
                        open_example = [path.name, phase["name"], pair]
                example = exchange(phase, options)
                if example:
                    swaps.append((path.name, phase["name"], example))
    return {
        "fall_phases": n,
        "eligible": eligible,
        "games": len(games),
        "reciprocal": len(swaps),
        "reciprocal_games": len({s[0] for s in swaps}),
        "example_open_centers": open_example,
    }


if __name__ == "__main__":
    print(json.dumps(screen(Path(sys.argv[1])), indent=2))
