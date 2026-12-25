"""Post hoc mechanical controls. No hosted inference."""

import json

from .experiment import DIR, MODELS
from .learner import rank
from .tasks import TASKS, game


def main():
    for t in TASKS:
        fits = {m: json.loads((DIR / f"{m}-{t}.json").read_text()) for m in MODELS}
        totals = {k: 0 for k in ("own", "sum", *MODELS)}
        for i in range(1000):
            g = game(t, 90000 + i)
            for method in totals:
                bids = []
                for k in (0, 1):
                    if method in fits:
                        bids.append(rank(g, k, fits[method]))
                    else:

                        def score(j, k=k, method=method, g=g):
                            extra = (
                                min(
                                    (g.public[1 - k][p] for p in g.legal(k, j)),
                                    default=100,
                                )
                                if method == "sum"
                                else 0
                            )
                            return g.costs[k][j] + extra

                        bids.append(sorted(range(len(g.costs[k])), key=score)[:2])
                totals[method] += g.best(bids)[0] == g.optimum()
        print(t, totals)


if __name__ == "__main__":
    main()
