"""Cross-check the published counts, prompt isolation and session uncertainty offline."""

import json
from pathlib import Path

import numpy as np
from ambiguity import answer, normalized
from prep import eligible

from .calls import price, read
from .score import connect


def main():
    rng = np.random.default_rng(21)
    training = {}
    for x in eligible("train"):
        for k in (0, 1):
            training.setdefault(normalized(x, k), set()).add(answer(x, k))
    test = eligible("test")[264:]
    assert len(test) == 349
    for k in (0, 1):
        matches = [len(training.get(normalized(x, k), ())) for x in test]
        print(
            "Scout",
            k + 1,
            "reused",
            sum(bool(n) for n in matches),
            "conflicting",
            sum(n > 1 for n in matches),
        )
    assert (
        sum(all(g[connect(x, g)] in x["support"] for g in x["groups"]) for x in test)
        == 181
    )
    studies = []
    for folder in ("k3", "repeat"):
        d = Path("runs", folder)
        result = json.loads((d / "results.json").read_text())
        studies.append(result)
        for path in d.glob("*.jsonl"):
            logs = read(path)
            assert (
                len({r["key"] for r in logs})
                == len(logs)
                == result["costs"][path.stem][0]
            )
            for r in logs:
                assert price(r["model"], *r["tokens"]) == r["usd"]
            assert (
                abs(sum(r["usd"] for r in logs) - result["costs"][path.stem][1]) < 1e-6
            )
        assert len(result["programs"]) == 36
        for r in result["programs"]:
            for variant in ["true", "shuffled"]:
                raw = json.loads(
                    (d / "outputs" / (r["name"] + "_" + variant + ".json")).read_text()
                )
                if "error" in raw:
                    assert raw["error"] == r[variant]["error"]
                else:
                    assert len(raw["wins"]) == (613 if r["task"] == "maps" else 1000)
                    assert (
                        sum(raw["wins"][264 if r["task"] == "maps" else 0 :])
                        == r[variant]["correct"]
                    )
        print(
            folder,
            "calls and estimate",
            [sum(v[i] for v in result["costs"].values()) for i in range(2)],
        )
    for task, n in [("maps", 349), ("jobs", 1000)]:
        scores = {}
        for a in ("fixed", "free", "train"):
            sets = (
                np.array(
                    [
                        [
                            r["true"].get("correct", 0)
                            for r in s["programs"]
                            if r["arm"] == a and r["task"] == task
                        ]
                        for s in studies
                    ]
                )
                / n
            )
            assert sets.shape == (2, 6)
            scores[a] = np.mean(
                [rng.choice(row, size=(20000, 6)).mean(1) for row in sets], 0
            )
            print(task, a, "mean", round(100 * sets.mean(), 2))
        for arm in ["free", "train"]:
            print(
                task,
                arm,
                "minus fixed, 95% within-run bootstrap (pp)",
                np.round(
                    100 * np.quantile(scores[arm] - scores["fixed"], [0.025, 0.975]), 2
                ),
            )
    directory = Path("runs/repeat")
    plans = json.loads((directory / "teams.json").read_text())
    trained = [(k, v) for k, v in plans.items() if v["config"]]
    assert len(trained) == 84
    assert len({p.read_bytes() for p in directory.glob("team-*.json")}) == 3
    for t in ["jobs", "paths"]:
        rows = [r for k, v in trained if k.startswith(t + "/") for r in v["rows"]]
        print(
            t,
            "advice copied",
            sum(
                set(a) == set(b)
                for r in rows
                for a, b in zip(r["auto"]["offers"], r["with"]["offers"])
            ),
            len(rows) * 2,
        )
        print(
            t,
            "optima among trained teams",
            {
                a: sum(r[a]["ok"] for r in rows)
                for a in ("with", "without", "rule", "auto")
            },
        )
    if (directory / "sources.json").exists():
        s = json.loads((directory / "sources.json").read_text())
        assert set(s["results"]) == {k for k, v in trained}
        assert sum(len(v) for v in s["results"].values()) == 672
        print("Matched recommendations", s["summary"])


if __name__ == "__main__":
    main()
