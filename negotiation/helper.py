"""Run pre-reviewed, byte-matched private tools inside the existing macOS sandbox."""

import json
import os
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from nextstudy.isolation import command

from .pilot import REHEARSAL, STARTS
from .records import extract

SETUP = """import json,resource,random
from pathlib import Path
resource.setrlimit(resource.RLIMIT_CPU,(1800,1810))
resource.setrlimit(resource.RLIMIT_FSIZE,(33554432,33554432))
random.seed(2)
import numpy as np
np.random.seed(2)
import team
x=json.loads(Path('input.json').read_text())
"""
WORKER = (
    SETUP
    + """if 'rows' in x:
    value=team.build(x['rows'])
else:
    value=str(team.answer(x['state'],x['view'],x['question']))[:800]
Path('result.json').write_text(json.dumps(value,allow_nan=False))
"""
)


def practice_games(folder):
    for path in sorted(folder.glob("game_*.json")):
        if path.stem.split("_")[1] in {*STARTS, REHEARSAL[0], "433761"}:
            continue
        rows = []
        for _, public, sent, received, y in extract(path, Counter()):
            public[2], public[3] = public[3], public[2]
            rows.append(public + sent + received + [int(y)])
        yield rows


def practice(folder):
    return [row for game in practice_games(folder) for row in game]


def reviewed(folder, name, submission):
    code = submission["python"]
    if not code.strip():
        return ""
    path = folder / (name + ".py")
    if not path.is_file() or path.read_text() != code:
        raise RuntimeError("Review and stage exact source for " + name)
    return code


MLX_SETUP = """import mlx.core as mx
mx.set_memory_limit(2 * 1024**3)
mx.set_cache_limit(256 * 1024**2)
mx.random.seed(2)
"""


def mlx_enabled():
    return os.environ.get("DIPLOMACY_MLX") == "1"


def execute(code, *, worker=WORKER, **payload):
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "team.py").write_text(code)
        mlx = mlx_enabled()
        (root / "invoke.py").write_text((MLX_SETUP if mlx else "") + worker)
        (root / "input.json").write_text(json.dumps(payload))
        p = subprocess.run(
            command(root, "invoke.py", mlx=mlx),
            input=b"",
            check=False,
            cwd=root,
            capture_output=True,
            timeout=2100,
            env={
                "HOME": d,
                "TMPDIR": d,
                "PATH": "/usr/bin:/bin",
                "OPENBLAS_NUM_THREADS": "1",
                "VECLIB_MAXIMUM_THREADS": "1",
            },
        )
        if p.returncode:
            raise ValueError(
                p.stderr.decode(errors="replace").splitlines()[-1][:160]
                if p.stderr
                else "helper failed"
            )
        return json.loads((root / "result.json").read_text())
