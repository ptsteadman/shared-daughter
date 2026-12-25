"""Local Click pilot. Apply the two CooperBench test patches to separate copies of identical source."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(os.environ.get("BUILD_ROOT", "../bench")).resolve()
TASK = ROOT / "cooper/dataset/pallets_click_task/task2800"
ORIG = ROOT / "click"
PYTHON = ROOT / "env/bin/python"
OUT = Path("runs/build")
FILES = {"core": "src/click/core.py", "shell": "src/click/shell_completion.py"}


def base():
    return {k: (ORIG / v).read_text() for k, v in FILES.items()}


def apply(i):
    with tempfile.TemporaryDirectory(dir=ROOT) as d:
        d = Path(d)
        shutil.copytree(ORIG / "src", d / "src")
        subprocess.run(
            [
                "git",
                "apply",
                "--whitespace=nowarn",
                str(TASK / f"feature{i}/feature.patch"),
            ],
            cwd=d,
            check=True,
        )
        return {k: (d / v).read_text() for k, v in FILES.items()}


def merge(a, b):
    out = {}
    for k, s in base().items():
        with tempfile.TemporaryDirectory(dir=ROOT) as d:
            for file, body in [("a", a[k]), ("b", b[k]), ("origin", s)]:
                Path(d, file).write_text(body)
            p = subprocess.run(
                ["git", "merge-file", "-p", "a", "origin", "b"],
                text=True,
                check=False,
                capture_output=True,
                cwd=d,
            )
            if p.returncode:
                assert p.returncode > 0 and "<<<<<<<" in p.stdout
                return None
            out[k] = p.stdout
    return out


def command(d, argv):
    # Child code has no network, home directory, sibling test tree, or inherited credentials.
    pyroot = Path(sys.executable).resolve().parents[1]
    allowed = [
        d,
        ROOT / "env",
        pyroot,
        Path("/System"),
        Path("/usr"),
        Path("/opt/homebrew"),
        Path("/Library"),
        Path("/dev"),
        Path("/private/etc"),
        Path("/bin"),
    ]
    rules = " ".join(f"(subpath {json.dumps(str(p))})" for p in allowed)
    profile = f'(version 1)(allow default)(deny network*)(deny file-read* (subpath "/Users") (subpath "/private/tmp") (subpath "/private/var/folders"))(allow file-read-metadata)(allow file-read* {rules})(deny file-write*)(allow file-write* (subpath {json.dumps(str(d))}) (literal "/dev/null"))'
    return subprocess.run(
        ["sandbox-exec", "-p", profile, *argv],
        cwd=d,
        env={
            "PATH": "/usr/bin:/bin",
            "TMPDIR": str(d),
            "HOME": str(d),
            "PYTHONPATH": str(d / "src"),
            "PYTHONNOUSERSITE": "1",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
            "VECLIB_MAXIMUM_THREADS": "1",
        },
        text=True,
        check=False,
        capture_output=True,
        timeout=45,
    )


def test(s, i, debug=False):
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        d = Path(tmp)
        for sub in ("src", "tests"):
            shutil.copytree(ORIG / sub, d / sub)
        shutil.copy(ORIG / "pyproject.toml", d)
        if i:
            subprocess.run(
                [
                    "git",
                    "apply",
                    "--whitespace=nowarn",
                    str(TASK / f"feature{i}/tests.patch"),
                ],
                cwd=d,
                check=True,
            )
        for k, v in s.items():
            (d / FILES[k]).write_text(v)
        p = command(
            d,
            [
                str(PYTHON),
                "-B",
                "-m",
                "pytest",
                "-p",
                "no:cacheprovider",
                "-q",
                "tests/test_shell_completion.py",
                "tests/test_context.py",
            ],
        )
        if debug and p.returncode:
            print((p.stdout + p.stderr)[-850:])
        return {
            "pass": p.returncode == 0,
            "status": p.returncode,
            "counts": re.findall(
                r"\d+ (?:passed|failed|errors?|skipped)", p.stdout[-160:]
            ),
        }


def controls():
    sources = {i: apply(i) for i in (1, 2, 6, 7)}
    rows = {}
    rows["base"] = test(base(), 0, True)

    def probe(i):
        return (i, test(base(), i), test(sources[i], i, True))

    with ThreadPoolExecutor(4) as pool:
        for i, a, b in pool.map(probe, sources):
            rows[str(i)] = {"base": a, "reference": b}
    for a, b in [(1, 7), (1, 6), (2, 6)]:
        s = merge(sources[a], sources[b])
        kind = "git"
        if s is None and (a, b) == (1, 7):
            # Positive control only. Preserve patch 7 core and patch 1 context scopes, disable validation during completion.
            s = {
                "core": sources[b]["core"],
                "shell": sources[a]["shell"]
                .replace(
                    'ctx_args["resilient_parsing"] = True',
                    'ctx_args["resilient_parsing"] = True\n    ctx_args["validate_nesting"] = False',
                )
                .replace(
                    "resilient_parsing=True",
                    "validate_nesting=False, resilient_parsing=True",
                ),
            }
            kind = "manual reference integration"
        rows[f"{a}-{b}"] = (
            {
                "kind": kind,
                "checks": [test(s, i) for i in (a, b)],
                "partner_only": [test(sources[b], a), test(sources[a], b)],
            }
            if s
            else None
        )
    assert rows["base"]["pass"]
    for i in sources:
        assert rows[str(i)]["base"]["status"] == 1 and rows[str(i)]["reference"]["pass"]
    for key, r in rows.items():
        if "-" in key:
            assert all(
                test_result["status"] == 1
                and any("failed" in c for c in test_result["counts"])
                for test_result in r["partner_only"]
            )
            assert all(test_result["pass"] for test_result in r["checks"])
    print(rows)
    (OUT / "controls.json").write_text(json.dumps(rows, indent=1) + "\n")


if __name__ == "__main__":
    controls()
