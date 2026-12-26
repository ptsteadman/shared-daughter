"""Extract compact score series, then verify against the published logs without inference."""

import argparse
import json
import math
import re
from collections import defaultdict
from pathlib import Path

from .codec import Protocol, unpack

ROOT = Path(__file__).resolve().parent
RUNS = {
    "idle": "cityidle",
    "muted": "cityquiet",
    "full": "cityfull",
    "neutral": "liveneutral",
    "suggested": "livesuggested",
}
ARMS = ("neutral", "suggested")
TIMES = (5, 60, 115, 160)


def rows(key):
    return [json.loads(s) for s in (ROOT / (key + ".jsonl")).read_text().splitlines()]


def extract(folder):
    scores = {}
    world = defaultdict(dict)
    actions = []
    for line in (folder / "logs/kernel-out.log").read_text().splitlines():
        fields = line.split()
        if line.startswith("CITY "):
            scores[int(fields[1])] = float(fields[2])
        if line.startswith("CIV "):
            t, c, h, d, b, p, *_ = map(int, fields[1:])
            world[t][c] = (h, d, b, p)
    for line in (folder / "agents").read_text(errors="replace").splitlines():
        if line.startswith(("DECISION ", "FOCUS ", "SEARCH ", "FALLBACK ")):
            actions.append(line)
    stats = []
    for t in sorted(scores):
        if len(world[t]) != 100:
            break
        assert t == len(stats) + 1
        alive = sum(r[0] > 0 for r in world[t].values())
        hp = sum(r[0] for r in world[t].values())
        refuge = sum(
            r[3] in (44678, 38218) and r[0] > 0 and world[5][c][1] > 0
            for c, r in world[t].items()
        )
        stats.append([t, scores[t], alive, hp, refuge])
    return {"stats": stats, "actions": actions}


def audit(arm, actions):
    entries = rows(arm + "-audit")
    calls = {r["job"]["key"]: r["answer"].strip() for r in rows(arm) if "answer" in r}
    bykey = {(int(e["step"]), e["slot"], e["phase"]): e for e in entries}
    assert len(entries) == len(bykey)
    counts = defaultdict(int)
    ids = sorted(
        {int(a.split()[1].split("-")[1]) for a in actions if a.startswith("DECISION ")}
    )
    decisions = {
        a.split()[1]: list(map(int, a.split()[2:]))
        for a in actions
        if a.startswith("DECISION ")
    }
    assert len(ids) == 12
    codec = Protocol()
    for t in TIMES:
        if not all(f"{arm}/{t}/{i}/choice" in calls for i in range(12)):
            break
        packets = {}
        for i in range(12):
            p = calls[f"{arm}/{t}/{i}/packet"]
            packets[i] = p if re.fullmatch("[ -~]{1,5}", p) else ""
        assert sum(map(len, packets.values())) <= 64
        for i in range(12):
            p = packets[i]
            m = bykey[t, i, "packet"]
            r = bykey[t, i, "choice"]
            assert m["menu"] == r["menu"] and not m["inbox"]
            assert r["inbox"] == {str(k): v for k, v in packets.items() if k != i and v}
            menu = m["menu"]
            sites = {x["site"] for x in menu}
            counts["menus"] += 1
            counts["civilian"] += any("HP" in x for x in menu)
            counts["overlap"] += any(
                sites.intersection(x["site"] for x in bykey[t, j, "packet"]["menu"])
                for j in range(12)
                if j != i
            )
            counts["deliveries"] += len(r["inbox"])
            counts["peer_in_menu"] += any(
                u and u[1] in sites
                for u in (unpack(arm, msg) for msg in r["inbox"].values())
            )
            counts["bytes"] += len(p)
            counts["sent"] += bool(p)
            counts["packet_match"] += p == m["helper"]
            counts["packet_diff"] += m["helper"] != m["ablated"]
            counts["choice_diff"] += r["helper"] != r["ablated"]
            u = unpack(arm, p)
            if u:
                counts["decoded"] += 1
                counts["in_menu"] += u[1] in sites
                assert codec.decode(codec.encode(*u)) == u
            c = calls[f"{arm}/{t}/{i}/choice"]
            counts["choice_match"] += c == r["helper"]
            ok = c.isdecimal() and int(c) < len(menu)
            counts["valid"] += ok
            d = decisions.get(f"{t}-{ids[i]}")
            if d:
                index, target = d
                assert index == (int(c) if ok else 0)
                counts["applied"] += 1
                if "HP" not in menu[index]:
                    assert menu[index]["site"] == target
                counts["requested"] += any(
                    a.startswith(("SEARCH ", "FOCUS "))
                    and t <= int(a.split()[1]) < next((s for s in TIMES if s > t), 201)
                    and a.split()[2:] == [str(ids[i]), str(target)]
                    for a in actions
                )
    return dict(counts)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--extract", type=Path)
    args = parser.parse_args()
    path = ROOT / "trajectories.json"
    if args.extract:
        trajectories = {key: extract(args.extract / name) for key, name in RUNS.items()}
        path.write_text(json.dumps(trajectories, separators=(",", ":")) + "\n")
    ts = json.loads(path.read_text())
    horizon = min(len(x["stats"]) for x in ts.values())
    out = {"horizon": horizon, "runs": {}, "radio": {}, "ledger": {}}
    for arm, data in ts.items():
        for t, score, alive, hp, refuge in data["stats"]:
            assert math.isclose(
                score, alive * math.exp(-5 * (1 - hp / 1e6)), abs_tol=1e-7
            )
        out["runs"][arm] = data["stats"][horizon - 1]
        if arm in ARMS:
            out["radio"][arm] = audit(arm, data["actions"])
    for key in ("calibration", "discarded_setup", "prep", *ARMS):
        records = rows(key)
        paid = [r for r in records if "answer" in r]
        assert len(records) == 2 * len(paid)
        out["ledger"][key] = [len(paid), round(sum(r["usd"] for r in paid), 9)]
    out["calls"] = sum(v[0] for v in out["ledger"].values())
    out["usd"] = round(sum(v[1] for v in out["ledger"].values()), 9)
    print(out)
    (ROOT / "summary.json").write_text(json.dumps(out, indent=2) + "\n")


if __name__ == "__main__":
    main()
