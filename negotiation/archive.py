"""Index private-message movement phases for offline experiments. Keep the index local."""

import argparse
import hashlib
import json
import sqlite3
import zlib
from collections import Counter
from contextlib import closing
from pathlib import Path
from zipfile import ZipFile

from .history import positions

MEMBER = "standard_press_with_msgs.jsonl"
POWERS = frozenset(
    ["AUSTRIA", "ENGLAND", "FRANCE", "GERMANY", "ITALY", "RUSSIA", "TURKEY"]
)


def opening(boards):
    # Exclude repeated trajectories, even if a release changed the game ID or mail.
    key = [
        sorted((p, sorted(units)) for p, units in b.items() if units)
        for b in boards[:4]
    ]
    return hashlib.sha256(json.dumps(key).encode()).hexdigest()


def known(games, acl):
    paths = list(games.glob("game_*.json"))
    if len(paths) != 40:
        raise ValueError("Expected 40 CICERO games")
    blocked = set()
    for path in paths:
        phases = json.loads(path.read_bytes())["phases"]
        blocked.add(
            opening([p["state"]["units"] for p in phases if p["name"].endswith("M")])
        )
    for n in range(1, 13):
        blocked.add(opening([u for _, _, u, _, _ in positions(acl, n)]))
    return blocked


def compact(game):
    phases = []
    for p in game["phases"]:
        if not p["name"].endswith("M"):
            continue
        state = p["state"]
        mail = [
            [0, m["sender"], m["recipient"], m["message"]]
            for m in sorted(p["messages"], key=lambda x: x["time_sent"])
            if m["sender"] in POWERS
            and m["recipient"] in POWERS
            and m["sender"] != m["recipient"]
            and m["phase"] == p["name"]
            and m["message"].strip()
        ]
        phases.append(
            {
                "name": p["name"],
                "units": state["units"],
                "centers": state["centers"],
                "orders": p["orders"],
                "mail": mail,
            }
        )
    return phases


def index(lines, db, blocked, *, source="dipnet"):
    stats = Counter()
    ids = set()
    keys = set()
    db.execute("CREATE TABLE games (opening TEXT PRIMARY KEY, phases BLOB NOT NULL)")
    for line in lines:
        game = json.loads(line)
        stats["records"] += 1
        if game["map"] != "standard":
            stats["other_map"] += 1
            continue
        phases = compact(game)
        n = sum(len(p["mail"]) for p in phases)
        if not n:
            stats["no_bilateral_movement_mail"] += 1
            continue
        if len(phases) < 4 or [p["name"] for p in phases[:4]] != [
            "S1901M",
            "F1901M",
            "S1902M",
            "F1902M",
        ]:
            stats["missing_opening"] += 1
            continue
        key = opening([p["units"] for p in phases])
        if key in blocked:
            stats["older_archive_overlap"] += 1
            continue
        if game["id"] in ids or key in keys:
            stats["repeat"] += 1
            continue
        ids.add(game["id"])
        keys.add(key)
        db.execute(
            "INSERT INTO games VALUES (?,?)",
            (key, zlib.compress(json.dumps(phases, separators=(",", ":")).encode(), 1)),
        )
        stats["retained"] += 1
        stats["bilateral_letters"] += n
        stats["movement_phases"] += len(phases)
    db.execute("CREATE TABLE provenance (source TEXT NOT NULL)")
    db.execute("INSERT INTO provenance VALUES (?)", (source,))
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("games", type=Path)
    parser.add_argument("acl", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    blocked = known(args.games, args.acl)
    args.output.touch(mode=0o600, exist_ok=False)
    with (
        ZipFile(args.archive) as z,
        z.open(MEMBER) as lines,
        closing(sqlite3.connect(args.output)) as db,
        db,
    ):
        stats = index(lines, db, blocked)
        stats["original_openings"] = len(blocked)
        stats["member_crc"] = z.getinfo(MEMBER).CRC
        print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
