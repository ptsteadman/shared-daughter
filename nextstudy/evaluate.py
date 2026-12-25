"""Use only source files manually reviewed and staged for this study."""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from .collect import OUT
from .plan import WAVES, designs, review_cases
from .worlds import channel, dataset, offers


def private(code, practice, views, seed):
    with tempfile.TemporaryDirectory() as folder:
        d = Path(folder).resolve()
        (d / "policy.py").write_text(code)
        shutil.copy(Path(__file__).with_name("worker.py"), d)
        np.savez(d / "practice.npz", X=practice[0], Y=practice[1])
        order = np.random.default_rng(seed).permutation(len(views))
        np.save(d / "private.npy", views[order])
        if sys.platform != "darwin":
            raise RuntimeError("Use the reviewed macOS execution environment")
        paths = [
            d,
            Path(sys.prefix).resolve(),
            Path(sys.base_prefix).resolve(),
            Path("/opt/homebrew"),
            Path("/System"),
            Path("/usr"),
            Path("/Library"),
            Path("/dev"),
            Path("/private/etc"),
        ]
        reads = " ".join(f"(subpath {json.dumps(str(p))})" for p in paths)
        profile = f'(version 1)(allow default)(deny network*)(deny file-read* (subpath "/Users") (subpath "/private/tmp") (subpath "/private/var/folders") (subpath {json.dumps(str(Path.cwd().resolve()))}))(allow file-read-metadata)(allow file-read* {reads})(deny file-write*)(allow file-write* (subpath {json.dumps(str(d))}) (literal "/dev/null"))'
        subprocess.run(
            ["sandbox-exec", "-p", profile, sys.executable, "-I", "-B", "worker.py"],
            cwd=d,
            check=True,
            timeout=2100,
            env={
                "HOME": str(d),
                "TMPDIR": str(d),
                "PATH": "/usr/bin:/bin",
                "OPENBLAS_NUM_THREADS": "1",
                "VECLIB_MAXIMUM_THREADS": "1",
            },
            stdout=subprocess.DEVNULL,
        )
        data = json.loads((d / "result.json").read_text())
        if len(data["answers"]) != len(order):
            raise ValueError("wrong number of answers")
        return [data["answers"][i] for i in np.argsort(order)], data["cpu"]


def score(code, task, wave, shuffle=False, run=private):
    x, y, _ = dataset(task, wave, True)
    rng = np.random.default_rng(900 + wave)
    perm = rng.permutation(len(x))
    train = (x[perm], y[rng.permutation(len(y)) if shuffle else perm])
    test, labels, games = dataset(task, wave)
    answers = []
    times = []
    for k in [0, 1]:
        result, cpu = run(
            code, train, test if task == "radio" else test[k::2], 118 + k + wave * 100
        )
        answers.append(result)
        times.append(cpu)
    outcome = (
        channel(test, labels, answers) if task == "radio" else offers(games, answers)
    )
    return {
        "metrics": outcome,
        "cpu": times,
        "decisions": hashlib.sha256(json.dumps(answers).encode()).hexdigest(),
    }


def verdicts(wave, log):
    out = []
    for j, proposal, best in review_cases(wave):
        r = log[j["key"]]
        if r["job"] != j:
            raise ValueError("log mismatch")
        s = r["answer"].strip().rstrip(".")
        _, _, i, better, first, tone = j["key"].split("/")
        other = next(
            k
            for k in map(int, re.findall(r"Split (\d+):", j["prompt"]))
            if k != proposal
        )
        out.append(
            {
                "case": int(i),
                "tone": tone,
                "better": int(better),
                "first": int(first),
                "accepted": s == str(proposal),
                "correct": s == str(best),
                "valid": s in [str(proposal), str(other)],
            }
        )
    return out


def evaluate(wave, module):
    records = [json.loads(s) for s in (OUT / "ledger.jsonl").read_text().splitlines()]
    log = {r["job"]["key"]: r for r in records if "usage" in r}
    if module == "review":
        return verdicts(wave, log)
    jobs = [j for j in designs(wave) if ("/radio/" in j["key"]) == (module == "radio")]
    results = {}
    for j in jobs:
        key = j["key"]
        if log[key]["job"] != j:
            raise ValueError("log mismatch")
        _, task, arm, _ = key.split("/")
        src = OUT / "reviewed" / (key + ".py")
        if not src.is_file():
            reason = src.with_suffix(".reject").read_text().strip()
            if not reason:
                raise ValueError("missing exclusion reason")
            results[key] = {"failed": reason}
            continue
        code = src.read_text()
        if not code.strip() or code.strip() not in log[key]["answer"]:
            raise ValueError("unmatched submission")
        results[key] = {"source": hashlib.sha256(code.encode()).hexdigest()}
        for mode in ["true"] if arm == "fixed" else ["true", "shuffled"]:
            try:
                results[key][mode] = score(code, task, wave, mode == "shuffled")
            except (
                subprocess.SubprocessError,
                ValueError,
                TypeError,
                FileNotFoundError,
            ) as e:
                results[key][mode] = {"failed": type(e).__name__}
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("wave", type=int, choices=WAVES)
    p.add_argument("module", choices=["core", "radio", "review"])
    a = p.parse_args()
    output = OUT / f"{a.module}-{a.wave}.json"
    if output.exists():
        raise FileExistsError(output)
    results = evaluate(a.wave, a.module)
    with output.open("x") as f:
        json.dump(results, f)
