"""Verify the optional-tool block without inference. Only use reviewed code in a disposable folder."""

import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from .live import city, resource, run, view
from .live_analysis import paired

ARCHIVE = Path(__file__).with_name("live-pilot")


def summarize(records, results):
    assert len(records) % 2 == 0
    requests = {}
    for before, after in zip(records[::2], records[1::2], strict=True):
        assert before["job"] == after["job"] and before["reserved"] >= after["usd"]
        key = after["job"]["key"]
        assert key not in requests
        requests[key] = after
    out = {
        "calls": len(requests),
        "usd": round(sum(r["usd"] for r in requests.values()), 9),
        "teams": {},
    }
    for arm in ["neutral", "suggested"]:
        rounds = [r for r in results if r["arm"] == arm]
        actions = [a for r in rounds for a in r["actions"]]
        assert all(r["valid"] for r in rounds)
        tool_calls = sum(a["called"] for a in actions)
        assert tool_calls == sum(
            k.startswith(f"live/0/{arm}/board/") and k.endswith("/after")
            for k in requests
        )
        out["teams"][arm] = {
            "decisions": len(actions),
            "tool_calls": tool_calls,
            "radio": [r["score"] for r in rounds if r["radio"]],
            "silent": [r["score"] for r in rounds if not r["radio"]],
        }
    return out


def verify():
    records = list(map(json.loads, (ARCHIVE / "ledger.jsonl").read_text().splitlines()))
    expected = json.loads((ARCHIVE / "results.json").read_text())
    by_key = {r["job"]["key"]: r for r in records[1::2]}

    def replay(job):
        row = by_key.pop(job["key"])
        assert job == row["job"]
        return row["answer"]

    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for path in ARCHIVE.glob("*.py"):
            shutil.copy(path, folder)
        actual = run(0, "play", folder, replay, 2)
        assert expected == actual and not by_key
        for path in folder.glob("*-*.json"):
            assert json.loads(path.read_text()) == json.loads(
                (ARCHIVE / path.name).read_text()
            )
        # After scoring, compare an unrequested tool with actual choices on the exact packets.
        training, _, test = city(0)
        _, tool, _ = resource(
            folder,
            "suggested",
            "final",
            next(
                r["answer"]
                for r in records[1::2]
                if r["job"]["key"] == "live/0/suggested/final"
            ),
            training,
        )
        for row in actual:
            if row["arm"] != "suggested" or not row["radio"]:
                continue
            board = tuple(x[row["board"]] for x in test)
            first, second, *choices = row["actions"]
            packets = [first["value"], second["value"]]
            for a in choices:
                q = view(board, a["role"], "choose", True, packets)
                answer = tool({**q, "question": "Which site?"})
                assert not a["called"] and int(answer) == a["value"] - 1
    assert paired(actual)["primary"] == -8
    summary = summarize(records, actual)
    assert summary == json.loads((ARCHIVE / "summary.json").read_text())
    return summary


if __name__ == "__main__":
    print(verify())
