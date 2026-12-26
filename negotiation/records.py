"""Collect pre-order features from Meta's local, redacted CICERO release."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from diplomacy import Game


def province(name):
    return name.split("/")[0]


def supports(orders, locations):
    return [o for o in orders if " S " in o and province(o.split()[4]) in locations]


def adjudicate(phase, drop=None):
    game = Game()
    game.set_state(phase["state"])
    for power, orders in phase["orders"].items():
        fresh = [" ".join(o.split()[:2]) + " H" if o == drop else o for o in orders]
        game.set_orders(power, fresh, expand=False)
    if game.error:
        return None
    game.process()
    return {
        p: sorted(u for u in units if not u.startswith("*"))
        for p, units in game.get_state()["units"].items()
    }


def extract(path, stats):
    _, game_id, focus, allowed = path.stem.split("_")
    phases = json.loads(path.read_text())["phases"]
    previous = Counter()
    number = 0
    game = Game()
    for i, phase in enumerate(phases):
        if not phase["name"].endswith("M"):
            continue
        number += 1
        units = phase["state"]["units"]
        if not units[focus]:
            continue
        game.set_state(phase["state"])
        legal = game.get_all_possible_orders()
        locs = {p: {province(u.split()[1]) for u in us} for p, us in units.items()}
        for power in units:
            if power == focus or power[0] not in allowed or not units[power]:
                continue
            offers = {
                o
                for u in units[power]
                for o in legal[u.split()[1]]
                if o.startswith(u + " S ")
            }
            possible = supports(offers, locs[focus])
            orders = phase["orders"]
            support = supports(orders.get(power, []), locs[focus])
            if not possible:
                stats["outside_legal"] += len(support)
                continue
            if not orders.get(power):
                stats["missing_orders"] += 1
                continue
            messages = [
                m
                for m in phase["messages"]
                if {m["sender"], m["recipient"]} == {power, focus}
            ]

            def chat(sender, messages=messages):
                texts = [
                    m["message"].lower() for m in messages if m["sender"] == sender
                ]
                return [
                    len(texts),
                    sum(len(t.split()) for t in texts),
                    int(any(re.search(r"\bsupport\w*\b", t) for t in texts)),
                ]

            public = [
                number,
                int(phase["name"][0] == "F"),
                len(units[power]),
                len(units[focus]),
                len(possible),
                len({o.split()[1] for o in possible}),
                previous[power, focus],
                previous[focus, power],
            ]
            sent, received = chat(focus), chat(power)
            yield [int(game_id), public, sent, received, int(bool(support))]
            if not support or i + 1 >= len(phases):
                continue
            actual = adjudicate(phase)
            reference = {
                p: sorted(u for u in us if not u.startswith("*"))
                for p, us in phases[i + 1]["state"]["units"].items()
            }
            # Only compare positions that can be verified before any retreats or builds.
            if actual is None or actual != reference:
                stats["unverified"] += 1
                continue
            stats["verified"] += 1
            if any(adjudicate(phase, o)[focus] != actual[focus] for o in support):
                stats["changes_focus_units"] += 1
        for a in units:
            for b in units:
                previous[a, b] += len(supports(phase["orders"].get(a, []), locs[b]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("games", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    files = sorted(args.games.glob("game_*.json"))
    if len(files) != 40:
        raise ValueError("Expected 40 CICERO JSON games")
    stats = Counter()
    rows = [r for f in files for r in extract(f, stats)]
    print(len(rows), sum(r[-1] for r in rows), stats)
    args.output.write_text(json.dumps({"rows": rows, "stats": stats}))
