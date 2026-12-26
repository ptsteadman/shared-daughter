"""Separate the frozen model, unlabelled views and hidden scoring keys."""

import json
import math
import re
from statistics import mean

from .helper import SETUP, execute, reviewed

FIT = (
    SETUP
    + """
if x['task']=='fit':
    state=team.build(x['train'],x['probes'])
    value={'state':state,'diagnostics':team.diagnostics(state) if hasattr(team,'diagnostics') else {},'predict':hasattr(team,'predict')}
elif x['task']=='predict':
    value=list(team.predict(x['state'],x['views']))
elif x['task']=='ask':
    value=str(team.answer(x['state'],x['view'],x['question']))
Path('result.json').write_text(json.dumps(value,allow_nan=False))
"""
)


def cell(view):
    return tuple(
        any(
            s == p and re.search(r"\bsupport\w*", m, re.IGNORECASE)
            for _, s, _, m in view["mail"]
        )
        for p in (view["country"], view["other"])
    )


def score(train, held, probs):
    if len(held) != len(probs) or any(
        type(p) not in (int, float) or not 0 <= p <= 1 for p in probs
    ):
        raise ValueError("Invalid probability list")
    counts = {}
    for r in train:
        if not r["view"]["possible"]:
            continue
        pair = counts.setdefault(cell(r["view"]), [1, 2])
        pair[0] += r["supported"]
        pair[1] += 1
    table = [a / b for a, b in (counts.get(cell(r["view"]), (1, 2)) for r in held)]

    def loss(pred):
        return round(
            mean(
                (float(r["supported"]) - p) ** 2
                for r, p in zip(held, pred, strict=True)
            ),
            6,
        )

    return {
        "n": len(held),
        "positives": sum(r["supported"] for r in held),
        "submitted": loss(probs),
        "always_no": loss([0.0] * len(held)),
        "four_rates": loss(table),
    }


def fit(code, train, probes):
    return execute(code, worker=FIT, task="fit", train=train, probes=probes)


def ask(code, state, view, question):
    answer = execute(
        code, worker=FIT, task="ask", state=state, view=view, question=question
    )
    if not isinstance(answer, str) or len(answer) > 2000:
        raise ValueError("Invalid or overlong answer")
    return answer


def private_view(v, partner=""):
    from diplomacy import Game

    g = Game()
    g.clear_units()
    for power, units in v["units"].items():
        g.set_units(power, units)
    options = g.get_all_possible_orders()
    return {
        **v,
        "partner": partner,
        "own_legal": {
            u.split()[1]: sorted(options[u.split()[1]])
            for u in v["units"][v["country"]]
        },
    }


def examine(folder, key, item, data, probes, split):
    from .practice import scenarios

    code = reviewed(folder, key, item)
    if not code:
        return {"status": "notes only"}
    try:
        run = fit(code, data["train"], probes)
        state = run["state"]
        diag = run["diagnostics"]
        if (
            not isinstance(diag, dict)
            or len(diag) > 12
            or any(
                len(k) > 48 or type(v) not in (float, int) or not math.isfinite(v)
                for k, v in diag.items()
            )
        ):
            raise ValueError("Invalid diagnostics")
        info = {"bytes": len(json.dumps(state).encode()), "diagnostics": diag}
        if run["predict"]:
            held = [r for r in data[split] if r["view"]["possible"]]
            probs = execute(
                code,
                worker=FIT,
                task="predict",
                state=state,
                views=[r["view"] for r in held],
            )
            info["brier"] = score(data["train"], held, probs)
        v = probes[0]["view"] if probes else scenarios(data["train"])[0]
        view = private_view(v)
        text = ask(
            code, state, view, "How should I handle this counterpart before orders?"
        )
        info["smoke_reply_chars"] = len(text)
        return info
    except (ValueError, TypeError, KeyError) as e:
        return {"error": str(e)[:220]}
