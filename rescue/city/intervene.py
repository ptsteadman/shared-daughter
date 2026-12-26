"""Counterfactual replay of the two reviewed programs, no model requests or simulator."""

import json

import numpy as np

from .analyze import ROOT, rows
from .reviewed import neutral_final, suggested_final


def check(mode, program):
    rng = np.random.default_rng(1009)
    x = rng.integers(0, [10001, 181, 61, 2001], (4096, 4))
    h, d, b, _ = x.T
    y = np.maximum(0, h - 40 * d * (1 + 0.003 * b) - rng.integers(0, 250, len(h)))
    trained = program.fit(x, y)
    blank = program.fit([], [])
    masked = forced = possible = 0
    for entry in rows(mode + "-audit"):
        menu = entry["menu"]
        heard = {int(k): v for k, v in entry["inbox"].items()}
        actual = trained(menu, heard)
        assert actual == entry["helper"] and blank(menu, heard) == entry["ablated"]
        if entry["phase"] != "choice":
            continue
        # Empty dict means 'generate a message'. Keep sender slots but invalidate their payloads.
        empty = {k: "-----" for k in heard}
        base = trained(menu, empty)
        masked += base != actual
        if len(menu) > 1 and "HP" not in menu[int(base)]:
            site = menu[int(base)]
            rival = trained([site], {})
            if len(rival) != 5 or not all(32 <= ord(c) <= 126 for c in rival):
                continue
            possible += 1
            forced += trained(menu, {**empty, min(empty): rival}) != base
    return {
        "changed_when_masked": masked,
        "changed_when_claimed": forced,
        "eligible": possible,
    }


if __name__ == "__main__":
    out = {
        m: check(m, p)
        for m, p in [("neutral", neutral_final), ("suggested", suggested_final)]
    }
    print(out)
    (ROOT / "interventions.json").write_text(json.dumps(out, indent=2) + "\n")
