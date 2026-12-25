import numpy as np

def fit(X, Y):
    # Fixed coordination rule, independent of practice data:
    # each bidder estimates total cost as own actual cost plus the
    # noisy estimate of the partner's cost, then offers the two IDs
    # with the smallest estimated totals. Symmetric players see
    # complementary triples, so the globally optimal split tends to
    # score well for both, maximizing agreement at the optimum.
    def choose(x):
        score = x[:, 0] + x[:, 1]
        order = np.argsort(score, kind="stable")
        return [int(order[0]), int(order[1])]
    return choose
