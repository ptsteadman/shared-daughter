import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from data import check, ends, parse, partitions, sample
from run import heuristic, logs, pick, reader, route, sender

records = logs()
cache = {r["key"]: r for r in records}
assert len(cache) == len(records)
print("counts", len(records), Counter(r["stop"] for r in records))
ranks = json.loads(Path("ranks.json").read_text())
pp = json.loads(Path("probs.json").read_text())
stories = sample()


def code(x, g):
    src, dst = ends(x["q"])
    rooms = {src: 1, dst: 2}
    a = []
    for i in g:
        u, d, v = parse(x["facts"][i])
        a.extend(
            [
                rooms.setdefault(u, len(rooms) + 1),
                7 + ["north", "south", "east", "west"].index(d),
                rooms.setdefault(v, len(rooms) + 1),
            ]
        )
    return tuple(a + [0] * (9 - len(a)))


def whole(x):
    return (x["q"], tuple(sorted(x["facts"])))


def partial(x, g):
    return (x["q"], tuple(x["facts"][i] for i in g))


allkeys = set()
partialkeys = set()
seen = defaultdict(Counter)
for x in partitions("train"):
    allkeys.add(whole(x))
    if len(set(x["groups"][0]) & set(x["support"])) != 1:
        continue
    for g in x["groups"]:
        seen[code(x, g)][next(k for k, j in enumerate(g) if j in x["support"])] += 1
        partialkeys.add(partial(x, g))
print(
    "overlap full",
    sum(whole(x) in allkeys for x in stories),
    "train rows",
    sum(sum(a.values()) for a in seen.values()),
    "encoded distinct train",
    len(seen),
    "test",
    len({code(x, g) for x in stories for g in x["groups"]}),
)
print(
    "overlap partial",
    sum(partial(x, g) in partialkeys for x in stories for g in x["groups"]),
    "encoded",
    sum(code(x, g) in seen for x in stories for g in x["groups"]),
)
rows = defaultdict(Counter)
per = defaultdict(dict)
same = defaultdict(list)
nPick = Counter()
for idx, x in enumerate(stories):
    i = x["id"]
    gold = x["answer"]
    support = set(x["support"])
    assert check(x)
    for m in ["plain", "rule", "advice", "auto", "all"]:
        inds = []
        for k, g in enumerate(x["groups"]):
            pred = ranks[str(i)][k]
            p = pp[2 * idx + k]
            assert abs(sum(p) - 1) < 1e-5 and pred == p.index(max(p)) and pred < len(g)
            if m == "all":
                inds.extend(g)
                continue
            if m == "auto":
                j = g[pred]
            if m == "rule":
                j = g[heuristic(x, g)]
            if m in ("advice", "plain"):
                sr = cache.get(f"{i}/{m}/{k}")
                if not sr:
                    continue
                assert sr["prompt"] == sender(x, g, None if m == "plain" else pred)
                j = pick(sr)
                nPick["agree", m] += int(j == g[pred])
                nPick["valid", m] += int(j != None)
            if j is not None:
                inds.append(j)
                nPick["correct", m] += int(j in support)
        r = cache.get(f"{i}/{m}/read")
        if r is None:
            continue
        assert inds == r["indices"] and r["prompt"] == reader(x, inds)
        got = support <= set(inds)
        correct = route(r) == gold
        rows[m][got, correct] += 1
        per[m][i] = int(correct)
        same[r["prompt"]].append(route(r))
print("sender", nPick)
for m, r in rows.items():
    print(m, r, "got", r[True, True] + r[True, False], "correct", sum(per[m].values()))
print(
    "different responses, identical prompts",
    sum(len(set(a)) > 1 for a in same.values()),
    len(same),
)
for m in ["rule", "advice", "auto", "all"]:
    wins = sum(v > per["plain"][i] for i, v in per[m].items())
    losses = sum(v < per["plain"][i] for i, v in per[m].items())
    n = wins + losses
    print(
        m,
        "wins",
        wins,
        "losses",
        losses,
        "p",
        min(1, 2 * sum(math.comb(n, k) for k in range(min(wins, losses) + 1)) / 2**n),
    )
print("stops", Counter((r["key"].split("/")[1], r["stop"]) for r in records))
for r in [r for r in records if r["stop"] == "max_tokens"][:5]:
    print("trunc", r["key"], repr(r["response"]))
print("identical prompts repeated", sum(len(v) > 1 for v in same.values()))
for name in ["auto", "lookup", "first"]:
    both = 0
    hits = Counter()
    for x in stories:
        ok = True
        for k, g in enumerate(x["groups"]):
            z = code(x, g)
            known = z in seen
            fallback = heuristic(x, g)
            j = (
                ranks[str(x["id"])][k]
                if name == "auto"
                else (
                    0
                    if name == "first"
                    else (
                        min(seen[z], key=lambda i: (-seen[z][i], i))
                        if known
                        else fallback
                    )
                )
            )
            good = g[j] in x["support"]
            hits[known, good] += 1
            ok &= good
        both += ok
    print(name, both, hits)
import re

for method in ["plain", "rule", "advice", "auto", "all"]:
    rs = [r for r in records if r["key"].endswith("/" + method + "/read")]
    print(
        "replies",
        method,
        "valid exact format",
        sum(bool(re.fullmatch("[nsew],[nsew]", route(r))) for r in rs),
        "top",
        Counter(route(r) for r in rs).most_common(4),
    )
