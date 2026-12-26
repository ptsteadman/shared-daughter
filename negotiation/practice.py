"""Private local training records. Never include the six reserved games or senders' other mail."""

import json
import random
from pathlib import Path

from diplomacy import Game

from .pilot import REHEARSAL, STARTS
from .records import province, supports

EXCLUDE = {*STARTS, REHEARSAL[0], "433761"}


def partitions(folder):
    paths = sorted(
        p
        for p in Path(folder).glob("game_*.json")
        if p.stem.split("_")[1] not in EXCLUDE
    )
    if len(paths) != 34 or len({p.stem.split("_")[1] for p in paths}) != 34:
        raise ValueError("Need 34 distinct practice games")
    return {"train": paths[:24], "dev": paths[24:29], "audit": paths[29:]}


def records(path):
    _, _, focus, allowed = path.stem.split("_")
    g = Game()
    for phase in json.loads(path.read_text())["phases"]:
        if not phase["name"].endswith("M"):
            continue
        state = phase["state"]
        units = state["units"]
        if not units[focus]:
            continue
        g.set_state(state)
        all_orders = g.get_all_possible_orders()
        legal = {
            p: sorted(
                {
                    o
                    for unit in us
                    for o in all_orders[unit.split()[1]]
                    if o.startswith(unit + " ")
                }
            )
            for p, us in units.items()
        }
        for peer in sorted(units):
            if peer == focus or peer[0] not in allowed or not units[peer]:
                continue
            if not phase["orders"].get(peer) or not phase["orders"].get(focus):
                continue
            mail = [
                [0, m["sender"], m["recipient"], m["message"]]
                for m in phase["messages"]
                if {m["sender"], m["recipient"]} == {peer, focus}
            ]
            for me, other in [(focus, peer), (peer, focus)]:
                mine = {province(u.split()[1]) for u in units[me]}
                possible = supports(legal[other], mine)
                issued = phase["orders"][other]
                row = {
                    "phase": phase["name"],
                    "units": units,
                    "centers": state["centers"],
                    "country": me,
                    "other": other,
                    "mail": mail,
                    "possible": possible,
                    "legal": legal[other],
                }
                yield {
                    "view": row,
                    "orders": issued,
                    "own_orders": phase["orders"][me],
                    "supported": bool(supports(issued, mine)),
                }


def dataset(folder):
    return {
        name: [row for path in paths for row in records(path)]
        for name, paths in partitions(folder).items()
    }


def stats(rows):
    eligible = [r for r in rows if r["view"]["possible"]]
    return {
        "rows": len(rows),
        "with_mail": sum(bool(r["view"]["mail"]) for r in rows),
        "eligible": len(eligible),
        "positive": sum(r["supported"] for r in eligible),
    }


def direct(v):
    g = Game()
    for m in v["possible"]:
        f = m.split()
        if (
            len(f) == 7
            and f[-1] in g.map.scs
            and f[-1] not in v["centers"][v["other"]]
            and f[-1] not in v["centers"][v["country"]]
            and g.map.abuts(f[3], f[4], "-", f[6])
        ):
            return m


def scenarios(rows, count=6):
    """Choose practice views by legal opportunities only. No outcomes or archive mail."""
    pool = []
    used = set()

    for row in random.Random(309).sample(rows, len(rows)):
        v = row["view"]
        if not v["possible"] or len(v["units"][v["other"]]) > 5:
            continue
        move = direct(v)
        if not move or move.split()[-1] in used:
            continue
        used.add(move.split()[-1])
        pool.append({**v, "mail": []})
        if len(pool) == count:
            break
    return pool
