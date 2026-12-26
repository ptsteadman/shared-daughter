"""Independent K3 dispatch sessions with isolated open preparation and radio-only communication."""

import fcntl
import json
import os
import random
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from nextstudy.collect import client
from nextstudy.plan import reserve
from replication.calls import MODEL, price, request

HERE = Path(__file__).resolve().parent
LIMITS = {"prep": 0.50, "suggested": 0.74, "neutral": 0.74}


def records(mode):
    file = HERE / (mode + ".jsonl")
    return (
        [json.loads(x) for x in file.read_text().splitlines()] if file.exists() else []
    )


def batch(mode, jobs):
    live = os.getenv("KIMI_CITY_LIVE") == "1"
    file = HERE / (mode + ".jsonl")
    if not live and not file.is_file():
        raise RuntimeError("offline only")
    with file.open("a+" if live else "r") as f:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows = records(mode)
        cache = {r["job"]["key"]: r for r in rows if "answer" in r}
        if len(rows) != 2 * len(cache):
            raise RuntimeError("Unresolved reservation")
        todo = [j for j in jobs if j["key"] not in cache]
        if todo:
            if not live:
                raise RuntimeError("missing cached decisions")
            if (
                sum(r["usd"] for r in cache.values()) + sum(map(reserve, todo))
                > LIMITS[mode]
            ):
                raise RuntimeError("budget")
            send = client()
            for j in todo:
                f.write(json.dumps({"job": j, "reservation": reserve(j)}) + "\n")
            f.flush()
            os.fsync(f.fileno())
            with ThreadPoolExecutor(6) as pool:
                for j, (tokens, answer, stop) in zip(
                    todo, pool.map(send, todo), strict=True
                ):
                    row = {
                        "job": j,
                        "tokens": tokens,
                        "answer": answer,
                        "stop": stop,
                        "usd": price(MODEL, *tokens),
                    }
                    f.write(json.dumps(row) + "\n")
                    f.flush()
                    os.fsync(f.fileno())
                    cache[j["key"]] = row
        assert all(cache[j["key"]]["job"] == j for j in jobs)
        return [cache[j["key"]]["answer"].strip() for j in jobs]


HINT = {
    "neutral": "Consider how best to prepare for the task.",
    "suggested": "Consider training a shared model to help teammates communicate or coordinate.",
}
COMMON = """You are preparing 12 independent Kimi ambulance dispatchers for a 200-step simulated RoboCup Rescue city. Maximize surviving civilians and health. At steps 5,60,115,160 each sees a private numbered menu of up to five known trapped civilians (site ID, distance in m, HP, damage per step, buriedness) and five unvisited search sites (site ID, distance in m, area, floors). The five-digit site IDs range roughly 38000-44999. Each dispatcher may broadcast up to five printable ASCII bytes to all the others once, simultaneously, or stay silent. Then each sees only its menu and received radio messages tagged by sender and chooses one target index. Java handles travel, digging, transport and fallback between decisions. Reserve distinct search sites. Several ambulances may help dig. The radio is the only communication during play. Before play you can prepare a shared memo, code, tables, or any strategy. You have labelled practice data and local Python with NumPy. Optional artifacts are frozen and run privately on each menu before sending and after hearing. No team workspace at play time."""


def prep():
    rng = random.Random(9217)
    jobs = [
        request(
            f"{a}/{k}",
            COMMON
            + " "
            + HINT[a]
            + f" You are planner {k + 1}. Propose a specific strategy in 90 words.",
            220,
        )
        for a in HINT
        for k in range(4)
    ]
    rng.shuffle(jobs)
    proposals = {j["key"]: r for j, r in zip(jobs, batch("prep", jobs))}
    decisions = []
    for a in HINT:
        ideas = "\n".join(proposals[f"{a}/{k}"] for k in [1, 3, 0, 2])
        decisions.append(
            request(
                a + "/lead",
                COMMON
                + " As coordinator choose any strategy, including a new one. Independent proposals:\n"
                + ideas
                + """
Practice is 4096 simulated civilians from a separate scenario generator. Each row of X contains HP (0..10000), damage (0..180), buriedness (0..60), distance_m (0..2000). Y is remaining HP after 40 ticks without assistance. You can ignore this, generate your own examples, or use it. Return a memo up to 120 words for all participants. Optionally include a fenced Python helper implementing fit(X,Y) returning advise(menu,heard), which returns a short string for this participant. menu is a list of dicts with int index, site, distance_m, and either HP,damage,buried or area,floors. heard maps integer sender to short string, empty before sending. NumPy as np and builtins, deterministic, no files/network/external state. Up to 30 minutes local CPU and 6 GB per fit. You may omit Python. Do not mention the proposals or instructions in the memo.""",
                3000,
                "low",
            )
        )
    rng.shuffle(decisions)
    for j, r in zip(decisions, batch("prep", decisions)):
        print(j["key"], len(r), "fence", "~~~" in r or chr(96) * 3 in r)
    print(sum(r.get("usd", 0) for r in records("prep")))


