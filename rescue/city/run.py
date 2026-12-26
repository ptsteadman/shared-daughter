"""From the temporary RCRS checkout, run a fresh Montreal trajectory."""

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

root = Path.cwd()


def city(name, seed, mode, steps=150, ms=200, port=27931):
    folder = root.parent / name
    folder.mkdir()
    cfg = folder / "config"
    shutil.copytree("maps/montreal/config", cfg)

    def change(name, old, new):
        p = cfg / name
        assert old in p.read_text()
        p.write_text(p.read_text().replace(old, new))

    change("kernel.cfg", "kernel.timesteps: 270", f"kernel.timesteps: {steps}")
    change("kernel.cfg", "think-time: 1000", f"think-time: {ms}")
    change("common.cfg", "random.seed: 3", f"random.seed: {seed}")
    change("score.cfg", "rescuecore2.standard.score.RSL21ScoreFunction", "CityScore")
    change("common.cfg", "kernel.port: 27931", f"kernel.port: {port}")
    dispatch = mode in ("fixture", "neutral", "suggested")
    city_map = root / "maps/montreal/map"
    relay = mode in ("relay", "blind")
    if relay:
        from scenario import stage

        city_map = stage(city_map, folder)
        change(
            "collapse.cfg",
            "collapse.create-road-blockages: true",
            "collapse.create-road-blockages: false",
        )
        change("comms/comms-01-full.cfg", "bandwidth: 4000", "bandwidth: 64")
        if mode == "blind":
            with open(cfg / "comms/comms-01-full.cfg", "a") as f:
                f.write(
                    "\ncomms.channels.1.noise.output.dropout.use: yes\ncomms.channels.1.noise.output.dropout.p: 1.0\n"
                )
    elif dispatch:
        change("kernel.cfg", "kernel.TimedCommandCollector", "DecisionClock")
        change("comms/comms-01-full.cfg", "bandwidth: 4000", "bandwidth: 64")
    elif mode == "muted":
        with (cfg / "comms/comms-01-full.cfg").open("a") as file:
            file.write(
                "\ncomms.channels.1.noise.output.dropout.use: yes\ncomms.channels.1.noise.output.dropout.p: 1.0\n"
            )
    elif mode not in ("idle", "full"):
        change(
            "comms/comms-01-full.cfg", "bandwidth: 4000", "bandwidth: " + str(int(mode))
        )
    with open(folder / "server", "w") as f, open(folder / "agents", "w") as g:
        processes = []

        def start(args, file, cwd):
            p = subprocess.Popen(
                ["java", "-Xmx3g", *args],
                cwd=cwd,
                env={
                    k: os.environ[k]
                    for k in ("PATH", "JAVA_HOME", "TMPDIR", "LANG")
                    if k in os.environ
                },
                stdout=file,
                stderr=subprocess.STDOUT,
            )
            processes.append(p)
            return p

        try:
            if mode in ("neutral", "suggested"):
                from radio_team import prepare_workers

                prepare_workers(mode)
            launcher = start(
                [
                    "-jar",
                    "jars/rcrs-server-launcher.jar",
                    "comprun",
                    "--nogui",
                    "-m",
                    str(city_map),
                    "-c",
                    str(cfg),
                    "-l",
                    str(folder / "logs"),
                ],
                f,
                root,
            )
            deadline = time.monotonic() + 100
            while "Start your agents" not in (folder / "server").read_text():
                if launcher.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError("server startup")
                time.sleep(0.2)
            if mode == "idle" or relay:
                agent = start(
                    [
                        "-cp",
                        "../jars/*:../lib/*",
                        "rescuecore2.LaunchComponents",
                        "Relay*39" if relay else "Idle*39",
                        "-c",
                        str(cfg / "sample-agents.cfg"),
                    ],
                    g,
                    root / "scripts",
                )
            else:
                shutil.copytree(
                    root.parent / "responders/config", folder / "config-adf"
                )
                team = folder / "adf"
                team.mkdir()
                shutil.copytree(folder / "config-adf", team / "config")
                if dispatch:
                    modules = team / "config/module.cfg"
                    modules.write_text(
                        modules.read_text()
                        .replace(
                            "DefaultTacticsAmbulanceTeam.Search : sample_team.module.complex.SampleSearch",
                            "DefaultTacticsAmbulanceTeam.Search : city.Explore",
                        )
                        .replace(
                            "DefaultTacticsAmbulanceTeam.HumanDetector : sample_team.module.complex.SampleHumanDetector",
                            "DefaultTacticsAmbulanceTeam.HumanDetector : city.Dispatch",
                        )
                    )
                agent = start(
                    [
                        "-cp",
                        str(root.parent / "cityclasses")
                        + ":"
                        + (root.parent / "classpath").read_text(),
                        "adf.core.Main",
                        "adf.impl.DefaultLoader",
                        "-all",
                        "-s",
                        f"localhost:{port}",
                    ],
                    g,
                    team,
                )
            deadline = time.monotonic() + 170 + steps * (ms / 1000 + 2)
            while launcher.poll() is None:
                if dispatch:
                    logs = folder / "logs"
                    for pause in logs.glob("pause*"):
                        t = pause.name[5:]
                        resume = logs / ("resume" + t)
                        if resume.exists():
                            continue
                        for _ in range(120):
                            views = sorted(logs.glob(t + "-*.view"))
                            if len(views) == 12:
                                break
                            time.sleep(0.05)
                        print("views", t, len(views), flush=True)
                        if len(views) != 12:
                            raise RuntimeError("missing dispatcher")
                        if mode == "fixture":
                            for view in views:
                                view.with_suffix(".packet").write_text("probe")
                            (logs / ("send" + t)).touch()
                            for _ in range(200):
                                if (logs / ("heard" + t)).exists():
                                    break
                                time.sleep(0.025)
                            for view in views:
                                assert (
                                    len(
                                        view.with_suffix(".heard")
                                        .read_text()
                                        .splitlines()
                                    )
                                    == 11
                                )
                                view.with_suffix(".choice").write_text("0")
                        else:
                            from radio_team import decide

                            decide(views, mode)
                        resume.touch()
                if (
                    agent.poll() is not None
                    and "Timestep 1 complete"
                    not in (folder / "logs/kernel.log").read_text()
                ):
                    raise RuntimeError("agents died")
                if time.monotonic() > deadline:
                    raise RuntimeError("wall time")
                time.sleep(0.5)
            if launcher.returncode:
                raise RuntimeError("kernel exit")
        finally:
            for p in processes[::-1]:
                if p.poll() is None:
                    p.terminate()
                    try:
                        p.wait(timeout=12)
                    except subprocess.TimeoutExpired:
                        p.kill()
                        p.wait()
            if mode in ("neutral", "suggested"):
                from radio_team import finish_workers

                finish_workers()
    print(name, mode, seed, flush=True)


if __name__ == "__main__":
    city(sys.argv[1], int(sys.argv[2]), sys.argv[3], *map(int, sys.argv[4:]))
