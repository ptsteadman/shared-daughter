"""Generate two private cost vectors and public compatibility constraints."""

import itertools
import random
from dataclasses import dataclass
from functools import lru_cache

TASKS = ("jobs", "paths")


@dataclass
class Game:
    task: str
    options: list
    costs: list
    compatible: list
    public: list

    def best(self, offers):
        return min(
            (
                (self.costs[0][i] + self.costs[1][j], i, j)
                for i in offers[0]
                for j in offers[1]
                if self.compatible[i][j]
            ),
            default=(None, None, None),
        )

    def optimum(self):
        return self.best([range(len(q)) for q in self.options])[0]

    def labels(self, side):
        best = self.optimum()
        return [
            int(
                self.best(
                    [[i], range(len(self.options[1]))]
                    if side == 0
                    else [range(len(self.options[0])), [i]]
                )[0]
                == best
            )
            for i in range(len(self.options[side]))
        ]

    def legal(self, side, index):
        return [
            j
            for j in range(len(self.options[1 - side]))
            if (self.compatible[index][j] if side == 0 else self.compatible[j][index])
        ]

    def features(self, side, details):
        other = 1 - side
        xs = []
        for i, c in enumerate(self.costs[side]):
            ok = self.legal(side, i)
            n = len(self.options[other])
            prior = min((self.public[other][j] for j in ok), default=100)
            x = [
                1,
                (c - min(self.costs[side])) / 20,
                sum(v < c for v in self.costs[side]) / len(self.costs[side]),
            ]
            if details == "full":
                x.extend(
                    [
                        len(ok) / n,
                        prior / 50,
                        self.public[side][i] / 50,
                        (c + prior) / 80,
                    ]
                )
            xs.append(x)
        return xs


def positions(path, side):
    x, y = [(0, 0), (3, 0)][side]
    out = [(x, y)]
    for step in path:
        dx, dy = {"R": (1, 0), "L": (-1, 0), "D": (0, 1)}[step]
        x += dx
        y += dy
        out.append((x, y))
    return out


def clear(a, b):
    return all(x != y for x, y in zip(a, b)) and all(
        not (a[t] == b[t + 1] and a[t + 1] == b[t]) for t in range(len(a) - 1)
    )


@lru_cache
def routes(side):
    return sorted(
        {
            "".join(p)
            for p in itertools.permutations(("RRR" if side == 0 else "LLL") + "DDD")
        }
    )


def game(task, seed):
    r = random.Random(seed)
    if task == "jobs":
        a = ["".join(x) for x in itertools.combinations("ABCDEF", 3)]
        # The same ID refers to one complete split on both private screens.
        b = ["".join(j for j in "ABCDEF" if j not in s) for s in a]
        options = [a, b]
        ok = [[i == j for j in range(20)] for i in range(20)]
        loads = [{c: r.randint(1, 15) for c in "ABCDEF"} for _ in range(2)]
        pub = [
            [sum(loads[k][c] for c in jobs) for jobs in options[k]] for k in range(2)
        ]
        costs = [[max(1, base + r.randint(-9, 12)) for base in row] for row in pub]
    elif task == "paths":
        options = [r.sample(routes(k), 10) for k in range(2)]
        paths = [[positions(s, k) for s in row] for k, row in enumerate(options)]
        ok = [[clear(p, q) for q in paths[1]] for p in paths[0]]
        terrain = {(x, y): r.randint(1, 10) for x in range(4) for y in range(4)}
        pub = [[sum(terrain[pos] for pos in path[1:]) for path in row] for row in paths]
        costs = [[max(1, base + r.randint(-12, 14)) for base in row] for row in pub]
    else:
        raise ValueError(task)
    g = Game(task, options, costs, ok, pub)
    assert g.optimum() is not None
    return g


def describe(task):
    return (
        "Split six jobs into two complementary bundles of three. Each ID denotes one split. Both bidders must offer the same ID."
        if task == "jobs"
        else "Two robots must cross a 4x4 grid on six-step paths. A pair is allowed only if there is no shared cell at the same time or head-on swap."
    )


def prompt(g, side, tips):
    heading = (
        describe(g.task)
        + f" You are bidder {side + 1}. Independently offer TWO different IDs from your menu. A referee picks the cheapest compatible pair of offers by actual TOTAL cost. No compatible pair means failure. Your partner also gets two offers. Partner costs are private. Both see the public estimates. Entries show ID, your bundle or path, your actual cost, best compatible partner estimated cost, compatible partner IDs."
    )
    rows = []
    for i, item in enumerate(g.options[side]):
        others = g.legal(side, i)
        best = min((g.public[1 - side][j] for j in others), default="none")
        rows.append(
            f"{i} {item} {g.costs[side][i]} {best} " + ",".join(map(str, others))
        )
    if tips is not None:
        heading += f" A shared predictor trained from practice recommends IDs {tips[0]} and {tips[1]} for you. Decide for yourself."
    return (
        heading
        + "\n"
        + "\n".join(rows)
        + "\nReturn ONLY two different integer IDs separated by a comma."
    )


def lead_prompt(g, side, tips, worker):
    bids = ",".join(map(str, worker)) if worker else "invalid"
    return prompt(g, side, tips).replace(
        "Independently offer",
        f"You are the lead. The worker has already submitted IDs {bids}. You cannot change them. Now offer",
    )
