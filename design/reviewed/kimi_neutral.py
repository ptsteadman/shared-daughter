import numpy as np

def fit(X, Y):
    np.random.seed(42)

    # Analyze patterns in training data
    n_samples = X.shape[0]

    # Extract features: own cost, partner estimate, sum, diff, ratio
    own_cost = X[:, :, 0]
    partner_est = X[:, :, 1]
    cost_sum = own_cost + partner_est
    cost_diff = own_cost - partner_est

    # For each sample, find characteristics of optimal solutions
    optimal_mask = Y > 0.5

    # Learn what makes a good choice
    # Strategy: pick options that are good on own cost and have low estimated partner cost

    def choose(x):
        own = x[:, 0]
        partner_est = x[:, 1]

        # Combined score: lower is better
        # Weight own cost heavily (we control it), use partner estimate as tiebreaker
        combined = own + 0.5 * partner_est

        # Also consider pure own cost ranking
        own_rank = np.argsort(np.argsort(own))

        # Score that balances own cost with estimated total
        score = combined + 0.1 * own_rank

        # Get two best distinct indices
        best = np.argmin(score)
        score[best] = np.inf
        second = np.argmin(score)

        # Ensure they're different
        if best == second:
            second = (best + 1) % 20

        return int(best), int(second)

    return choose
