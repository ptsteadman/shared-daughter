# CooperBench controls on macOS

This local pilot uses the two pytest modules named in the [Click runner](https://github.com/cooperbench/CooperBench/blob/5dc92519f5970f441063af6370fd46c52fc7cb6f/dataset/pallets_click_task/task2800/run_tests.sh). It has no inference or agent execution. It is a subset check, outside the official container and leaderboard. See [design](../guides/cooperative-build.md).

From this repository root, use a fresh working directory for the checkouts. Requirements include Git, Python 3.12, NumPy for the smoke test, and macOS sandbox-exec for the pytest child. Use the same Python distribution for both environments. Recorded versions were Python 3.12.11 and pytest 9.2.0.

```sh
export BUILD_ROOT="$(mktemp -d /private/tmp/joint.XXXXXX)"
git clone https://github.com/cooperbench/CooperBench "$BUILD_ROOT/cooper"
git -C "$BUILD_ROOT/cooper" checkout --detach 5dc92519f5970f441063af6370fd46c52fc7cb6f
git clone https://github.com/pallets/click "$BUILD_ROOT/click"
git -C "$BUILD_ROOT/click" checkout --detach d8763b93021c416549b5f8b4b5497234619410db
python3.12 -m venv "$BUILD_ROOT/env"
"$BUILD_ROOT/env/bin/python" -m pip install pytest==9.2.0 pytest-mock==3.17.0 pytest-xdist==3.9.0
python3.12 -m joint.check
python3.12 -m joint.practice
python3.12 -m joint.plan
```

Each test suite runs in its own temporary copy of the same source with the corresponding test patch, no network, stripped environment, and restricted filesystem access. This is for the pinned references only. It is insufficient for executing untrusted agent code. The manual reference for 1 + 7 is explicitly constructed in check.py. Never give that resolution to solvers. Counts for different suites overlap.

Practice uses only the two feature descriptions from each non-Click pair to predict whether upstream reference patches conflict. That proxy can disagree with actual coordination quality. The numerical smoke test verifies a fit is possible. It provides no evidence that a predictor helps. For a future multi-repository evaluation regenerate practice with every test repository excluded.
