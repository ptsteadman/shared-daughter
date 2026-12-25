"""Refit fixed supervised baseline per accepted team, plus full holdout ranks."""

import json
import os
import subprocess
import sys
from pathlib import Path

from .calls import REPEAT, ROOT


def main():
    from prep import eligible

    out = ROOT / "fits.json"
    if len(sys.argv) > 1:
        import train

        cohort = eligible("test")
        i = int(sys.argv[1])
        train.sample = lambda: cohort if i == -1 else cohort[96 + 8 * i : 104 + 8 * i]
        d = ROOT / ("fit-" + sys.argv[1])
        d.mkdir(exist_ok=True)
        os.chdir(d)
        train.main()
        return
    ratings = json.loads(
        Path(
            "replication", "repeat-ratings.json" if REPEAT else "ratings.json"
        ).read_text()
    )
    teams = json.loads((ROOT / "keys.json").read_text())
    results = {}
    for key in ["-1-all"] + [teams["B" + str(i)].split("/")[0] for i in ratings["fit"]]:
        i = key.split("-")[0] or "-1"
        d = ROOT / ("fit-" + i)
        if not (d / "training.json").exists():
            env = dict(
                os.environ, BABI_ARCHIVE=str(Path(os.environ["BABI_ARCHIVE"]).resolve())
            )
            subprocess.run(
                [sys.executable, "-m", "replication.fit", i], check=True, env=env
            )
        ranks = json.loads((d / "ranks.json").read_text())
        if i == "-1":
            assert all(
                ranks[k] == v
                for k, v in json.loads(Path("routes/ranks.json").read_text()).items()
            )
            (ROOT / "ranks.json").write_text(json.dumps(ranks))
        else:
            results[key] = {
                "ranks": ranks,
                "training": json.loads((d / "training.json").read_text()),
            }
            out.write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
