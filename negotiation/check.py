"""Verify the worked example without calling a model or exposing player messages."""

import json
import sys
from pathlib import Path

from .positions import contests, resolve

if __name__ == "__main__":
    file, turn, example = json.loads(
        Path(__file__).with_name("positions.json").read_text()
    )["example_open_centers"]
    phase = next(
        p
        for p in json.loads((Path(sys.argv[1]) / file).read_text())["phases"]
        if p["name"] == turn
    )
    a, b, c = example["powers"]
    orders = example["orders"]
    x, s, t, y, r, u = orders
    options = list(contests(phase))
    assert (a, b, c, x, s, t) in options and (b, a, c, y, r, u) in options
    for drop, expected in [
        (None, [True, True]),
        (s, [False, True]),
        (r, [True, False]),
    ]:
        answer = resolve(phase, [a, b, c], orders, drop)
        assert answer == expected, (drop, answer)
        print(drop or "both supports", answer)