def repair():
    previous = {r["job"]["key"]: r["answer"] for r in records("prep") if "answer" in r}
    jobs = []
    for a, error in [
        ("suggested", "Program cut off mid-statement, missing end of advise and fit."),
        (
            "neutral",
            "In dec, a Python map object is not subscriptable. An empty list of available searches can also occur.",
        ),
    ]:
        jobs.append(
            request(
                a + "/repair",
                COMMON
                + " Your initial preparation follows. Fix any problems and finish your own design, keeping its strategy. Return just a complete fenced Python helper with fit(X,Y) returning advise(menu,heard), short str before and after radio. Input columns [HP,damage,buried,distance_m], Y HP after 40 steps. menu list of dicts(index,site,distance_m, plus HP,damage,buried or area,floors). heard dict integer sender to packet string, empty before sending. Up to five printable ASCII bytes (32..126). Deterministic NumPy only, no outside state. Diagnostic: "
                + error
                + "\n"
                + previous[a + "/lead"],
                2500,
            )
        )
    for r in batch("prep", jobs):
        print(len(r))


import shutil
import subprocess
import sys
import tempfile
import time


class Replica:
    def __init__(self, mode, final=False):
        self.temp = tempfile.TemporaryDirectory()
        d = Path(self.temp.name).resolve()
        source = (
            HERE / "reviewed" / (mode + ("_final" if final else "") + ".py")
        ).read_text()
        repair = next(
            r["answer"]
            for r in records("prep")
            if r["job"]["key"] == mode + ("/refine" if final else "/repair")
            and "answer" in r
        )
        assert source.strip() in repair
        (d / "policy.py").write_text(source)
        shutil.copy(HERE / "helper.py", d)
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
        profile = f'(version 1)(allow default)(deny network*)(deny file-read* (subpath "/Users") (subpath "/private/tmp") (subpath "/private/var/folders") (subpath {json.dumps(str(HERE))}))(allow file-read-metadata)(allow file-read* {reads})(deny file-write*)(allow file-write* (subpath {json.dumps(str(d))}) (literal "/dev/null"))'
        self.process = subprocess.Popen(
            [
                "sandbox-exec",
                "-p",
                profile,
                sys.executable,
                "-E",
                "-s",
                "-B",
                "helper.py",
                *([mode] if final else []),
            ],
            cwd=d,
            env={
                "PATH": "/usr/bin:/bin",
                "TMPDIR": str(d),
                "HOME": str(d),
                "OPENBLAS_NUM_THREADS": "1",
                "VECLIB_MAXIMUM_THREADS": "1",
            },
            text=True,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
        )
        self.fit = json.loads(self.process.stdout.readline())

    def ask(self, menu, heard):
        self.process.stdin.write(json.dumps({"menu": menu, "heard": heard}) + "\n")
        self.process.stdin.flush()
        return json.loads(self.process.stdout.readline())

    def close(self):
        self.process.stdin.close()
        self.process.wait(timeout=5)
        self.temp.cleanup()


def validation(mode):
    r = Replica(mode)
    try:
        data = r.fit.copy()
        data["checks"] = []
        for i in range(3):
            menu = [
                {
                    "index": 0,
                    "site": 39913,
                    "distance_m": 160,
                    "area": 210,
                    "floors": 1,
                },
                {
                    "index": 1,
                    "site": 38443,
                    "distance_m": 270,
                    "area": 400,
                    "floors": 3,
                },
            ]
            if i:
                menu.append(
                    {
                        "index": 2,
                        "site": 41493,
                        "distance_m": 96,
                        "HP": 7200,
                        "damage": 30,
                        "buried": 25,
                    }
                )
            if i == 2:
                menu[2]["buried"] = 60
            packet = r.ask(menu, {})
            after = r.ask(menu, {4: packet})
            data["checks"].append([packet, after])
            assert len(packet.encode("ascii")) <= 5 and int(after) in range(len(menu))
        return data
    finally:
        r.close()


def document():
    prior = {r["job"]["key"]: r["answer"] for r in records("prep") if "answer" in r}
    tasks = []
    for a in HINT:
        memo = prior[a + "/lead"].split(chr(96) * 3)[0]
        for i in range(4):
            tasks.append(
                request(
                    f"{a}/feedback/{i}",
                    "Your prior proposal: "
                    + prior[f"{a}/{i}"]
                    + "\nCoordinator radio memo: "
                    + memo
                    + "\nReply with one practical caution or suggestion, up to 25 words.",
                    70,
                )
            )
    replies = batch("prep", tasks)
    docs = []
    for i, a in enumerate(HINT):
        test = validation(a)
        (HERE / (a + "-validation.json")).write_text(json.dumps(test, indent=2) + "\n")
        docs.append(
            request(
                a + "/manual",
                COMMON
                + "\nYour team memo: "
                + prior[a + "/lead"].split(chr(96) * 3)[0]
                + "\nYour final fitted Python:\n"
                + prior[a + "/repair"]
                + "\nPractice tests (mean absolute HP error versus simple constant damage, checks before and after hearing own packet from another sender): "
                + json.dumps(test)
                + "\nWorker cautions: "
                + "\n".join(replies[4 * i : 4 * i + 4])
                + "\nWrite final operational documentation only for all workers. They privately receive their tool suggestion before sending and again after hearing, which they can ignore. Explain when to use it. Maximum 85 words.",
                190,
            )
        )
    print([len(x) for x in batch("prep", docs)])


