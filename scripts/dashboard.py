"""Compact cost ledger and design artifacts for the offline dashboard."""

import json

from coordination.experiment import cost
from negotiation.election import examples as election_examples
from replication.designs import ARMS, PROMPTS, RULES


def extras(root):
    def read(path):
        return json.loads((root / path).read_text())

    runs = read("routes/costs.json")["runs"]
    totals = [
        [
            "Maps, plans and codes",
            sum(x["calls"] for x in runs.values()),
            sum(x["usd"] for x in runs.values()),
        ]
    ]
    for name, label in [
        ("pilot", "Recipes and first pilot"),
        ("calls", "Offers and leads"),
    ]:
        calls = [
            json.loads(l)
            for l in (root / f"runs/coordination/{name}.jsonl").read_text().splitlines()
        ]
        totals.append([label, len(calls), sum(map(cost, calls))])
    outcomes = read("runs/design/results.json")
    drafts = []
    for folder, title in [
        ("", "Initial · 1 min"),
        ("extended", "Extended · 30 min"),
        ("long", "Long output · 30 min"),
    ]:
        calls = []
        for path in sorted((root / "runs/design" / folder).glob("*-*.json")):
            r = read(path)
            name = "_".join(filter(None, [folder, path.stem.replace("-", "_")]))
            result = outcomes[name]
            calls.append(cost(r))
            drafts.append(
                [
                    title,
                    r["model"],
                    path.stem.split("-")[1],
                    result.get("optimal"),
                    result.get("feasible"),
                    result.get("error"),
                    r["prompt"],
                    r["response"],
                    cost(r),
                ]
            )
        totals.append([title, len(calls), sum(calls)])
    probes = [read(p) for p in sorted((root / "runs/planning-probe").glob("*.json"))]
    totals.append(["Planning replays", len(probes), sum(r["usd"] for r in probes)])
    rv = read("rendezvous/pilot/results.json")
    totals.append(["Dispatch · K3 preparation", rv["calls"], rv["usd"]])
    live = read("rendezvous/live-pilot/summary.json")
    totals.append(["Live dispatch · optional tools", live["calls"], live["usd"]])
    city = read("rescue/city/summary.json")
    for mode, (count, usd) in city["ledger"].items():
        totals.append(["Rescue · " + mode.replace("_", " "), count, usd])
    return {
        "latest": replication(root, totals),
        "totals": totals,
        "drafts": drafts,
        "probes": probes,
    }


def replication(root, totals):
    directory = root / "runs"

    def read(folder, n):
        return json.loads((directory / folder / (n + ".json")).read_text())

    def logs(folder, n):
        return {
            r["key"]: [r["prompt"], r["response"], r["provider_text"]]
            for r in map(
                json.loads,
                (directory / folder / (n + ".jsonl")).read_text().splitlines(),
            )
        }

    studies = []
    for folder, title in [("k3", "First"), ("repeat", "Repeat")]:
        run = read(folder, "results")
        for part, (n, costs) in run["costs"].items():
            totals.append([title + " · " + part, n, costs])
        run["code"] = logs(folder, "programs")
        for key, (text, _, _) in run["code"].items():
            task, arm, _ = key.split("/")
            assert text == PROMPTS[task] + " " + ARMS[arm] + RULES
        run["plans"] = logs(folder, "plans")
        run["fits"] = list(read(folder, "fits"))
        run["full"] = {
            k.split("/")[0]: v for k, v in logs(folder, "fixed").items() if "/all/" in k
        }
        studies.append(run)
    return {
        "studies": studies,
        "comparison": json.loads((directory / "comparison.json").read_text()),
        "elections": election_examples(),
        "workshop": json.loads((root / "negotiation/lab/turns.json").read_text()),
        "munich": json.loads((root / "negotiation/munich/game.json").read_text()),
        "proposal": json.loads((root / "negotiation/pilot.json").read_text()),
        "dispatch": json.loads((root / "rendezvous/pilot/results.json").read_text()),
        "city": json.loads((root / "rescue/city/summary.json").read_text()),
        "handoff": json.loads((root / "rescue/city/handoff_results.json").read_text()),
        "radio": [
            json.loads(s)
            for s in (root / "rescue/deliveries.jsonl").read_text().splitlines()
        ],
        "plan": read("build", "plan"),
        "checks": read("build", "controls"),
        "instructions": list(ARMS.values()),
        "teams": read("repeat", "teams"),
        "sources": read("repeat", "sources"),
        "byWave": read("repeat", "comparison"),
        "teamPlans": logs("repeat", "teamplans"),
        "bids": logs("repeat", "bid"),
        "repairs": logs("k3", "repairs"),
    }
