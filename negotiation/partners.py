"""Find public positions where a single unit can decide between two rivals."""

import json
import sys
from collections import Counter
from pathlib import Path

from .positions import contests
from .records import adjudicate, province


def options(phase):
    state = phase["state"]
    occupied = {
        province(u.split()[1]) for units in state["units"].values() for u in units
    }
    lines = set(contests(phase, min_units=1))
    for a, pivot, b, x, s, y in sorted(lines):
        target = province(x.split()[-1])
        if (
            a >= b
            or target in occupied
            or any(target in state["centers"].get(p, []) for p in (a, pivot, b))
        ):
            continue
        for t in sorted(
            {
                line[4]
                for line in lines
                if line[:4] == (b, pivot, a, y)
                and line[5] == x
                and line[4].split()[:2] == s.split()[:2]
            }
        ):
            yield a, pivot, b, x, s, y, t, target


def resolve(phase, line):
    a, pivot, b, x, s, y, t, target = line
    owners = []
    for order in (" ".join(s.split()[:2]) + " H", s, t):
        state = adjudicate(
            {"state": phase["state"], "orders": {a: [x], b: [y], pivot: [order]}}
        )
        if state is None:
            return None
        owner = next(
            (
                p
                for p, army in state.items()
                if any(province(u.split()[1]) == target for u in army)
            ),
            None,
        )
        owners.append(owner)
    if owners == [None, a, b]:
        return {
            "choice": pivot,
            "target": target,
            "rivals": [a, b],
            "moves": [x, y],
            "supports": [s, t],
            "occupants": owners,
        }


def screen(folder):
    files = sorted(folder.glob("game_*.json"))
    if len(files) != 40:
        raise ValueError("Expected the 40 redacted games")
    eligible = Counter()
    games = set()
    cases = []
    for path in files:
        for phase in json.loads(path.read_text())["phases"]:
            if not (phase["name"].startswith("F") and phase["name"].endswith("M")):
                continue
            active = sum(bool(us) for us in phase["state"]["units"].values())
            if active < 6:
                continue
            eligible[active] += 1
            for line in options(phase):
                result = resolve(phase, line)
                if result:
                    games.add(path.name)
                    cases.append(
                        {
                            "file": path.name,
                            "phase": phase["name"],
                            "active": active,
                            **result,
                        }
                    )
                    break
    return {
        "available": eligible,
        "by_active": Counter(r["active"] for r in cases),
        "six_power_games": len({r["file"] for r in cases if r["active"] == 6}),
        "by_target_first_valid": Counter(r["target"] for r in cases),
        "unique_first_tactics": len(
            {
                (
                    r["choice"],
                    tuple(r["rivals"]),
                    tuple(r["moves"]),
                    tuple(r["supports"]),
                )
                for r in cases
            }
        ),
        "after_first_year": sum(r["phase"] != "F1901M" for r in cases),
        "first_six": next((r for r in cases if r["active"] == 6), None),
        "forks": len(cases),
        "games": len(games),
        "example": cases[0] if cases else None,
    }


if __name__ == "__main__":
    print(json.dumps(screen(Path(sys.argv[1])), indent=2))
