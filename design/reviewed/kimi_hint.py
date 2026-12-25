import numpy as np

def fit(X, Y):
    np.random.seed(42)

    # Extract features
    n_samples = X.shape[0]
    own_costs = X[:, :, 0]  # (n_samples, 20)
    partner_est = X[:, :, 1]  # (n_samples, 20)
    sum_costs = own_costs + partner_est  # estimated total cost

    # Build training data for predicting if an ID is optimal
    # Features per ID: own_cost, partner_est, sum_est, rank_own, rank_sum, etc.

    # Normalize costs per sample
    own_mean = own_costs.mean(axis=1, keepdims=True)
    own_std = own_costs.std(axis=1, keepdims=True) + 1e-8
    own_norm = (own_costs - own_mean) / own_std

    part_mean = partner_est.mean(axis=1, keepdims=True)
    part_std = partner_est.std(axis=1, keepdims=True) + 1e-8
    part_norm = (partner_est - part_mean) / part_std

    sum_mean = sum_costs.mean(axis=1, keepdims=True)
    sum_std = sum_costs.std(axis=1, keepdims=True) + 1e-8
    sum_norm = (sum_costs - sum_mean) / sum_std

    # Ranks (0 = best, 19 = worst)
    own_rank = np.argsort(np.argsort(own_costs, axis=1), axis=1)
    sum_rank = np.argsort(np.argsort(sum_costs, axis=1), axis=1)

    # Features: 6 per ID
    features = np.stack([
        own_norm,
        part_norm,
        sum_norm,
        own_rank / 19.0,
        sum_rank / 19.0,
        (own_costs + partner_est) / (own_costs.std(axis=1, keepdims=True) + part_costs.std(axis=1, keepdims=True) + 1e-8)
    ], axis=2)  # (n_samples, 20, 6)

    # Flatten for training
    X_flat = features.reshape(-1, 6)  # (n_samples * 20, 6)
    Y_flat = Y.reshape(-1)  # (n_samples * 20,)

    # Simple logistic regression with SGD
    np.random.seed(42)
    w = np.random.randn(6) * 0.01
    b = 0.0

    # Train
    n_epochs = 5
    lr = 0.1
    for epoch in range(n_epochs):
        # Shuffle
        idx = np.random.permutation(len(X_flat))
        X_shuf = X_flat[idx]
        Y_shuf = Y_flat[idx]

        # Mini-batch SGD
        batch_size = 256
        for i in range(0, len(X_flat), batch_size):
            end = min(i + batch_size, len(X_flat))
            xb = X_shuf[i:end]
            yb = Y_shuf[i:end]

            # Forward
            z = xb @ w + b
            p = 1 / (1 + np.exp(-np.clip(z, -20, 20)))

            # Backward
            grad = (p - yb) @ xb / len(xb)
            grad_b = (p - yb).mean()

            w -= lr * grad
            b -= lr * grad_b

    # Store parameters
    model_w = w.copy()
    model_b = b

    def choose(x):
        # x: (20, 2) = [own_cost, partner_est]
        own = x[:, 0]
        part = x[:, 1]
        sum_c = own + part

        # Normalize
        own_n = (own - own.mean()) / (own.std() + 1e-8)
        part_n = (part - part.mean()) / (part.std() + 1e-8)
        sum_n = (sum_c - sum_c.mean()) / (sum_c.std() + 1e-8)

        own_r = np.argsort(np.argsort(own)) / 19.0
        sum_r = np.argsort(np.argsort(sum_c)) / 19.0

        # Predict probability of being optimal
        feats = np.stack([own_n, part_n, sum_n, own_r, sum_r,
                         (own + part) / (own.std() + part.std() + 1e-8)], axis=1)

        z = feats @ model_w + model_b
        probs = 1 / (1 + np.exp(-np.clip(z, -20, 20)))

        # Strategy: pick top 2 by probability, but ensure diversity
        # Also consider sum_cost as tiebreaker

        # Score: combine predicted probability and low estimated cost
        score = probs - 0.1 * sum_r  # prefer lower rank in sum

        # Get top 2
        top2 = np.argsort(-score)[:2]

        # Ensure they're different
        if top2[0] == top2[1]:
            top2 = [top2[0], (top2[0] + 1) % 20]

        return int(top2[0]), int(top2[1])

    return choose
