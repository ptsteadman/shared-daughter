"""Paired readout control and K3-native synthetic vocabulary, scored separately."""

import itertools
import json
import logging
import random
import subprocess
import sys
from pathlib import Path

from data import sample
from run import reader

from .calls import MODEL, REPEAT, ROOT, Log, request


def navigate(live):
    jobs = []
    fixed = Log("fixed", False)
    for x in sample():
        for i, j in [] if REPEAT else itertools.product(range(3), range(2)):
            jobs.append(
                request(
                    f"{x['id']}/{i}/{j}",
                    reader(x, [x["groups"][0][i], x["groups"][1][j]]),
                )
            )
        for arm in ["auto", "advice", "plain", "rule"]:
            jobs.append(
                request(
                    f"{x['id']}/low-{arm}/read",
                    fixed.cache[f"{x['id']}/{arm}/read"]["prompt"],
                    1200,
                    "low",
                )
            )
    random.Random(302).shuffle(jobs)
    Log("navigator", live).stage(jobs)


def native(live):
    base = json.loads(Path("lab/authors.json").read_text())
    log = Log("native", live)
    log.stage(
        [
            request(f"a/{i}", r["prompt"], 1500, "low")
            for i, r in enumerate(base["turns"])
        ]
    )
    d = ROOT / "lab"
    d.mkdir(exist_ok=True)
    base["turns"] = [
        {"prompt": r["prompt"], "reply": log.text(f"a/{i}")}
        for i, r in enumerate(base["turns"])
    ]
    base["model"] = MODEL
    for r in base["turns"]:
        s = r["reply"]
        v = json.loads(s[s.index("[") : s.rindex("]") + 1])
        assert len(v) == 4 and all(len(row) == 3 for row in v)
    (d / "authors.json").write_text(json.dumps(base, ensure_ascii=False, indent=1))
    subprocess.run(
        ["node", str(Path("lab/experiment.mjs").resolve())],
        cwd=d,
        check=True,
        stdout=subprocess.DEVNULL,
    )
    jobs = []
    for name in ("student-", ""):
        cases = json.loads((d / (name + "cases.json")).read_text())
        old = json.loads(Path("lab/" + name + "decisions.json").read_text())["results"]
        for v in old:
            t, i, cond = v["t"], v["i"], v["condition"]
            values = cases[t]["reports"][i][cond]
            p = (
                v["prompt"].splitlines()[0]
                + "\n"
                + "\n".join(
                    f"{k} {event} {float(f'{val:.2f}'):g}"
                    for k, event, val in zip("ABCD", base["events"], values)
                )
            )
            jobs.append(request(f"{name or 'table'}/{t}/{i}/{cond}", p))
    random.Random(500).shuffle(jobs)
    log.stage(jobs)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    for stage in sys.argv[1:]:
        if stage in ["navigate", "native"]:
            globals()[stage]("--run" in sys.argv)
