import numpy as np

def fit(X, Y):
    np.random.seed(42)

    n_samples = X.shape[0]

    # Analyze the training data to understand patterns
    # For each sample, find characteristics of optimal solutions

    # Compute statistics about optimal vs non-optimal choices
    optimal_mask = Y > 0.5

    # Study the relationship between own cost, partner estimate, and optimality
    own_costs = X[:, :, 0]
    partner_estimates = X[:, :, 1]

    # Compute features that might predict optimality
    # Feature 1: Low own cost is good
    # Feature 2: Low partner estimate suggests partner might pick it
    # Feature 3: Low sum is globally good

    # Learn a scoring function: balance low own cost with low partner estimate
    # We want to pick IDs that are likely optimal AND likely to be matched

    # Analyze: what's the distribution of optimal own costs vs partner estimates?
    opt_own = own_costs[optimal_mask]
    opt_partner = partner_estimates[optimal_mask]

    # Learn quantiles for normalization
    own_p10 = np.percentile(own_costs.flatten(), 10)
    own_p90 = np.percentile(own_costs.flatten(), 90)
    partner_p10 = np.percentile(partner_estimates.flatten(), 10)
    partner_p90 = np.percentile(partner_estimates.flatten(), 90)

    # Learn from successful patterns: when is an ID optimal?
    # Sample some statistics

    def compute_scores(x):
        own = x[:, 0]
        partner = x[:, 1]

        # Normalize to similar scales
        own_norm = (own - own_p10) / max(own_p90 - own_p10, 0.001)
        partner_norm = (partner - partner_p10) / max(partner_p90 - partner_p10, 0.001)

        # Score: want low own cost (good for me) AND low partner estimate (likely partner picks it)
        # But if partner estimate is very low, partner will definitely pick it

        # Balanced score: emphasize own cost more, but partner estimate matters for coordination
        score = -0.6 * own_norm - 0.4 * partner_norm

        # Bonus for very low own cost (my best options)
        own_rank = np.argsort(np.argsort(own))
        score -= 0.1 * own_rank  # Prefer lower rank in own cost

        return score

    # Try to learn better weights by analyzing training success patterns
    # Simple grid search for weights
    best_acc = 0
    best_w_own = 0.6
    best_w_partner = 0.4

    # Analyze a subset to find good weights
    n_check = min(512, n_samples)
    indices = np.random.choice(n_samples, n_check, replace=False)

    for w_own in [0.5, 0.6, 0.7, 0.8]:
        w_partner = 1.0 - w_own
        success = 0
        total_opt = 0

        for idx in indices:
            x = X[idx]
            y = Y[idx]
            own = x[:, 0]
            partner = x[:, 1]

            own_norm = (own - own_p10) / max(own_p90 - own_p10, 0.001)
            partner_norm = (partner - partner_p10) / max(partner_p90 - partner_p10, 0.001)

            score = -w_own * own_norm - w_partner * partner_norm
            top2 = np.argsort(score)[-2:][::-1]

            # Check if any optimal is in top2
            opt_ids = np.where(y > 0.5)[0]
            total_opt += len(opt_ids)
            if len(opt_ids) > 0:
                if len(set(top2) & set(opt_ids)) > 0:
                    success += 1

        acc = success / n_check
        if acc > best_acc:
            best_acc = acc
            best_w_own = w_own
            best_w_partner = w_partner

    # Also try to understand if we should use different strategies

    def choose(x):
        own = x[:, 0]
        partner = x[:, 1]

        # Normalize
        own_span = max(own_p90 - own_p10, 0.001)
        partner_span = max(partner_p90 - partner_p10, 0.001)
        own_norm = (own - own_p10) / own_span
        partner_norm = (partner - partner_p10) / partner_span

        # Combined score: prefer low own cost, but also consider partner coordination
        score = -best_w_own * own_norm - best_w_partner * partner_norm

        # Add small bonus for very low absolute own cost
        own_min = np.min(own)
        score += 0.05 * (own_min - own) / max(np.std(own), 0.001)

        # Get top 2
        top_indices = np.argsort(score)[-2:][::-1]

        # Ensure they're different
        if top_indices[0] == top_indices[1]:
            # Find second best different index
            sorted_idx = np.argsort(score)
            top_indices[1] = sorted_idx[-2] if sorted_idx[-1] == top_indices[0] else sorted_idx[-1]

        return [int(top_indices[0]), int(top_indices[1])]

    return choose
