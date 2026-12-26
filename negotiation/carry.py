"""Give a fresh six-country rehearsal three independent frozen handoffs."""

import hashlib
import json

from .consult import consult, read_bundle
from .ratify import decision_notice
from .records import province, supports
from .rehearse import PAIRS, PLAYERS, RULES, compact, json_load


def load(folders, hide_focal=False):
    histories, notes, helpers = {}, {}, {}
    ids = set()
    for i, (pair, folder) in enumerate(zip(PAIRS, folders, strict=True)):
        plan = json_load(folder, "plan")
        if plan["session"] in ids:
            raise ValueError("Reused preparation group")
        ids.add(plan["session"])
        result = json.loads((folder / "handoff.txt").read_text())
        notes[f"final{i}"] = {"memo": result["memo"]}
        for j, p in enumerate(pair, 1):
            private = [
                json_load(folder, key)["answer"]["message"]
                for key in (f"idea{j}", "plan", f"comment{j}")
            ]
            histories[p] = (
                RULES
                + decision_notice(result)
                + " Your own proposal, the lead reply and your response "
                + compact(private)
            )
        if result["version"] == "notes" or (hide_focal and not i):
            continue
        bundle = read_bundle(folder)
        code = (folder / (result["version"] + ".py")).read_text()
        if (
            bundle["version"] != result["version"]
            or hashlib.sha256(code.encode()).hexdigest() != bundle["digest"]
        ):
            raise ValueError("Mismatched tool")
        for p in pair:
            helpers[p] = (code, bundle["state"])
    return histories, notes, helpers


def window(api, helpers, context, views, mail, stage, usage):
    prompts = {
        "consult" + str(stage) + p: context[p]
        + " Mail so far "
        + compact(mail[p])
        + " Optional private consultation before "
        + ("orders" if stage == 3 else "sending mail")
        + '. Pick one counterpart by uppercase name, or leave both fields empty to skip. Return {"other":"","question":""}.'
        for p in helpers
    }
    actions = api.batch(prompts)
    for p, (code, state) in helpers.items():
        query = actions["consult" + str(stage) + p]
        other = query["other"]
        used = bool(query["question"].strip())
        usage.setdefault(p, []).append(used)
        if not used:
            continue
        if other not in PLAYERS or other == p:
            raise ValueError("Unknown counterpart")
        raw = views[p]
        legal = sorted(
            {order for orders in views[other]["legal"].values() for order in orders}
        )
        mine = {province(u.split()[1]) for u in raw["units"][p]}
        v = {
            **raw,
            "phase": "F1908M",
            "other": other,
            "mail": mail[p],
            "legal": legal,
            "possible": supports(legal, mine),
        }
        answer = consult(code, state, v, query["question"])
        context[p] += " Private question and advisory reply " + compact([query, answer])
