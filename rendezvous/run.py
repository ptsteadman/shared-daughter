"""Score manually reviewed submissions on separate validation and evaluation boards."""

import argparse
import json
import subprocess
from pathlib import Path

from .game import BITS, sample, trial
from .prepare import OUT


def data(block, validation):
    seed = 800 if block == 0 else 87000 + block * 3
    return sample(seed, 4096, seed + 2), sample(
        seed + 100000 if validation else seed + 1, 256 if validation else 1024, seed + 2
    )


def load(folder, arm, stage):
    key = f"rv/{folder.name}/{arm}/{stage}"
    answer = next(
        r["answer"]
        for r in map(json.loads, (folder / "ledger.jsonl").read_text().splitlines())
        if "answer" in r and r["job"]["key"] == key
    )
    code = (folder / f"{arm}-{stage}.py").read_text()
    if code.strip() not in answer:
        raise ValueError("Review exact submitted code")
    return code


def controls(block):
    practice, test = data(block, False)
    code = Path(__file__).with_name("fixed.py").read_text()
    assert code.count("LEARN = False") == 1
    return {
        kind: {str(b): trial(source, practice, test, b) for b in BITS}
        for kind, source in [
            ("fixed", code),
            ("table", code.replace("LEARN = False", "LEARN = True")),
        ]
    }


def score_block(block, validation, folder):
    practice, test = data(block, validation)
    out = {}
    for arm in ["neutral", "suggested"]:
        stage = "code" if validation else "revision"
        results = {}
        try:
            code = load(folder, arm, stage)
        except (FileNotFoundError, ValueError):
            if not (folder / f"{arm}-{stage}.reject").exists():
                raise
            code = None
        seed = 800 if block == 0 else 87000 + block * 3
        other = sample(seed + 200000, 4096, seed + 2)
        conditions = [(str(bits), bits, practice, practice) for bits in BITS]
        if not validation:
            for name, left, right in [
                ("BB", other, other),
                ("AB", practice, other),
                ("BA", other, practice),
            ]:
                for bits in (0, 8):
                    conditions.append((name + str(bits), bits, left, right))
        for label, bits, left, right in conditions:
            if code is None:
                results[label] = {"mean": 0, "agreement": 0, "invalid": True}
                continue
            try:
                results[label] = trial(code, left, test, bits, second=right)
            except (ValueError, TypeError, subprocess.SubprocessError) as error:
                results[label] = {
                    "mean": 0,
                    "agreement": 0,
                    "error": type(error).__name__,
                }
        print(arm, results, flush=True)
        out[arm] = results
    if not validation:
        out.update(controls(block))
    (folder / ("validation.json" if validation else "scores.json")).write_text(
        json.dumps(out, indent=2) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--block", type=int, choices=range(27), required=True)
    p.add_argument("--validate", action="store_true")
    a = p.parse_args()
    score_block(a.block, a.validate, OUT / str(a.block))