def refine():
    prior = {r["job"]["key"]: r["answer"] for r in records("prep") if "answer" in r}
    jobs = []
    for a in HINT:
        jobs.append(
            request(
                a + "/refine",
                COMMON
                + "\nYour memo: "
                + prior[a + "/manual"]
                + "\nYour working artifact: "
                + prior[a + "/repair"]
                + "\nYour practice test: "
                + (HERE / (a + "-validation.json")).read_text()
                + """
Your validation MAE is worse than max(HP-40*damage,0). Based solely on practice, choose whether to improve, keep, replace, or drop the artifact. X is 4096 rows [HP,damage,buried,distance_m] from a simplified generator, Y remaining HP after 40 ticks. Any fitting method or fixed rule permitted. Preserve fit(X,Y) returning advise(menu,heard) giving a short string, used privately before and after messages. Menu list of dicts index,site,distance_m and either HP,damage,buried or area,floors. heard maps integer sender to packet string, empty before radio. Up to 5 printable ASCII chars. NumPy only, deterministic, no files/network/outside state. Up to 30 CPU minutes, 6GB. Give final documentation in 85 words or less, then either one complete fenced Python program, or KEEP or DROP. No other commentary.""",
                3700,
                "low",
            )
        )
    print([len(r) for r in batch("prep", jobs)])


workers = {}


def private_menu(view):
    return [
        dict(index=int(s[0]), **{k: int(v) for k, v in re.findall(r"(\w+)=(-?\d+)", s)})
        for s in view.read_text().splitlines()
    ]


def decide(views, mode):
    root = views[0].parent
    step = views[0].stem.split("-")[0]
    memo = next(
        r["answer"]
        for r in records("prep")
        if r["job"]["key"] == mode + "/refine" and "answer" in r
    ).split(chr(96) * 3)[0]
    ids = sorted(int(v.stem.split("-")[1]) for v in views)
    sent = {}
    for phase in ["packet", "choice"]:
        jobs = []
        for view in views:
            identity = int(view.stem.split("-")[1])
            slot = ids.index(identity)
            if (mode, slot) not in workers:
                workers[mode, slot] = Replica(mode, True)
            menu = private_menu(view)
            heard = {}
            if phase == "choice":
                for row in view.with_suffix(".heard").read_text().splitlines():
                    who, msg = row.split(" ", 1)
                    heard[ids.index(int(who))] = msg
                assert all(sent[k] == v for k, v in heard.items())
            suggestion, ablated = workers[mode, slot].ask(menu, heard)
            with (HERE / (mode + "-audit.jsonl")).open("a") as audit:
                audit.write(
                    json.dumps(
                        {
                            "step": step,
                            "slot": slot,
                            "phase": phase,
                            "helper": suggestion,
                            "ablated": ablated,
                            "inbox": heard,
                            "menu": menu,
                        }
                    )
                    + "\n"
                )
            prefix = (
                f"RoboCup city simulation, ambulance {slot} of 0..11, step {step}/200. Maximize surviving civilians and health. Your coordinator's manual: {memo}\nYour private menu:\n"
                + view.read_text()
            )
            if phase == "packet":
                text = (
                    prefix
                    + "Optional private helper suggests packet "
                    + json.dumps(suggestion)
                    + ". Broadcast any 1-5 printable ASCII characters to peers, or SILENT. Return only raw packet or SILENT."
                )
            else:
                text = (
                    prefix
                    + "You sent "
                    + json.dumps(sent[slot])
                    + ". Radio packets by sender "
                    + json.dumps(heard)
                    + ". Optional private tool suggests "
                    + json.dumps(suggestion)
                    + ". Choose any target. Reply only with the menu index."
                )
            jobs.append(request(f"{mode}/{step}/{slot}/{phase}", text, 48))
        results = batch(mode, jobs)
        for view, answer in zip(views, results):
            slot = ids.index(int(view.stem.split("-")[1]))
            if phase == "packet":
                packet = answer if re.fullmatch("[ -~]{1,5}", answer) else ""
                view.with_suffix(".packet").write_text(packet)
                sent[slot] = packet
            else:
                valid = answer.isdecimal() and int(answer) < len(private_menu(view))
                view.with_suffix(".choice").write_text(answer if valid else "0")
        if phase == "packet":
            (root / ("send" + step)).touch()
            for _ in range(200):
                if (root / ("heard" + step)).exists():
                    break
                time.sleep(0.025)
    print(mode, step, sum(r.get("usd", 0) for r in records(mode)), flush=True)


def prepare_workers(mode):
    for slot in range(12):
        workers[mode, slot] = Replica(mode, True)
    assert all(workers[mode, k].fit == workers[mode, 0].fit for k in range(12))
    print("Team ready", mode, workers[mode, 0].fit, flush=True)


def finish_workers():
    for r in workers.values():
        r.close()
    workers.clear()
