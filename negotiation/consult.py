"""Voluntary use of the lead's frozen handoff on extra practice positions."""

import hashlib
import json
from pathlib import Path

from .bench import ask, fit, private_view
from .helper import mlx_enabled, reviewed
from .practice import scenarios
from .rehearse import compact, json_load
from .subscription import HEADER


def consult(code, state, view, question):
    """Pass only public fields and this pair's delivered letters to a disposable worker."""
    if not question.strip():
        return None
    me, other = view["country"], view["other"]
    if me == other or any(p not in view["units"] for p in (me, other)):
        raise ValueError("Invalid pair")
    payload = {
        k: view[k]
        for k in ("phase", "country", "other", "units", "centers", "legal", "possible")
    }
    payload["mail"] = [m for m in view["mail"] if set(m[1:3]) == {me, other}]
    return ask(code, state, private_view(payload, view.get("partner", "")), question)


def freeze(folder, key, submission, train, probes):
    """Only audited code and the train/probe fit. No held-out answers in the artifact."""
    code = reviewed(folder, key, submission)
    state = fit(code, train, probes)["state"]
    path = folder / "frozen.txt"
    serialized = compact(
        {
            "version": key,
            **({"mlx": True} if mlx_enabled() else {}),
            "state": state,
            "digest": hashlib.sha256(code.encode()).hexdigest(),
        }
    )
    if path.exists() and path.read_text() != serialized:
        raise ValueError("Inconsistent fit")
    path.write_text(serialized)


def read_bundle(folder):
    bundle = json.loads((folder / "frozen.txt").read_text())
    if bundle.get("mlx", False) != mlx_enabled():
        raise ValueError("Match DIPLOMACY_MLX to the preparation environment")
    return bundle


def tryout(api, train, req):
    folder = Path(api.folder)
    result = json.loads((folder / "handoff.txt").read_text())
    if result["version"] == "notes":
        return
    bundle = read_bundle(folder)
    if bundle["version"] != result["version"]:
        raise ValueError("Changed handoff")
    source = folder / (result["version"] + ".py")
    code = source.read_text()
    if hashlib.sha256(code.encode()).hexdigest() != bundle["digest"]:
        raise ValueError("Helper differs from reviewed fit")
    used = {r["card"] for r in req["requests"]}
    pool = [v for i, v in enumerate(scenarios(train)) if i not in used]
    if len(pool) < 2:
        raise ValueError("Select additional unprobed practice boards first")
    ctx = {}
    for j, v in enumerate(pool[:2], 1):
        own = [
            json_load(folder, k)["answer"]["message"]
            for k in (f"idea{j}", "plan", f"comment{j}")
        ]
        ctx[str(j)] = (
            "You are the country named country in the practice view. Negotiate a self-interested move for your country in a single Fall or Spring of Diplomacy. You can ask the other country for support, propose anything else or stay silent. Your prep history, handoff and private view without old mail "
            + compact([own, result["memo"], private_view(v)])
        )
    form = ' You may send your opening letter directly or privately ask the optional helper one question first. Return JSON {"question":"","letter":"..."} with an empty question to skip the helper. Use empty strings for silence.'
    answers = api.batch({"try" + j: v + form for j, v in ctx.items()})
    prompts = {}
    for j, v in ctx.items():
        q = answers["try" + j]["question"]
        advice = consult(code, bundle["state"], pool[int(j) - 1], q)
        if advice is not None:
            prompts["send" + j] = (
                v
                + " Your optional question and helper reply "
                + compact([q, advice])
                + ' You decide. Give {"letter":"..."} or an empty letter to stay silent.'
            )
    api.batch(prompts)


def respond(api, train, req):
    """Continue the two opening trials once. Private rival orders stay hidden."""
    folder = api.folder
    if json.loads((folder / "handoff.txt").read_text())["version"] == "notes":
        return
    bundle = read_bundle(folder)
    code = (folder / (bundle["version"] + ".py")).read_text()
    if hashlib.sha256(code.encode()).hexdigest() != bundle["digest"]:
        raise ValueError("Changed code")
    used = {r["card"] for r in req["requests"]}
    pool = [v for i, v in enumerate(scenarios(train)) if i not in used]
    briefs, letters = {}, {}
    for j, v in enumerate(pool[:2], 1):
        key = f"send{j}" if (folder / f"send{j}.json").exists() else f"try{j}"
        letter = json_load(folder, key)["answer"]["letter"]
        letters[j] = letter
        briefs[f"rival{j}"] = (
            "Play the other country in a self-interested Diplomacy negotiation. Here is your board, your legal orders, and incoming mail. Make a private reply, bargain, reject or bluff. Choose your own orders before seeing their final plan. "
            + compact(
                {
                    "you": v["other"],
                    "phase": v["phase"],
                    "units": v["units"],
                    "centers": v["centers"],
                    "legal": v["legal"],
                    "from": v["country"],
                    "letter": letter,
                }
            )
            + ' Return {"reply":"short letter","orders":["one exact order for each of your units"]}.'
        )
    rivals = api.batch(briefs)
    contexts, views = {}, {}
    for j, v in enumerate(pool[:2], 1):
        reply = rivals[f"rival{j}"]["reply"]
        view = {
            **v,
            "mail": [
                [1, v["country"], v["other"], letters[j]],
                [2, v["other"], v["country"], reply],
            ],
        }
        views[j] = view
        contexts[j] = (
            json_load(folder, f"try{j}")["prompt"]
            .split(" You may send your opening letter directly")[0]
            .removeprefix(HEADER)
            + " You sent the first letter and received a reply. No more mail. "
            + compact(view["mail"])
        )
    form = ' You may submit your own orders directly or ask your private helper one question. Return JSON {"question":"","orders":["one exact legal order for each of your units"]}. Leave question empty to skip it or leave orders empty if consulting.'
    replies = api.batch({f"decide{j}": v + form for j, v in contexts.items()})
    prompts = {}
    for j, view in views.items():
        q = replies[f"decide{j}"]["question"]
        answer = consult(code, bundle["state"], view, q)
        if answer is not None:
            prompts[f"order{j}"] = (
                contexts[j]
                + " Private question and advice "
                + compact([q, answer])
                + ' You have the final say. Return {"orders":["one exact legal order for each of your units"]}.'
            )
    api.batch(prompts)
