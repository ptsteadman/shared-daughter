"""Run from a fresh directory only after review. Receives one side, no scoring key."""

import json
import resource
import time
from pathlib import Path

import numpy as np

resource.setrlimit(resource.RLIMIT_CPU, (1800, 1810))
resource.setrlimit(resource.RLIMIT_FSIZE, (8 * 1024**2, 8 * 1024**2))
np.random.seed(218)
# Files present here contain only training material and one shuffled set of observations.
import importlib.util

spec = importlib.util.spec_from_file_location("policy", "policy.py")
policy = importlib.util.module_from_spec(spec)
policy.np = np
spec.loader.exec_module(policy)
with np.load("practice.npz", allow_pickle=False) as d:
    x, y = d["X"], d["Y"]
x.flags.writeable = y.flags.writeable = False
t = time.process_time()
choose = policy.fit(x, y)
elapsed = time.process_time() - t


def one(row):
    row = row.copy()
    row.flags.writeable = False
    return np.asarray(choose(row)).tolist()


answers = [one(row) for row in np.load("private.npy", allow_pickle=False)]
Path("result.json").write_text(
    json.dumps({"cpu": elapsed, "answers": answers}, allow_nan=False)
)
