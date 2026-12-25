"""Repeat grade checks using the standard library, without cloud calls."""

import json
from collections import Counter
from pathlib import Path

from data import sample
from run import logs, route

c = logs()
assert len(c) == len({x["key"] for x in c}) == 864
bykey = {r["key"]: r for r in c}
for m in ("plain", "advice", "auto", "rule", "all"):
    rr = [r for r in c if r["key"].split("/")[1] == m]
    outcomes = Counter()
    for x in sample():
        r = bykey[f"{x['id']}/{m}/read"]
        got = set(x["support"]).issubset(r["indices"])
        success = route(r) == x["answer"]
        outcomes["received"] += got
        outcomes["correct"] += success
        outcomes["grounded"] += success and got
    print(
        m, dict(outcomes), "calls", len(rr), "tokens", sum(sum(r["tokens"]) for r in rr)
    )
cross = [json.loads(s) for s in Path("cross.jsonl").read_text().splitlines()]
assert len(cross) == len({x["key"] for x in cross}) == 384
print("cross tokens", sum(sum(r["tokens"]) for r in cross))
for x in c + cross:
    assert set(x) <= {"key", "prompt", "indices", "model", "response", "tokens", "stop"}
