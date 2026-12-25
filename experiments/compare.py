"""Rebuild comparable stages from recorded preparation trials. No inference calls."""

import json
from dataclasses import dataclass
from pathlib import Path

from prep import condition, heldout
from run import pick, route

from .metrics import interval
from .preparation import ARMS, BID_HINTS


def read(path):
    return json.loads(Path(path).read_text())


def logs(path, key="key"):
    rows = [json.loads(s) for s in Path(path).read_text().splitlines()]
    out = {r[key]: r for r in rows}
    assert len(out) == len(rows)
    return out


@dataclass(frozen=True)
class Result:
    pair: int
    arm: str
    committed: bool
    fit: bool
    cases: tuple
    wins: int
    matches: int
    tips: int
    withheld: int | None = None
    hidden_matches: int | None = None

    proposed: bool | None = None

    def __post_init__(self):
        assert self.arm in ARMS and (not self.fit or self.committed)
        assert 0 <= self.matches <= self.tips and (self.tips > 0) == self.fit
        assert 0 <= self.wins <= len(self.cases)
        assert (self.withheld is None) == (self.hidden_matches is None)
        assert self.withheld is None or (
            self.fit and 0 <= self.withheld <= len(self.cases)
        )


def summary(task, model, wave, results):
    rows = list(results)
    pairs = sorted({r.pair for r in rows})
    index = {(r.pair, r.arm): r for r in rows}
    assert len(rows) == len(index) == len(pairs) * len(ARMS) and pairs
    n = len(rows[0].cases)
    seen = set()
    changes = []
    for i in pairs:
        a, b = (index[i, arm] for arm in ARMS)
        assert a.cases == b.cases and len(set(a.cases)) == len(a.cases) == n
        assert not seen.intersection(a.cases)
        seen.update(a.cases)
        changes.append(b.wins - a.wins)
    out = {
        "task": task,
        "model": model,
        "wave": wave,
        "teams": len(pairs),
        "games": len(seen),
        "effect": interval(changes, n),
    }
    for arm in ARMS:
        group = [index[i, arm] for i in pairs]
        counts = {
            k: sum(getattr(r, k) for r in group)
            for k in ("committed", "fit", "matches", "tips", "wins")
        }
        available = [r for r in group if r.proposed is not None]
        assert not available or len(available) == len(group)
        counts["proposed"] = sum(r.proposed for r in available) if available else None
        counts["both"] = (
            sum(r.proposed and r.committed for r in available) if available else None
        )
        matched = [r for r in group if r.withheld is not None]
        counts["replay"] = (
            {
                "hidden_matches": sum(r.hidden_matches for r in matched),
                "shown": sum(r.wins for r in matched),
                "hidden": sum(r.withheld for r in matched),
                "games": len(matched) * n,
            }
            if matched
            else None
        )
        out[arm] = counts
    return out


def maps(folder, cases):
    qwen = folder == "routes"
    root = Path(folder)
    if qwen:
        keys = read(root / "key.json")
        proposals = {
            keys[x].split("/")[0] for x in read(root / "ratings.json")["propose"]
        }
        chosen = {keys[x] for x in read(root / "ratings.json")["adopt"]}
    else:
        keys = read(root / "keys.json")
        rating = "ratings" if folder == "runs/k3" else "repeat-ratings"
        chosen = {keys[f"B{x}"] for x in read(f"replication/{rating}.json")["commit"]}
    fits = read(root / ("team-fits.json" if qwen else "fits.json"))
    calls = logs(
        root / ("prep-eval.jsonl" if qwen else "prep.jsonl"), "id" if qwen else "key"
    )
    for i in range(12):
        block = cases[8 * i : 8 * i + 8]
        for arm in ARMS:
            name = f"{i}-{arm}"
            wins = matches = tips = 0
            for case in block:
                cid = str(case["id"])

                def call(role, cid=cid, arm=arm):
                    r = calls[f"{cid}/{arm}/{role}"]
                    return {
                        "prompt": r["prompt"],
                        "response": r["text" if qwen else "response"],
                    }

                wins += route(call("read")) == case["answer"]
                for k, g in enumerate(case["groups"]):
                    answer = call(k)
                    assert (
                        "Shared relevance predictor recommends fact" in answer["prompt"]
                    ) == (name in fits)
                    if name in fits:
                        rec = fits[name]["ranks"][cid][k]
                        assert answer["prompt"].endswith(
                            f"recommends fact {rec + 1}. Use your judgment."
                        )
                        matches += pick(dict(**answer, indices=g)) == g[rec]
                        tips += 1
            yield Result(
                i,
                arm,
                name + "/lead" in chosen,
                name in fits,
                tuple(x["id"] for x in block),
                wins,
                matches,
                tips,
                proposed=name in proposals if qwen else None,
            )


def bids(task, wave, teams, plans):
    for i in range((wave - 1) * 12, wave * 12):
        for arm in ARMS:
            key = f"{task}/{i}/{arm}"
            team = teams[key]
            s = plans[key + "/lead"]["response"]
            committed = json.loads(s[s.index("{") : s.rindex("}") + 1])["fit"]
            path = Path("runs/repeat") / ("team-" + key.replace("/", "-") + ".json")
            fit = path.exists()
            assert fit == bool(team["config"])
            if fit:
                assert read(path)["config"] == team["config"]
            wins = matches = tips = hidden = baseline = 0
            ids = []
            for j, r in enumerate(team["rows"]):
                ids.append((i, j, r["optimum"]))
                wins += r["with"]["ok"]
                assert fit == ("auto" in r)
                if fit:
                    hidden += r["without"]["ok"]
                    for actual, blind, tip in zip(
                        r["with"]["offers"],
                        r["without"]["offers"],
                        r["auto"]["offers"],
                        strict=True,
                    ):
                        matches += set(actual) == set(tip)
                        baseline += set(blind) == set(tip)
                        tips += 1
            yield Result(
                i,
                arm,
                committed,
                fit,
                tuple(ids),
                wins,
                matches,
                tips,
                hidden if fit else None,
                baseline if fit else None,
            )


def report():
    cases = heldout()
    assert len(cases) == 96
    rows = [
        summary("maps", model, w, maps(folder, cases))
        for folder, model, w in [
            ("routes", "Qwen", 1),
            ("runs/k3", "K3", 1),
            ("runs/repeat", "K3", 2),
        ]
    ]
    teams = read("runs/repeat/teams.json")
    plans = logs("runs/repeat/teamplans.jsonl")
    for task in ["jobs", "paths"]:
        rows.extend(summary(task, "K3", w, bids(task, w, teams, plans)) for w in (1, 2))
    return {"rows": rows, "hints": {"maps": condition, "bids": BID_HINTS}}


if __name__ == "__main__":
    data = report()
    Path("runs/comparison.json").write_text(json.dumps(data, indent=2) + "\n")
    for r in data["rows"]:
        print(
            r["task"],
            r["model"],
            r["wave"],
            r["effect"],
            *[list(r[a].values()) for a in ARMS],
        )
