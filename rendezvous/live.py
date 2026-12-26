"""Independent Kimi dispatchers. Only their final actions enter the simulator."""

import argparse
import json
import re
import secrets
import subprocess
from pathlib import Path

import numpy as np

from nextstudy.collect import client, collect
from nextstudy.evaluate import private
from nextstudy.source_check import check
from replication.calls import request

from .game import sample
from .prepare import HINTS, plan

ROOT = Path("runs/pending/live")
TASK = """Fire and ambulance each pick one of 24 sites numbered 0..23. Different choices earn zero. Matching earns the lower actual readiness there. Maximize points. Both see one public row per site [fire travel, ambulance travel, fire work, ambulance work, road condition 0..2]. Each sees only its own actual readiness (0..100) per site. In radio rounds, first each crew independently sends one byte (0..255), then both see both bytes and choose privately. Zero is also the silence symbol. In silent rounds there is no transmission. No other contact during play."""
PILOT_TASK = TASK.replace(
    " In radio rounds,",
    " Readiness is roughly 130 minus travel, work and delays, clipped. In radio rounds,",
)
PREP = """ You can prepare however you like. Workers will make live decisions and choose which resources to use. The lead can give both crews a note, tables, an optional Python tool, any combination, or nothing. Local NumPy and 4096 practice boards with both crews' outcomes are available."""
LEAD = """As lead, leave whatever will help the two live players. They can act without consulting you or any tool. Write any note in at most 1600 characters, or NONE. If you want, append one fenced python block. Only for a tool: define use(state,q), optionally build(X,Y) to create JSON state once before play. Example practice shapes X=(4096,24,5), Y=(4096,24,2), integer NumPy arrays. q is a dict with role (0 fire or 1 ambulance), public (24x5 list), own (24 ints), phase (send or choose), radio (bool), packets (null or [fire byte, ambulance byte]), and question (worker text). Return text or JSON. With no build state is null. NumPy as np, deterministic local computation, no files, network or shared state. Up to 30 CPU minutes. Document any tool for your workers. No test cases during preparation."""
ARMS = tuple(HINTS)
STAGES = ("draft", "revise", "play")
MAX_USD = 0.75


def compact(val):
    return json.dumps(val, separators=(",", ":"), allow_nan=False)


def task(block):
    return PILOT_TASK if block == 0 else TASK


def seed_file(folder):
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "private-seeds.json"
    if not path.exists():
        if any(folder.iterdir()):
            raise RuntimeError("Missing seeds for existing block")
        with path.open("x") as f:
            path.chmod(0o600)
            json.dump([secrets.randbits(128) for _ in range(4)], f)
    return path


def city(block, folder=None):
    if block == 0:  # Archived replay only.
        train, practice, bias, test = range(710000, 710004)
    else:
        train, practice, bias, test = json.loads(seed_file(folder).read_text())
    return (
        sample(train, 4096, bias),
        sample(practice, 1, bias),
        sample(test, 8, bias),
    )


def prepare(block, ask):
    previous = {}

    def save(job):
        result = ask(job)
        previous[job["key"].rsplit("/", 2)[-2], job["key"].rsplit("/", 1)[-1]] = result
        return result

    plan(block, save, brief=task(block) + PREP, api=LEAD, namespace="live")
    return previous


def split_artifact(text):
    note, sep, rest = text.partition("```")
    note = note.strip()[:1600]
    if note == "NONE":
        note = ""
    if not sep:
        return note, None
    tool, closed, _ = rest.partition("```")
    if not closed:
        raise ValueError("incomplete code fence")
    return note, tool.removeprefix("python").strip()


# The generic worker consumes arrays. Pass structured queries as JSON in a single string column.
ADAPTER = """
import json as _json
def fit(X,Y):
    def run(row):
        payload=_json.loads(row[0])
        if payload["stage"]=="build":
            result=build(X,Y) if "build" in globals() else None
        else:
            result=use(payload["state"],payload["query"])
        return _json.dumps(result,allow_nan=False,separators=(",",":"))
    return run
"""


def isolated(source, training, payload):
    values, _ = private(
        source + "\n" + ADAPTER, training, np.array([[compact(payload)]]), 271
    )
    return json.loads(values[0])


def resource(folder, arm, stage, answer, training):
    path = folder / f"{arm}-{stage}"
    try:
        note, source = split_artifact(answer)
    except ValueError:
        return (
            answer.split("```")[0][:1600],
            None,
            "Incomplete code fence. No tool available.",
        )
    if source is None:
        return note, None, "Note only." if note else "No artifact."
    if path.with_suffix(".reject").exists():
        return note, None, "Tool declined at review. No tool available."
    review = path.with_suffix(".py")
    if not review.exists():
        raise RuntimeError(
            f"Review {arm} {stage} source first. No generated code executed."
        )
    if review.read_text().strip() != source:
        raise ValueError("Reviewed code differs")
    import hashlib

    digest = hashlib.sha256(source.encode()).hexdigest()
    cache = path.with_suffix(".json")
    if cache.exists():
        saved = json.loads(cache.read_text())
        if saved["sha256"] != digest:
            raise ValueError("Source changed after preparation")
        state = saved["state"]
    else:
        try:
            state = isolated(source, training, {"stage": "build"})
        except (subprocess.SubprocessError, ValueError):
            return note, None, "Tool failed to build. No tool available."
        with cache.open("x") as f:
            json.dump({"state": state, "sha256": digest}, f, allow_nan=False)

    def use(query):
        # A fresh copy sees one worker's private request and no practice or test labels.
        try:
            result = isolated(
                source,
                (np.empty(0), np.empty(0)),
                {"stage": "play", "query": query, "state": state},
            )
        except (subprocess.SubprocessError, ValueError):
            return "No result. The tool failed."
        return (result if isinstance(result, str) else compact(result))[:800]

    return note, use, f"Tool built. State size {len(compact(state).encode())} bytes."


