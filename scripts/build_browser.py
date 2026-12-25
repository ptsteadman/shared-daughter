"""Make a self-contained, read-only browser. No network or runtime dependencies."""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "routes"))
from data import check, partitions

from coordination.experiment import cost
from coordination.tasks import game, positions


def read(path):
    return json.loads((ROOT / path).read_text())


def lines(path, id="key"):
    return {x[id]: x for x in map(json.loads, (ROOT / path).read_text().splitlines())}


def group(title, desc, metric, items, source, usd=None):
    assert items
    return {
        "title": title,
        "desc": desc,
        "metric": metric,
        "rows": items,
        "source": source,
        "usd": usd,
    }


def card(label, win, answer, detail="", turns=()):
    return {
        "label": label,
        "ok": bool(win),
        "answer": answer,
        "detail": detail,
        "calls": [
            [
                (c.get("format", "") + "\n\n" if c.get("format") else "") + c["prompt"],
                c.get("response", c.get("text")),
                c.get("tokens", c.get("usage", [])),
            ]
            for c in turns
        ],
    }


def row(id, title, truth, cards, info=""):
    return {"id": str(id), "title": title, "truth": truth, "cards": cards, "info": info}


def maps():
    cases = [
        x
        for x in partitions("test")
        if all(len(set(x["support"]) & set(g)) == 1 for g in x["groups"])
    ]
    costs = read("routes/costs.json")["runs"]
    results = {}
    for key, title, desc, file, start, n, methods in [
        (
            "map",
            "Private maps",
            "Which facts should reach the navigator? Qwen3 Next must name both compass steps in order. Each bar counts routes solved. For example, Automatic delivered both clues on 50 maps and the navigator solved 41 routes overall.",
            "calls",
            0,
            96,
            {
                "plain": "Unaided",
                "advice": "With advice",
                "auto": "Automatic",
                "rule": "Endpoint rule",
                "all": "All facts",
            },
        ),
        (
            "prep",
            "Preparation",
            "Twelve pairs of teams wrote their plans before deployment. Each pair tackled eight new routes. Only compatible plans got a trained predictor.",
            "prep-eval",
            96,
            96,
            {"neutral": "Neutral prompt", "suggested": "Training hint"},
        ),
        (
            "label",
            "Attribution",
            "Same external predictor and identical advice. Only the name of its supposed creator changed. All six presentation orders occurred 12 times.",
            "label-eval",
            192,
            72,
            {"unlabeled": "Unspecified", "own": "Own team", "other": "Other team"},
        ),
    ]:
        calls = lines("routes/" + file + ".jsonl", "key" if key == "map" else "id")
        scored = (
            {}
            if key == "map"
            else {
                (v["case"], v["arm"]): v for v in read("routes/" + key + "-scored.json")
            }
        )
        items = []
        for i, x in enumerate(cases[start : start + n]):
            assert check(x)
            cards = []
            for method, label in methods.items():
                p = f"{x['id']}/{method}/"
                turns = [calls[p + j] for j in ("0", "1", "read") if p + j in calls]
                nav = turns[-1]
                inds = (
                    nav.get("indices")
                    if key == "map"
                    else scored[x["id"], method]["selected"]
                )
                out = nav.get("text", nav.get("response"))
                isright = re.sub(r"\s+", "", out.lower()).rstrip(".") == x["answer"]
                detail = "\n".join(x["facts"][j] for j in inds)
                detail += "\n\n" + (
                    "Both necessary facts arrived"
                    if set(x["support"]) <= set(inds)
                    else "Missing at least one necessary fact"
                )
                if key != "map":
                    detail += " · Order " + str(scored[x["id"], method]["slot"] + 1)
                choices = []
                for k, v in enumerate(turns[:-1]):
                    tip = re.search(r"recommends fact (\d+)", v["prompt"])
                    note = f"Tip {tip[1]} → " if tip else ""
                    choices.append(
                        f"Scout {k + 1} · "
                        + note
                        + "sent "
                        + v.get("response", v.get("text", ""))
                    )
                if choices:
                    detail = "\n".join(choices) + "\n\n" + detail
                cards.append(card(label, isright, out, detail, turns))
            info = "\n".join(
                f"Scout {k + 1} · "
                + " ".join(f"{a + 1}. " + x["facts"][j] for a, j in enumerate(g))
                for k, g in enumerate(x["groups"])
            )
            items.append(
                row(
                    x["id"],
                    x["q"],
                    " → ".join(
                        {"n": "North", "e": "East", "s": "South", "w": "West"}[v]
                        for v in x["answer"].split(",")
                    ),
                    cards,
                    info,
                )
            )
            rooms = [
                set(re.findall(r"the (\w+)", x["facts"][j].lower()))
                for j in x["support"]
            ]
            (middle,) = rooms[0] & rooms[1]
            items[-1]["route"] = [
                x["q"].split("from the ")[1].split(" to the ")[0],
                x["q"].split(" to the ")[-1].rstrip("?"),
                x["answer"],
                middle,
            ]
            if key == "prep":
                items[-1]["plan"] = i // 8 + 1
        usd = sum(x["usd"] for k, x in costs.items() if k.startswith(file + ".jsonl"))
        results[key] = group(
            title, desc, "Exact route", items, "routes/" + file + ".jsonl", usd
        )
    return results


