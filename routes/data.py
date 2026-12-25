"""Read a pinned, public bAbI v1.2 archive without extracting untrusted files."""

import hashlib
import os
import random
import re
import tarfile
from pathlib import Path

ARCHIVE = Path(os.environ.get("BABI_ARCHIVE", "babi.tar.gz"))
SHA = "84f5296ab9a1ad0dc9464e08c491d65cd08830fca3acae9ab86f75e0fb81573c"
SEED = 251226
N = 96


def load(split):
    assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest() == SHA
    with tarfile.open(ARCHIVE) as tar:
        raw = (
            tar.extractfile(
                "tasks_1-20_v1-2/en-10k/qa19_path-finding_" + split + ".txt"
            )
            .read()
            .decode()
        )
    stories = []
    for line in raw.splitlines():
        idx, s = line.split(" ", 1)
        if idx == "1":
            facts = []
        if "?" not in s:
            facts.append(s)
            continue
        q, gold, ids = s.split("\t")
        stories.append(
            {
                "id": len(stories),
                "q": q,
                "facts": facts,
                "answer": gold.lower(),
                "support": [int(j) - 1 for j in ids.split()],
            }
        )
    return stories


def partitions(split):
    r = random.Random(SEED + (split == "test"))
    data = load(split)
    if split == "test":
        r.shuffle(data)
    for x in data:
        indices = list(range(len(x["facts"])))
        r.shuffle(indices)
        x["groups"] = [indices[:3], indices[3:]]
        yield x


def sample():
    # Include only the cases requiring both senders. Sampling rule does not
    # rearrange facts using the answer or expose support labels in the prompts.
    return [
        x
        for x in partitions("test")
        if len(x["facts"]) == 5
        and len(x["support"]) == 2
        and all(len(set(x["support"]).intersection(g)) == 1 for g in x["groups"])
    ][:N]


if __name__ == "__main__":
    from collections import Counter

    for split in ["train", "test"]:
        d = load(split)
        print(
            split,
            len(d),
            Counter((len(x["facts"]), len(x["support"])) for x in d),
            d[0],
        )
    print(len(sample()))


def parse(s):
    return re.fullmatch(r"The (\w+) is (\w+) of the (\w+)\.", s).groups()


def ends(q):
    return re.fullmatch(r"How do you go from the (\w+) to the (\w+)\?", q).groups()


def check(x):
    s, t = ends(x["q"])
    adj = {}
    for i in x["support"]:
        a, d, b = parse(x["facts"][i])
        adj[b, a] = d[0]
        adj[a, b] = {"n": "s", "s": "n", "e": "w", "w": "e"}[d[0]]
    return any(
        (s, k) in adj and (k, t) in adj and adj[s, k] + "," + adj[k, t] == x["answer"]
        for k, _ in adj
    )
