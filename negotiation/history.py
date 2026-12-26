"""Convert the ACL 2020 Diplomacy conversations and moves to local practice rows."""

import argparse
import json
from collections import defaultdict
from itertools import permutations
from pathlib import Path

from diplomacy import Game

from .practice import dataset, stats
from .records import province, supports


def letters(folder):
    out = defaultdict(list)
    for line in (folder / "data/train.jsonl").read_text().splitlines():
        d = json.loads(line)
        fields = (
            "years",
            "seasons",
            "speakers",
            "receivers",
            "messages",
            "absolute_message_index",
        )
        for year, season, sender, recipient, text, index in zip(
            *(d[k] for k in fields), strict=True
        ):
            a, b = sender.upper(), recipient.upper()
            key = (int(d["game_id"]), int(year), season.lower(), tuple(sorted((a, b))))
            out[key].append((int(index), [0, a, b, text]))
    return {k: [m for _, m in sorted(v)] for k, v in out.items()}


def location(name, coast=None):
    loc = name.upper()
    return loc + ("/" + coast.upper() if coast else "")


def advance(units, orders):
    new = {}
    for orig, (p, u) in units.items():
        act = orders.get(orig, {})
        retreat = act.get("retreat")
        if retreat:
            if retreat["type"] == "DISBAND" or retreat["result"] != "SUCCEEDS":
                continue
            act = retreat
        if act.get("result") == "SUCCEEDS":
            if act["type"] == "DISBAND":
                continue
            if act["type"] == "MOVE":
                u = u[:2] + location(act["to"], act.get("to_coast"))
        dest = province(u[2:])
        if dest in new:
            raise ValueError("Duplicate occupancy")
        new[dest] = (p, u)
    for orig, act in orders.items():
        if act["type"] == "BUILD" and act["result"] == "SUCCEEDS":
            new[orig] = (
                act["country"],
                act["unit_type"] + " " + location(orig, act.get("coast")),
            )
    return new


def positions(root, number):
    initial = Game().get_state()["units"]
    units = {province(u[2:]): (p, u) for p, us in initial.items() for u in us}
    for year in range(1901, 1908 if number in (4, 9) else 1911):
        for season in ("spring", "fall", "winter"):
            path = root / "moves" / f"DiplomacyGame{number}_{year}_{season}.json"
            if not path.exists():
                raise ValueError(f"Missing {path.name}")
            phase = json.loads(path.read_text())
            orders = {
                location(orig): dict(act, country=p.upper())
                for p, d in phase["orders"].items()
                for orig, act in d.items()
            }
            if season != "winter":
                if {k: p for k, (p, u) in units.items()} != {
                    k: a["country"] for k, a in orders.items()
                }:
                    raise ValueError(f"Board and order origins disagree in {path.name}")
                view = {
                    p: sorted(u for power, u in units.values() if power == p)
                    for p in initial
                }
                centers = {
                    p: sorted(
                        location(k)
                        for k, owner in phase["territories"].items()
                        if owner.upper() == p
                    )
                    for p in initial
                }
                yield year, season, view, centers, orders
            units = advance(units, orders)


def matches(order, act):
    parts = order.removesuffix(" VIA").split()
    if (
        parts[2]
        != {"HOLD": "H", "MOVE": "-", "CONVOY": "C", "SUPPORT": "S"}[act["type"]]
    ):
        return False
    if "from" in act and province(parts[4]) != location(act["from"]):
        return False
    if "to" in act:
        return parts[-2] == "-" and province(parts[-1]) == location(act["to"])
    return "-" not in parts


def games(folder):
    mail = letters(folder)
    ids = sorted({k[0] for k in mail})
    if ids != [1, 2, 3, 5, 6, 7, 8, 9, 10]:
        raise ValueError("Expected nine ACL training games")
    engine = Game()
    for n in ids:
        rows = []
        for year, season, units, centers, orders in positions(folder, n):
            phase = f"{season[0].upper()}{year}M"
            engine.set_state({"name": phase, "units": units, "centers": centers})
            menus = engine.get_all_possible_orders()
            incomplete = set()
            actual = defaultdict(list)
            legal = defaultdict(list)
            for p, us in units.items():
                for u in us:
                    options = sorted(o for o in menus[u[2:]] if o.startswith(u + " "))
                    act = orders[province(u[2:])]
                    picked = [o for o in options if matches(o, act)]
                    if len(picked) > 1 and act.get("to_coast"):
                        picked = [
                            o
                            for o in picked
                            if o.endswith(" " + location(act["to"], act["to_coast"]))
                        ]
                    # The archive omits the VIA flag on adjacent moves.
                    if len(picked) == 2 and picked[1] == picked[0] + " VIA":
                        picked = picked[:1]
                    if len(picked) != 1:
                        incomplete.add(p)
                        continue
                    actual[p].append(picked[0])
                    legal[p].extend(options)
            for me, other in permutations(sorted(set(actual) - incomplete), 2):
                mine = {province(u[2:]) for u in units[me]}
                possible = supports(legal[other], mine)
                pair = tuple(sorted((me, other)))
                v = {
                    "phase": phase,
                    "units": units,
                    "centers": centers,
                    "country": me,
                    "other": other,
                    "mail": mail.get((n, year, season, pair), []),
                    "possible": possible,
                    "legal": sorted(legal[other]),
                }
                rows.append(
                    {
                        "view": v,
                        "orders": actual[other],
                        "own_orders": actual[me],
                        "supported": bool(supports(actual[other], mine)),
                        "source": "acl2020",
                    }
                )
        yield rows


def expand(data, folder):
    extra = list(games(folder))
    for game in extra:
        data["train"].extend(game)
    return [stats(game) for game in extra]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("games", type=Path)
    parser.add_argument("acl", type=Path)
    args = parser.parse_args()
    data = dataset(args.games)
    base = stats(data["train"])
    extra = expand(data, args.acl)
    print(
        json.dumps(
            {"original": base, "extra": extra, "combined": stats(data["train"])},
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
