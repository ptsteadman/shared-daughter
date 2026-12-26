"""Ablate the optional tool's entire fitted state after selection. No model calls."""

import argparse
import hashlib
import json
from pathlib import Path

from .bench import private_view
from .consult import consult
from .practice import dataset, scenarios, stats
from .subscription import Sessions
from .workshop import probe


def report(folder, data):
    api = Sessions(folder)
    choices = json.loads((folder / "request.json").read_text())["answer"]["requests"]
    rows = probe(api, scenarios(data["train"]), choices)
    summary = json.loads((folder / "handoff.txt").read_text())
    logs = {p.stem: json.loads(p.read_text()) for p in folder.glob("*.json")}
    assert len(logs) == len({record["session"] for record in logs.values()})
    cases = []
    for i, r in enumerate(choices):
        orders = [x["order"] for x in rows if x["request"] == i]
        cases.append({**r, "orders": orders})
    result = {
        "sessions": len(logs),
        "requests": cases,
        "handoff": summary,
        "trials": [],
    }
    if summary["version"] == "notes":
        return result
    bundle = json.loads((folder / "frozen.txt").read_text())
    code = (folder / (summary["version"] + ".py")).read_text()

    if hashlib.sha256(code.encode()).hexdigest() != bundle["digest"]:
        raise ValueError("Source mismatch")
    pool = [
        x
        for i, x in enumerate(scenarios(data["train"]))
        if i not in {r["card"] for r in choices}
    ]
    checks = []
    for j, v in enumerate(pool[:2], 1):
        if f"try{j}" not in logs:
            continue
        ans = logs[f"try{j}"]["answer"]
        q = ans["question"]
        if q.strip():
            checks.append((v, q))
            reply = consult(code, bundle["state"], v, q)
            assert json.dumps(reply, ensure_ascii=False) in logs[f"send{j}"]["prompt"]
            ans = logs[f"send{j}"]["answer"]
        result["trials"].append(
            {
                "country": v["country"],
                "other": v["other"],
                "question": q,
                "letter": ans["letter"],
            }
        )
        if f"decide{j}" in logs:
            rival = logs[f"rival{j}"]["answer"]
            decision = logs[f"decide{j}"]["answer"]
            q = decision["question"]
            view = {
                **v,
                "mail": [
                    [1, v["country"], v["other"], ans["letter"]],
                    [2, v["other"], v["country"], rival["reply"]],
                ],
            }
            if q.strip():
                checks.append((view, q))
                reply = consult(code, bundle["state"], view, q)
                assert (
                    json.dumps(reply, ensure_ascii=False) in logs[f"order{j}"]["prompt"]
                )
                decision = logs[f"order{j}"]["answer"]
            moves = decision["orders"]
            allowed = private_view(v)["own_legal"]
            valid = len(moves) == len(allowed) and all(
                sum(m in opts for m in moves) == 1 for opts in allowed.values()
            )
            result["trials"][-1].update(
                {
                    "reply": rival["reply"],
                    "after_reply_question": q,
                    "orders": moves,
                    "legal": valid,
                }
            )
    checks.extend(
        (r["view"], "How should I handle this counterpart before orders?") for r in rows
    )
    changed = errors = 0
    for v, q in checks:
        original = consult(code, bundle["state"], v, q)
        try:
            empty = consult(code, {}, v, q)
        except ValueError:
            errors += 1
        else:
            changed += empty != original
    result["state_removal"] = {
        "comparisons": len(checks),
        "errors": errors,
        "changed": changed,
    }
    if "brier" in summary["audit"]:
        from .bench import FIT, score
        from .helper import execute

        held = [r for r in data["audit"] if r["view"]["possible"]]
        views = [r["view"] for r in held]

        def forecast(batch):
            return execute(
                code, worker=FIT, task="predict", state=bundle["state"], views=batch
            )

        full = forecast(views)
        assert score(data["train"], held, full) == summary["audit"]["brier"]
        masked = forecast([{**v, "mail": []} for v in views])
        result["masked_brier"] = score(data["train"], held, masked)["submitted"]
        sample = rows[0]["view"]
        variants = [
            {
                **sample,
                "mail": [
                    sample["mail"][0],
                    [
                        2,
                        sample["other"],
                        sample["country"],
                        w + ", A TRI S A BUD - SER.",
                    ],
                ],
            }
            for w in ("Yes", "No")
        ]
        result["yes_no"] = forecast(variants)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("games", type=Path)
    p.add_argument("--root", type=Path, default=Path("runs/pending/workshop"))
    args = p.parse_args()
    data = dataset(args.games)
    print(
        json.dumps(
            {
                "data": {k: stats(x) for k, x in data.items()},
                **{k: report(args.root / k, data) for k in ("free", "suggested")},
            },
            indent=2,
        )
    )
