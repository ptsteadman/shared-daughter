import numpy as np

np.random.seed(42)

def fit(X, Y):
    n_samples = X.shape[0]
    n_options = X.shape[1]

    # Compute optimality statistics
    opt_counts = np.zeros(n_options)
    for i in range(n_samples):
        opt_counts += Y[i]
    opt_probs = opt_counts / np.maximum(opt_counts.sum(), 1)

    # Learn correlation between own cost and optimality
    own_costs = X[:, :, 0].flatten()
    partner_ests = X[:, :, 1].flatten()
    opt_labels = Y.flatten()

    # Simple threshold model: prefer options with low own cost and low partner estimate
    # Weighted combination
    own_weight = 0.6
    partner_weight = 0.4

    def choose(x):
        scores = own_weight * x[:, 0] + partner_weight * x[:, 1]

        # Add small tie-breaker based on optimality prior
        tie_breaker = 0.01 * (1 - opt_probs)
        scores = scores + tie_breaker

        # Get two distinct offers
        sorted_indices = np.argsort(scores)
        offer1 = sorted_indices[0]

        # Second offer: next best that's different
        for idx in sorted_indices[1:]:
            if idx != offer1:
                offer2 = idx
                break
        else:
            offer2 = (offer1 + 1) % n_options

        return np.array([offer1, offer2], dtype=int)

    return choose