def plans():
    turns = lines("routes/plans.jsonl", "id")
    key = read("routes/key.json")
    ratings = read("routes/ratings.json")
    adopters = {key[k] for k in ratings["adopt"]}
    fits = {key[k] for k in ratings["implement"]}
    items = []
    for i in range(12):
        cards = []
        for m, n in [("neutral", "Neutral prompt"), ("suggested", "Training hint")]:
            p = str(i) + "-" + m + "/"
            lead = p + "lead"
            answer = (
                "Local fit"
                if lead in fits
                else (
                    "Incompatible plan"
                    if lead in adopters
                    else "No qualifying commitment"
                )
            )
            cards.append(
                card(
                    n,
                    lead in adopters,
                    answer,
                    "",
                    [turns[p + x] for x in ("0", "1", "lead")],
                )
            )
        items.append(
            row(
                i + 1,
                f"Planning pair {i + 1:02d}",
                "Commitment to train and share",
                cards,
            )
        )
    return group(
        "Team plans",
        "Independent scouts proposed a strategy. A coordinator made the decision. A filled mark means the plan qualified, even if the runner could not implement it.",
        "Committed",
        items,
        "routes/plans.jsonl",
        next(
            x["usd"]
            for k, x in read("routes/costs.json")["runs"].items()
            if k.startswith("plans.")
        ),
    )