def view(board, role, phase, radio, packets):
    x, y = board
    return {
        "role": role,
        "public": x.tolist(),
        "own": y[:, role].tolist(),
        "phase": phase,
        "radio": radio,
        "packets": list(packets) if packets is not None else None,
    }


def feedback(artifact, practice):
    _, tool, info = artifact
    if tool is None:
        return info
    checks = []
    for role in (0, 1):
        q = view(practice, role, "send", True, None)
        checks.append(
            tool({**q, "question": "Practice check. Show what you can provide."})[:220]
        )
    return info + " Practice outputs on one fresh board: " + compact(checks)


def play(board, radio, players, ask, key, brief=TASK):
    history = [[], []]
    actions = []

    def decide(role, phase, packets):
        note, tool, personal = players[role]
        q = view(board, role, phase, radio, packets)
        limit = 256 if phase == "send" else 24
        prompt = (
            brief
            + "\nYour role: "
            + ("fire" if role == 0 else "ambulance")
            + f" ({role}). Your own preparation: "
            + personal
        )
        if note:
            prompt += "\nOptional team material: " + note
        prompt += "\nYour private view: " + compact(q)
        if history[role]:
            prompt += "\nYour own prior turn: " + compact(history[role])
        prompt += f"\nChoose your own {'byte' if phase == 'send' else 'site'}. Return just a decimal integer 0..{limit - 1}."
        if tool is not None:
            prompt += " Or request your private tool with TOOL followed by a question. Its answer is optional."
        stem = f"{key}/{role}/{phase}"
        answer = ask(request(stem, prompt, 320, "low")).strip()
        called = tool is not None and answer.split(maxsplit=1)[:1] == ["TOOL"]
        if called:
            q["question"] = answer[4:].strip()
            result = tool(q)
            history[role].append({"request": q["question"], "result": result})
            answer = ask(
                request(
                    stem + "/after",
                    prompt
                    + "\nYour tool request: "
                    + q["question"]
                    + "\nPrivate result: "
                    + result
                    + "\nYou decide. Return only your integer now.",
                    320,
                    "low",
                )
            ).strip()
        valid = bool(re.fullmatch(r"[0-9]{1,3}", answer)) and int(answer) < limit
        value = int(answer) if valid else None
        history[role].append({phase: value})
        actions.append({"role": role, "phase": phase, "called": called, "value": value})
        return value

    sent = [decide(k, "send", None) for k in range(2)] if radio else None
    packets = [x if x is not None else 0 for x in sent] if radio else None
    picks = [decide(k, "choose", packets) for k in range(2)]
    valid = all(a["value"] is not None for a in actions)
    agreement = valid and picks[0] == picks[1]
    return {
        "radio": radio,
        "actions": actions,
        "valid": valid,
        "agreement": agreement,
        "score": int(board[1][picks[0]].min()) if agreement else 0,
        "ceiling": int(board[1].min(1).max()),
    }


def run(block, stage, folder, ask, n):
    training, practice, test = city(block, folder)
    drafts = prepare(block, ask)
    if stage == "draft":
        return
    teams = {}
    arms = ARMS if block % 2 == 0 else ARMS[::-1]
    for arm in arms:
        draft = drafts[arm, "code"]
        initial = resource(folder, arm, "draft", draft, training)
        info = feedback(initial, (practice[0][0], practice[1][0]))
        prompt = (
            task(block)
            + PREP
            + " "
            + HINTS[arm]
            + " "
            + LEAD
            + "\nYour draft: "
            + draft
            + "\n"
            + info
            + "\nKeep, change or discard any material. Supply the complete final handoff."
        )
        final = ask(request(f"live/{block}/{arm}/final", prompt, 5000, "low"))
        if stage == "play":
            memo, tool, _ = resource(folder, arm, "final", final, training)
            teams[arm] = [
                (
                    memo,
                    tool,
                    compact(
                        [
                            drafts[arm, str(k)],
                            drafts[arm, "memo"],
                            drafts[arm, f"reply{k}"],
                        ]
                    ),
                )
                for k in range(2)
            ]
    if stage != "play":
        return
    results = []
    for i in range(n):
        board = test[0][i], test[1][i]
        for radio in [True, False] if (i + block) % 2 == 0 else [False, True]:
            for arm in arms if i % 2 == 0 else arms[::-1]:
                key = f"live/{block}/{arm}/board/{i}/{int(radio)}"
                result = play(board, radio, teams[arm], ask, key, task(block))
                results.append({"arm": arm, "board": i, **result})
        (folder / "results.json").write_text(json.dumps(results, indent=2) + "\n")
    return results


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=STAGES)
    parser.add_argument("--block", type=int, default=1, choices=range(1, 9))
    parser.add_argument("--boards", type=int, choices=range(1, 9), default=1)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--prior-usd", type=float)
    a = parser.parse_args()
    if not a.run:
        print(TASK + PREP, LEAD, HINTS)
        return
    if a.prior_usd is None or not 0 <= a.prior_usd <= 200 - MAX_USD:
        parser.error("Require budget for the full block")
    folder = ROOT / str(a.block)
    check(seed_file(folder))
    send = client()

    def ask(job):
        cost = collect([job], send, folder, limit=MAX_USD)
        print(job["key"], round(cost, 5), flush=True)
        records = map(json.loads, (folder / "ledger.jsonl").read_text().splitlines())
        return next(r["answer"] for r in records if "answer" in r and r["job"] == job)

    run(a.block, a.stage, folder, ask, a.boards)


if __name__ == "__main__":
    main()
