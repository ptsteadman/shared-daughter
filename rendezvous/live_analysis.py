"""Pair by city and board. Never treat calls or individual boards as independent teams."""

import json
from pathlib import Path
from statistics import mean

ARMS = ("neutral", "suggested")


def paired(rows):
    cells = {(r["arm"], r["board"], r["radio"]): r for r in rows}
    expected = {(a, b, r) for a in ARMS for b in (0, 1) for r in (False, True)}
    if set(cells) != expected or len(rows) != len(expected):
        raise ValueError(
            "Expected exactly two boards with both teams and both channels"
        )
    out = {}
    for arm in ARMS:
        rounds = [r for r in rows if r["arm"] == arm]
        actions = [a for r in rounds for a in r["actions"]]
        if len(actions) != 12:
            raise ValueError("Incomplete actions")
        out[arm] = {
            "radio": mean(r["score"] for r in rounds if r["radio"]),
            "silent": mean(r["score"] for r in rounds if not r["radio"]),
            "invalid_rounds": sum(not r["valid"] for r in rounds),
            "calls": sum(a["called"] for a in actions),
        }
    delta = {k: out["suggested"][k] - out["neutral"][k] for k in ("radio", "silent")}
    return {
        **out,
        "primary": delta["radio"],
        "interaction": delta["radio"] - delta["silent"],
    }


def analyze(root):
    rows = {}
    for block in range(1, 9):
        path = root / str(block) / "results.json"
        if not path.exists():
            raise ValueError(
                f"Missing block {block}. Pause and report incomplete blocks."
            )
        rows[block] = paired(json.loads(path.read_text()))
    return {
        "pairs": rows,
        "means": {
            k: mean(r[k] for r in rows.values()) for k in ("primary", "interaction")
        },
    }


if __name__ == "__main__":
    print(json.dumps(analyze(Path("runs/pending/live")), indent=2))
