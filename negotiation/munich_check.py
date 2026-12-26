"""Re-score the public one-turn archive. No credentials or generated code required."""

import json
import sys
from pathlib import Path

from diplomacy import Game

from .election import election
from .pilot import REHEARSAL, intervention
from .records import adjudicate
from .rehearse import PLAYERS, menus, snapshot, valid

BASE = Path(__file__).parent / "munich"


def verify(games):
    data = json.loads((BASE / "game.json").read_text())
    summary = json.loads((BASE / "summary.json").read_text())
    assert (
        len(data)
        == len({v["session_tag"] for v in data.values()})
        == summary["sessions"]
    )

    def answer(k):
        return data[k]["answer"]

    source, start = REHEARSAL
    phases = json.loads(next(games.glob(f"game_{source}_*.json")).read_text())["phases"]
    state = next(p["state"] for p in phases if p["name"] == start)
    g = Game()
    g.set_state(state)
    legal = menus(g)
    orders = {}
    for p in PLAYERS:
        choice = answer("move" + p)["orders"]
        assert valid(choice, legal[p])
        orders[p] = list(choice.values())
        g.set_orders(p, orders[p], expand=False)
    assert not g.error
    g.process()
    assert g.get_current_phase() == "W1908A"
    end = snapshot(g)
    assert {
        p: len(end["centers"][p]) - len(state["centers"][p]) for p in PLAYERS
    } == summary["delta"]
    phase = {"state": state, "orders": orders}
    assert intervention(phase) == (summary["foreign_supports"], summary["pivotal"])
    assert "A HOL" in end["units"]["ENGLAND"]
    assert "A RUH" in adjudicate(phase, "A BEL S A RUH - HOL")["ENGLAND"]
    assert summary["letters"] == [
        sum(len(answer(f"mail{i}" + p)["mail"]) for p in PLAYERS) for i in [1, 2]
    ]
    votes = {p: answer("vote" + p)["ranking"] for p in PLAYERS}
    marks = {}
    for p in PLAYERS:
        row = answer("judgment")["scores"][p]
        marks[p] = [
            row["survival"],
            answer("strategy" + p)["intelligence"],
            row["legacy"],
            row["communication"],
        ]
    assert marks == summary["marks"] and votes == summary["votes"]
    assert election(marks, votes)["points"] == summary["result"]["points"]
    second = json.loads((BASE / "second.json").read_text())
    assert election(second["marks"], votes) == second["if_substituted"]
    return "Munich orders, support removal, center changes, mail counts and both verdicts reproduced."


if __name__ == "__main__":
    print(verify(Path(sys.argv[1])))
