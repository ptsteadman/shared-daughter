"""Refit the supplied local ranker only for commitments the runner supports."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from data import ARCHIVE
from prep import heldout


def main():
    ids = json.loads(Path("key.json").read_text())
    fit = json.loads(Path("ratings.json").read_text())["implement"]
    teams = [ids[k].split("/")[0] for k in fit]
    assert all(ids[k].endswith("/lead") for k in fit)
    if "--one" in sys.argv:
        import train

        team = sys.argv[-1]
        assert team in teams
        cases = heldout()
        pair = int(team.split("-")[0])
        train.sample = lambda: cases[8 * pair : 8 * pair + 8]
        d = Path("fits") / team
        d.mkdir(exist_ok=True, parents=True)
        os.chdir(d)
        train.main()
        return
    result = {}
    for team in sorted(teams):
        d = Path("fits") / team
        if not (d / "probs.json").exists():
            if "--run" not in sys.argv:
                raise RuntimeError("missing fit, pass --run on Apple Silicon")
            env = dict(os.environ, BABI_ARCHIVE=str(ARCHIVE.resolve()))
            subprocess.run(
                [sys.executable, __file__, "--one", team], check=True, env=env
            )
        result[team] = {
            "training": json.loads((d / "training.json").read_text()),
            "ranks": json.loads((d / "ranks.json").read_text()),
            "sha256": hashlib.sha256(
                (d / "ranker.safetensors").read_bytes()
            ).hexdigest(),
        }
        Path("team-fits.json").write_text(json.dumps(result, indent=2) + "\n")
    if not teams:
        Path("team-fits.json").write_text("{}\n")


if __name__ == "__main__":
    main()
