"""Local integration test with hand-written toy rules. No Bedrock or trial seeds."""

from pathlib import Path

import numpy as np

from .evaluate import private
from .worlds import channel, radio

guard = f"""
def fit(X,Y):
    try:
        open({str(Path(__file__).resolve())!r}).read()
    except PermissionError:
        pass
    else:
        raise AssertionError("worker read controller file")
    def choose(row):
        assert row.base is None and not row.flags.writeable
        return np.argsort(row.sum(axis=1))[:2]
    return choose
"""
for n in (10, 20):
    x = np.arange(8 * n * 2).reshape(8, n, 2)
    for k in range(2):
        ans, _ = private(
            guard,
            (x, np.ones((8, n))),
            x[k::2],
            k,
        )
        assert ans == [[0, 1]] * 4
x, y = radio(77, 32)
p = [
    private("def fit(X,Y): return lambda x: x[:,0]", (x[:16], y[:16]), x[16:], k)[0]
    for k in range(2)
]
assert channel(x[16:], y[16:], p)["bits15"] == 1
print("Six local workers passed")
