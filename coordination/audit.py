"""Check all logged trials and summarize outcomes, without AWS or NumPy."""

import json
from itertools import product

from .experiment import DIR, FORMAT, MODELS, N, cost, parse
from .tasks import TASKS, game, lead_prompt, prompt


def load(name):
    return [json.loads(s) for s in (DIR / name).read_text().splitlines()]


def audit():
    pilot = load("pilot.jsonl")
    bids = load("calls.jsonl")
    records = {r["key"]: r for r in bids}
    assert len(records) == len(bids) == len(TASKS) * len(MODELS) * N * 6
    print(
        "pilot calls, new calls, USD across both",
        len(pilot),
        len(bids),
        round(sum(map(cost, pilot + bids)), 8),
    )
    scores = json.loads((DIR / "scores.json").read_text())
    for m, t in product(MODELS, TASKS):
        print(m, t)
        arms = {
            k.split("/")[-1]: a for k, a in scores.items() if k.startswith(f"{m}/{t}/")
        }
        for arm, rows in arms.items():
            assert len(rows) == N
            for i, x in enumerate(rows):
                g = game(t, 70000 + i)
                w = i // 2 % 2
                tips = arms["auto"][i]["offers"]
                assert x["case"] == i and x["tips"] == tips
                if arm.startswith("lead-"):
                    assert x["offers"][w] == arms[arm[5:]][i]["offers"][w]
                if arm not in ("auto", "public"):
                    for k in (0, 1):
                        lead = arm.startswith("lead-") and k != w
                        a = arm if lead else arm.removeprefix("lead-")
                        rec = records[f"{m}/{t}/{i}/{a}/{k}"]
                        hint = tips[k] if arm.endswith("shared") else None
                        expected = (
                            lead_prompt(g, k, hint, x["offers"][w])
                            if lead
                            else prompt(g, k, hint)
                        )
                        assert rec["prompt"] == expected and rec["format"] == FORMAT
                        assert rec["model"] == MODELS[m] and rec["cap"] == 256
                        assert (
                            parse(rec["response"], len(g.options[k])) == x["offers"][k]
                        )
                legal = {
                    (a, b): g.costs[0][a] + g.costs[1][b]
                    for a, row in enumerate(g.compatible)
                    for b, ok in enumerate(row)
                    if ok
                }
                val = min(
                    (legal[p] for p in product(*x["offers"]) if p in legal),
                    default=None,
                )
                assert x["actual"] == val and x["optimal"] == min(legal.values())
                assert x["solved"] == (val == min(legal.values()))
                assert x["invalid"] == (not all(x["offers"]))
            print(
                arm,
                "optimal",
                sum(x["solved"] for x in rows),
                "feasible",
                sum(x["actual"] is not None for x in rows),
                "invalid",
                sum(x["invalid"] for x in rows),
            )
        for a, b in [
            ("plain", "shared"),
            ("lead-plain", "lead-shared"),
            ("plain", "lead-plain"),
            ("shared", "lead-shared"),
        ]:
            pairs = list(zip(arms[a], arms[b]))
            print(
                a,
                "to",
                b,
                "gained/lost",
                sum(y["solved"] and not x["solved"] for x, y in pairs),
                sum(x["solved"] and not y["solved"] for x, y in pairs),
            )
        if t == "jobs":
            for a in ("plain", "shared"):
                hits = 0
                for i, x in enumerate(arms[a]):
                    worker = x["offers"][i // 2 % 2]
                    hits += game(t, 70000 + i).best([worker, worker])[0] == x["optimal"]
                print(a, "echo worker optimal", hits)


if __name__ == "__main__":
    audit()
