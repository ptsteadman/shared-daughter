"""Audit partial observability. All labels are used for evaluation only."""

from collections import Counter, defaultdict

from data import ends, parse, partitions


def eligible(split):
    for x in partitions(split):
        if all(len(set(x["support"]) & set(g)) == 1 for g in x["groups"]):
            yield x


def view(x, k):
    return x["q"], tuple(x["facts"][i] for i in x["groups"][k])


def normalized(x, k):
    src, dst = ends(x["q"])
    names = {src: 1, dst: 2}
    out = []
    for i in x["groups"][k]:
        a, d, b = parse(x["facts"][i])
        out.append(
            (
                names.setdefault(a, len(names) + 1),
                d,
                names.setdefault(b, len(names) + 1),
            )
        )
    return tuple(out)


def answer(x, k):
    return next(i + 1 for i, j in enumerate(x["groups"][k]) if j in x["support"])


def main():
    test = list(eligible("test"))[:264]
    target = next(x for x in test if x["id"] == 331)
    counts = defaultdict(Counter)
    raw = defaultdict(Counter)
    degrees = Counter()
    examples = {}
    for x in eligible("train"):
        for f in x["facts"]:
            a, _, b = parse(f)
            degrees.update([a, b])
        for k in (0, 1):
            label = answer(x, k)
            counts[normalized(x, k)][label] += 1
            raw[view(x, k)][label] += 1
            if k == 1 and normalized(x, k) == normalized(target, 1):
                examples[label] = (view(x, 0)[1], view(x, 1)[1], x["q"], x["answer"])
    print("edges touching room across eligible practice maps", degrees)
    print("331 scout 2 exact same wording", raw[view(target, 1)])
    print("331 scout 2 same encoding", counts[normalized(target, 1)])
    print("matching practice examples", examples)
    for block in (test[:96], test[96:192], test[192:]):
        print("maps", len(block))
        for k in [0, 1]:
            print(
                "scout",
                k + 1,
                "multiple endpoint candidates",
                sum(
                    sum(a in (1, 2) or b in (1, 2) for a, _, b in normalized(x, k)) >= 2
                    for x in block
                ),
                "conflicting practice labels after renaming",
                sum(len(counts[normalized(x, k)]) >= 2 for x in block),
                "conflicting practice labels exact",
                sum(len(raw[view(x, k)]) >= 2 for x in block),
            )


if __name__ == "__main__":
    main()
