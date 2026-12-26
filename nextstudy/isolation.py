"""Run reviewed NumPy tools with no repository, simulator or network access."""

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def command(work, script, *args, mlx=False):
    if sys.platform != "darwin":
        raise RuntimeError("Use the reviewed macOS execution environment")
    work = work.resolve()
    numpy = Path(np.__file__).resolve().parent
    python = Path(sys.executable).resolve()
    runtime = Path(sys.base_prefix).resolve()
    allowed = [
        work,
        numpy,
        runtime,
        Path("/System/Library"),
        Path("/usr/lib"),
        Path("/usr/share/zoneinfo"),
    ]
    if mlx:
        package = numpy.parent / "mlx"
        if (
            not package.is_dir()
            or package.is_symlink()
            or package.resolve().parent != numpy.parent
        ):
            raise RuntimeError("Install MLX alongside NumPy in an external environment")
        allowed.append(package)
    if any(ROOT.is_relative_to(p) or p.is_relative_to(ROOT) for p in allowed):
        raise RuntimeError(
            "Keep the checkout separate from runtime and scratch folders"
        )
    trees = " ".join(f"(subpath {json.dumps(str(p))})" for p in allowed)
    profile = f"""(version 1)
    (allow default)
    (deny network*)
    (deny process-fork)
    (deny process-exec)
    (deny file-read*)
    (allow file-read* {trees} (literal {json.dumps(str(numpy.parent))}) (literal {json.dumps(str(python))})
        (literal "/dev/null") (literal "/dev/urandom") (literal "/dev/random"))
    (deny file-write*)
    (allow file-write* (subpath {json.dumps(str(work))}) (literal "/dev/null"))
    """
    # Start only the trusted interpreter and standard library before sealing the
    # process. Isolated mode skips site hooks, the current directory and PYTHONPATH.
    start = """
import ctypes, runpy, sys
lib = ctypes.CDLL("/usr/lib/libsandbox.dylib")
error = ctypes.c_char_p()
if lib.sandbox_init(sys.argv[1].encode(), 0, ctypes.byref(error)):
    raise SystemExit(error.value or "sandbox unavailable")
sys.path.extend([sys.argv[2], "."])
sys.argv = sys.argv[3:]
runpy.run_path(sys.argv[0],run_name="__main__")
"""
    return [str(python), "-ISB", "-c", start, profile, str(numpy.parent), script, *args]