def poetry():
    sets = {
        mode: sorted(
            [r for j in range(4) for r in read(f"snapshot/{mode}{j}.json")],
            key=lambda d: d["k"],
        )
        for mode in ("plain", "mask")
    }
    tokens = [r["subject"] for r in sets["plain"][:32]]
    items = []
    for i, x in enumerate(sets["plain"]):
        cards = []
        for name, label in [("plain", "Unrestricted"), ("mask", "Keywords blocked")]:
            case = sets[name][i]
            guess = tokens[case["pred"]["17"]]
            trace = " · ".join(f"{a} → {tokens[b]}" for a, b in case["pred"].items())
            cards.append(
                card(
                    label,
                    guess == case["subject"],
                    guess,
                    "Guesses by reply count\n"
                    + trace
                    + "\n\n"
                    + "\n".join(
                        f"{k + 1:02d}  {s}" for k, s in enumerate(case["answers"])
                    ),
                )
            )
        items.append(
            row(
                i + 1,
                "Opening ~" + x["subject"] + " · set " + str(1 + i // 32),
                x["subject"],
                cards,
            )
        )
    return group(
        "Poetry",
        "Seventeen separate continuations per opening. Each reader knows the 32 possible opening characters. One condition suppresses every candidate in the reply.",
        "Recovered",
        items,
        "snapshot/recover.txt",
    )


def crossplay():
    c = lines("routes/cross.jsonl")
    items = []
    for i in range(64):
        cards = []
        for s, m in enumerate(["Qwen", "Ministral"]):
            writer = c[f"{i}/s/{s}"]
            fact = writer["prompt"].split("recover it: ")[1].split(" The rooms")[0]
            for j, q in enumerate(["Qwen", "Ministral"]):
                reader = c[f"{i}/r/{s}/{j}"]
                lookup = {v[0]: v[3:] for v in reader["prompt"].splitlines()[-4:]}
                letter = reader["response"].strip().upper().rstrip(".")
                ans = lookup.get(letter, "Invalid")
                code = re.sub("[^A-Za-z]", "", writer["response"]).upper()[:4] or "?"
                cards.append(
                    card(
                        m + " → " + q,
                        ans == fact,
                        code + " → " + letter,
                        ans + "\n\n" + "\n".join(reader["prompt"].splitlines()[-4:]),
                        [writer, reader],
                    )
                )
        items.append(
            row(
                i + 1,
                fact,
                fact,
                cards,
                "Options for the last reader\n"
                + "\n".join(reader["prompt"].splitlines()[-4:]),
            )
        )
    return group(
        "Four-letter codes",
        "Both readers receive the same code from each sender. Their four choices specify the rooms, leaving the direction to infer.",
        "Decoded",
        items,
        "routes/cross.jsonl",
        sum(
            x["usd"]
            for k, x in read("routes/costs.json")["runs"].items()
            if k.startswith("cross.")
        ),
    )


def games():
    results = {}
    if not (ROOT / "runs/coordination/scores.json").exists():
        return results
    d = read("runs/coordination/scores.json")
    c = lines("runs/coordination/calls.jsonl")
    pilot = lines("runs/coordination/pilot.jsonl")
    c.update({k: v for k, v in pilot.items() if k.count("/") == 1})
    for t, name, desc in [
        (
            "jobs",
            "Divide the jobs",
            "Two bidders each offer two ways to split six jobs. They need a common split. The referee takes the cheapest agreement.",
        ),
        (
            "paths",
            "Robot paths",
            "Two robots offer two paths each. The referee rejects collisions and head-on swaps, then selects the cheapest feasible pair.",
        ),
    ]:
        items = []
        for i in range(20):
            g = game(t, 70000 + i)
            opt, a, b = g.best([range(len(v)) for v in g.options])
            cards = []
            for m, model in [("deepseek", "DeepSeek"), ("kimi", "Kimi")]:
                for arm, label in [
                    ("plain", "peers"),
                    ("shared", "peers + tip"),
                    ("lead-plain", "lead"),
                    ("lead-shared", "lead + tip"),
                    ("auto", "auto"),
                ]:
                    x = d[f"{m}/{t}/{arm}"][i]
                    val, ai, bi = g.best(x["offers"])
                    assert val == x["actual"] and x["optimal"] == opt
                    w = i // 2 % 2
                    turns = []
                    if arm != "auto":
                        for k in [w, 1 - w] if arm.startswith("lead") else [0, 1]:
                            role = arm.removeprefix("lead-") if k == w else arm
                            turns.append(c[f"{m}/{t}/{i}/{role}/{k}"])
                    info = "\n".join(
                        f"Bidder {k + 1} · "
                        + ", ".join(f"{j} ({g.options[k][j]})" for j in offer)
                        for k, offer in enumerate(x["offers"])
                    )
                    if val is not None:
                        info += f"\nSelected · {g.options[0][ai]} + {g.options[1][bi]}"
                        if val > opt:
                            info += f"\nFeasible · {val - opt} above optimum"
                    elif t == "jobs":
                        info += "\nNo split ID in common"
                    else:
                        info += "\nEvery offered pair collides"
                    if arm.startswith("lead"):
                        info += f"\nWorker · {w + 1}   Lead · {2 - w}"
                    if arm in ("shared", "lead-shared", "auto"):
                        info += "\nTips · " + " / ".join(
                            ", ".join(map(str, v)) for v in x["tips"]
                        )
                        conf = read("runs/coordination/" + m + "-" + t + ".json")[
                            "config"
                        ]
                        info += (
                            f"\n{conf['examples']} training games · {conf['family']}"
                        )
                        turns = [c[f"{m}/{t}"]] + turns
                    cards.append(
                        card(
                            model + " · " + label,
                            val == opt,
                            "Cost " + str(val)
                            if val is not None
                            else ("Invalid" if x["invalid"] else "No agreement"),
                            info,
                            turns,
                        )
                    )
            x = d[f"deepseek/{t}/public"][i]
            cards.append(
                card(
                    "Public estimate",
                    x["solved"],
                    "Cost " + str(x["actual"]) if x["actual"] else "No agreement",
                    str(x["offers"]),
                )
            )
            for xcard in cards:
                xcard["feasible"] = xcard["answer"].startswith("Cost ")
            items.append(
                row(
                    i + 1,
                    name + " · game " + str(i + 1),
                    f"Cost {opt} · {g.options[0][a]} + {g.options[1][b]}",
                    cards,
                )
            )
            partner = d[f"kimi/{t}/plain"][i]["offers"][1]
            possible = [g.best([[j], partner])[0] for j in range(len(g.options[0]))]
            items[-1]["play"] = {"partner": partner, "costs": possible, "min": opt}
            assert (
                min(
                    (
                        possible[j]
                        for j in d[f"kimi/{t}/plain"][i]["offers"][0]
                        if possible[j] is not None
                    ),
                    default=None,
                )
                == d[f"kimi/{t}/plain"][i]["actual"]
            )
            if t == "paths":
                items[-1]["paths"] = [
                    positions(g.options[k][j], k) for k, j in enumerate((a, b))
                ]
            if t == "jobs":
                items[-1]["split"] = [g.options[0][a], g.options[1][b]]
        results[t] = group(
            name,
            desc
            + " The lead sees the worker’s offers. A tip is optional. Auto submits both tips. Costs include setup and the corrected run.",
            "Optimal pair",
            items,
            "runs/coordination/scores.json",
            sum(cost(v) for k, v in c.items() if k.split("/")[1] == t),
        )
    return results


if __name__ == "__main__":
    data = (
        maps() | {"plans": plans(), "codes": crossplay(), "poetry": poetry()} | games()
    )
    for i, r in enumerate(data["plans"]["rows"]):
        r["maps"] = [j["id"] for j in data["prep"]["rows"] if j["plan"] == i + 1]
    for k, d in data.items():
        print(
            k,
            len(d["rows"]),
            [
                sum(x["ok"] for x in arm)
                for arm in zip(*(r["cards"] for r in d["rows"]))
            ],
        )
    from dashboard import extras

    data["_extra"] = extras(ROOT)
    html = (ROOT / "web/template.html").read_text()
    for tag, path in [
        ("STYLE", "styles.css"),
        ("APP", "app.js"),
        ("REPORT", "report.js"),
        ("THEME", "report.css"),
    ]:
        html = html.replace(
            ("// " if tag == "REPORT" else "") + "@@" + tag + "@@",
            (ROOT / "web" / path).read_text(),
        )
    packed = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )
    (ROOT / "docs/index.html").write_text(html.replace("@@DATA@@", packed))
