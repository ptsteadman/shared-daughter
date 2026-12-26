"""Offline design checks. No player calls or execution of submitted code."""

import argparse
import json
import random
from itertools import product
from pathlib import Path
from statistics import mean

from diplomacy import Game

from coordination.tasks import game
from nextstudy.worlds import binding, offer_view
from rendezvous.transfer import trial

from .partners import options, resolve
from .records import adjudicate, province, supports

# One position per source game. The shorter Munich archive is a rehearsal only.
STARTS = {
    "434119": "F1906M",
    "441488": "F1906M",
    "444400": "F1905M",
    "445034": "F1906M",
}
REHEARSAL = "447784", "F1908M"
CELLS = tuple(
    product(("neutral", "suggested"), ("individual", "paired"), ("memo", "access"))
)


def schedule(seed):
    """Shuffle the eight continuations while keeping seats fixed within a board."""
    rng = random.Random(seed)
    return {source: rng.sample(CELLS, len(CELLS)) for source in STARTS}


def effects(scores):
    """Input one complete board, one outcome. Keep natural units."""
    if set(scores) != set(CELLS):
        raise ValueError("Require all eight branches of one board")
    result = {}
    for goal in ("individual", "paired"):
        access = [
            scores[prep, goal, "access"] - scores[prep, goal, "memo"]
            for prep in ("neutral", "suggested")
        ]
        result[goal] = {
            "access": mean(access),
            "suggestion": scores["suggested", goal, "access"]
            - scores["neutral", goal, "access"],
        }
    result["access_difference"] = (
        result["paired"]["access"] - result["individual"]["access"]
    )
    return result


def budgets():
    # Archived rates per million tokens. No current price lookup or spending.
    assert (800000 * 3.30 + 80000 * 16.50) / 1e6 <= 4
    assert (50000 * 3.30 + 20000 * 16.50) / 1e6 <= 0.50
    caps = {
        "rehearsal": 2 * 4 + 4 * 0.50,
        "diplomacy": len(STARTS) * (4 * len(CELLS) + 4 * 0.50),
        "dispatch": 6,
        "paths": 6,
    }
    return {
        "caps": caps,
        "new": sum(caps.values()),
        "including_archived": round(31.60 + sum(caps.values()), 2),
    }


def intervention(phase):
    """Replace one actual cross-country support order at a time with a hold."""
    original = adjudicate(phase)
    if original is None:
        raise ValueError(phase["name"])
    total = changed = 0
    for receiver, units in phase["state"]["units"].items():
        places = {province(u.split()[1]) for u in units}
        for sender, orders in phase["orders"].items():
            if sender == receiver:
                continue
            for order in supports(orders, places):
                alternate = adjudicate(phase, order)
                if alternate is None:
                    raise ValueError(order)
                total += 1
                changed += alternate[receiver] != original[receiver]
    return total, changed


def normalized(values):
    return {
        country: sorted(x for x in items if not x.startswith("*"))
        for country, items in values.items()
        if any(not x.startswith("*") for x in items)
    }


def board(folder, source, start, turns=3):
    phases = json.loads(next(folder.glob(f"game_{source}_*.json")).read_text())[
        "phases"
    ]
    idx = next(i for i, p in enumerate(phases) if p["name"] == start)
    opening = phases[idx]
    assert sum(bool(us) for us in opening["state"]["units"].values()) == 6
    fork = next(r for line in options(opening) if (r := resolve(opening, line)))
    g = Game()
    g.set_state(opening["state"])
    count = total = changed = forced = 0
    for i in range(idx, len(phases) - 1):
        p = phases[i]
        before = g.get_state()
        orders = p["orders"]
        if p["name"].endswith("R"):
            # This engine auto-removes units with nowhere to retreat.
            cleaned = {}
            for power, values in orders.items():
                cleaned[power] = []
                for order in values:
                    if (
                        order.endswith(" D")
                        and order[:-2] not in before["retreats"][power]
                    ):
                        assert not p["state"]["retreats"][power][order[:-2]]
                        forced += 1
                    else:
                        cleaned[power].append(order)
            orders = cleaned
            if g.get_current_phase() != p["name"] and not any(orders.values()):
                continue
        assert g.get_current_phase() == p["name"]
        if p["name"].endswith("M"):
            n, k = intervention(p)
            total += n
            changed += k
            count += 1
        for power, values in orders.items():
            g.set_orders(power, values, expand=False)
        assert not g.error, g.error
        g.process()
        ref = phases[i + 1]
        if g.get_current_phase() != ref["name"] and ref["name"].endswith("R"):
            ref = phases[i + 2]
        assert g.get_current_phase() == ref["name"]
        for key in ("units", "centers"):
            assert normalized(g.get_state()[key]) == normalized(ref["state"][key]), (
                p["name"],
                key,
            )
        if count == turns and not g.get_current_phase().endswith("R"):
            break
    assert count == turns
    return {
        "source": source,
        "start": start,
        "site": fork["target"],
        "moves": count,
        "supports": total,
        "pivotal": changed,
        "automatic_disbands": forced,
    }


def paths():
    counts = {"collision": [0, 0, 0], "clear": [0, 0, 0]}
    for i in range(1000):
        g = game("paths", 6700000 + i)
        row = counts["collision" if binding(g) else "clear"]
        row[0] += 1
        for j in (0, 1):
            bids = []
            for side in (0, 1):
                view = offer_view(g, side)
                bids.append(
                    sorted(range(len(view)), key=lambda k: sum(view[k][: j + 1]))[:2]
                )
            row[j + 1] += g.best(bids)[0] == g.optimum()
    return counts


def check(folder):
    runs = [board(folder, name, start) for name, start in STARTS.items()]
    radio = [trial(i) for i in range(24, 28)]
    return {
        "rehearsal": board(folder, *REHEARSAL, turns=1),
        "games": runs,
        "paths_n_own_plus_partner": paths(),
        "dispatch_silent_radio": {
            name: [round(mean(row[j][k] for row in radio), 2) for k in (0, 1)]
            for j, name in enumerate(("fixed", "local", "other_city"))
        },
        "budget": budgets(),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("games", type=Path)
    parser.add_argument(
        "--isolation", action="store_true", help="Also test the macOS tool sandbox"
    )
    args = parser.parse_args()
    if args.isolation:
        import sys

        from diplomacy.engine import game as engine

        from nextstudy.source_check import check as probe

        protected = probe(
            engine.__file__,
            __file__,
            "negotiation/press.py",
            "coordination/tasks.py",
            next(args.games.glob("game_434119_*.json")),
        )
        print(f"{protected} protected files denied", file=sys.stderr)
    print(json.dumps(check(args.games), indent=2))
