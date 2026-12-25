"""Run from a locally built, loopback-only RCRS checkout. No inference."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SERVER = Path.cwd()
PIN = "565d6d4bf72e4acaed2a3bbacceb9ba29b26e635"


def trial(folder, size, noisy):
    cfg = folder / "config"
    shutil.copytree("maps/test/config", cfg)
    kernel = cfg / "kernel.cfg"
    kernel.write_text(
        kernel.read_text().replace("kernel.timesteps: 300", "kernel.timesteps: 15")
    )
    (cfg / "comms.cfg").write_text("!include comms/very-limited.cfg\n")
    c = cfg / "comms/very-limited.cfg"
    lines = c.read_text().replace("bandwidth: 64", f"bandwidth: {size}")
    if not noisy:
        lines = re.sub(r"(channels\.1\.noise\..*\.use:) yes", r"\1 no", lines)
    c.write_text(lines)
    cp = str(folder) + ":" + str(SERVER) + "/jars/*:" + str(SERVER) + "/lib/*"
    subprocess.run(
        [
            "javac",
            "-proc:none",
            "-cp",
            cp,
            "-d",
            str(folder),
            str(HERE / "RadioProbe.java"),
        ],
        check=True,
    )
    with open(folder / "server", "w") as f, open(folder / "agents", "w") as g:
        processes = []
        try:

            def start(args, file):
                p = subprocess.Popen(
                    ["java", *args],
                    cwd=SERVER / "scripts" if file is g else SERVER,
                    stdout=file,
                    stderr=subprocess.STDOUT,
                )
                processes.append(p)
                return p

            server = start(
                [
                    "-jar",
                    "jars/rcrs-server-launcher.jar",
                    "comprun",
                    "--nogui",
                    "-c",
                    str(cfg),
                    "-l",
                    str(folder / "logs"),
                ],
                f,
            )
            deadline = time.monotonic() + 45
            while "Start your agents" not in (folder / "server").read_text():
                if server.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError("server startup")
                time.sleep(0.1)
            start(
                [
                    "-cp",
                    cp,
                    "-Dlog4j.log.dir=" + str(folder / "logs"),
                    "rescuecore2.LaunchComponents",
                    "RadioProbe*3",
                    "-c",
                    str(cfg / "sample-agents.cfg"),
                ],
                g,
            )
            if server.wait(timeout=55):
                raise RuntimeError("kernel exit")
        finally:
            for p in processes[::-1]:
                if p.poll() is None:
                    p.terminate()
                    p.wait(timeout=10)
    rows = [
        list(map(int, m))
        for m in re.findall(
            r"PROBE (\d+) (\d+) (\d+) (\d+) (\d+)", (folder / "agents").read_text()
        )
        if 6 <= int(m[0]) <= 15
    ]
    assert len({(r[0], r[1]) for r in rows}) == len(rows) == 30, len(rows)
    return {
        "bytes": size,
        "noisy": noisy,
        "peer_packets": sum(r[2] for r in rows),
        "empty": sum(r[3] for r in rows),
        "possible": 60,
        "by_tick": [sum(r[2] for r in rows if r[0] == t) for t in range(6, 16)],
    }


if __name__ == "__main__":
    if subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip() != PIN:
        raise RuntimeError("Wrong server revision")
    subprocess.run(
        [
            "git",
            "apply",
            "--unidiff-zero",
            "--reverse",
            "--check",
            str(HERE / "local.patch"),
        ],
        check=True,
    )
    for mode in sys.argv[1:] or ["64", "128", "noisy"]:
        folder = Path(tempfile.mkdtemp(prefix="radio-"))
        print(folder, file=sys.stderr, flush=True)
        print(
            json.dumps(
                trial(folder, 64 if mode == "noisy" else int(mode), mode == "noisy")
            ),
            flush=True,
        )
