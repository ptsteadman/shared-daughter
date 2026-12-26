"""Generate one paired preparation block. Dry run unless --run is explicit."""

import argparse
import json
import random
from pathlib import Path

from nextstudy import collect
from nextstudy.plan import reserve
from replication.calls import request

HINTS = {
    "neutral": "Consider how best to prepare for the task.",
    "suggested": "Consider training a shared model to help teammates communicate or coordinate.",
}
BRIEF = """In a simulated city, fire (role 0) and ambulance (role 1) must choose the SAME one of 24 sites numbered 0..23. Different choices earn zero. Matching earns the smaller of their two actual readiness values at that site (0..100, higher better). Maximize mean points. Each sees the same 24x5 public matrix of travel times (fire,ambulance), work times (fire,ambulance), road condition (0..2). Each sees only its own vector of 24 current actual readiness values. Readiness is roughly 130 minus travel and work and delays, clipped. Local conditions and noise matter. Each sends one simultaneous integer, then both see both messages, then choose separately. Main budget 8 bits EACH. Also tested at 0 (silence) and 32. You have 4096 practice boards for this city with both roles' outcomes and NumPy. Invent any strategy."""
API = """As lead, supply a short operating note then one fenced Python program. Implement fit(X,Y) returning choose(row) for both roles. X shape (4096,24,5), Y (4096,24,2), integer NumPy arrays. row is a 149-element integer NumPy vector. row[:5] = role,bits,phase,msg0,msg1. row[5:125].reshape(24,5) is public. row[125:] is own readiness. Phase 0 returns one integer in [0,2**bits) with message slots initially zero. Phase 1 returns the integer site 0..23 given both messages. With 0 bits only phase 1 runs with both messages zero. Every role and phase runs a fresh deterministic fit on identical practice. No state between calls. Python 3, NumPy as np, no files, network or external state. Up to 30 CPU minutes per fit. Avoid float output and overflow. Only code in the fence executes."""
OUT = Path("runs/pending/rendezvous")
CAP = 0.50


def plan(block, submit, *, brief=BRIEF, api=API, namespace="rv", hints=HINTS):
    rng = random.Random(71802 + block)
    arms = list(hints)
    if block % 2:
        arms.reverse()

    def stage(items):
        result = {}
        for a, key, body, tokens, effort in items:
            j = request(
                f"{namespace}/{block}/{a}/{key}",
                brief + " " + hints[a] + " " + body,
                tokens,
                effort,
            )
            result[a, key] = submit(j)
        return result

    workers = [
        (
            a,
            str(i),
            f"You represent role {i}. Send your lead one practical proposal in at most 70 words.",
            150,
            "none",
        )
        for a in arms
        for i in (0, 1)
    ]
    rng.shuffle(workers)
    notes = stage(workers)
    memo = stage(
        [
            (
                a,
                "memo",
                "As lead, summarize the plan in 90 words for both workers. Ideas:\n"
                + notes[a, "0"]
                + "\n"
                + notes[a, "1"],
                200,
                "none",
            )
            for a in arms
        ]
    )
    feedback = stage(
        [
            (
                a,
                f"reply{i}",
                f"You represent role {i}. Your proposal: "
                + notes[a, str(i)]
                + "\nLead plan: "
                + memo[a, "memo"]
                + "\nSend a caution or improvement in 35 words.",
                90,
                "none",
            )
            for a in arms
            for i in (0, 1)
        ]
    )
    return stage(
        [
            (
                a,
                "code",
                api
                + "\nYour plan: "
                + memo[a, "memo"]
                + "\nWorker replies: "
                + feedback[a, "reply0"]
                + "\n"
                + feedback[a, "reply1"],
                5000,
                "low",
            )
            for a in arms
        ]
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--block", type=int, choices=range(27), default=0)
    p.add_argument("--run", action="store_true")
    p.add_argument("--revise", action="store_true")
    p.add_argument("--prior-usd", type=float)
    a = p.parse_args()
    if a.run and (a.prior_usd is None or not 0 <= a.prior_usd <= 200 - 25):
        p.error("Check cumulative spend first")
    folder = OUT / str(a.block)
    collect.LIMIT = CAP
    send = collect.client() if a.run else None

    def submit(job):
        if not a.run:
            print(job["key"], round(reserve(job), 4))
            return ""
        cost = collect.collect([job], send, folder)
        print(job["key"], round(cost, 5), flush=True)
        records = (folder / "ledger.jsonl").read_text().splitlines()
        return next(
            r["answer"]
            for r in map(json.loads, records)
            if "answer" in r and r["job"] == job
        )

    answers = plan(a.block, submit)
    if a.revise:
        checks = json.loads((folder / "validation.json").read_text())
        for arm, stage_name in answers:
            prompt = (
                BRIEF
                + " "
                + HINTS[arm]
                + " "
                + API
                + "\nYour submission:\n"
                + answers[arm, stage_name]
                + "\nIndependent practice check on 256 boards by bit budget. Mean points, fraction matching and full-information upper bound: "
                + json.dumps(checks[arm])
                + "\nRevise, keep or replace the design. Return complete final code and short documentation."
            )
            submit(request(f"rv/{a.block}/{arm}/revision", prompt, 5000, "low"))


if __name__ == "__main__":
    main()
