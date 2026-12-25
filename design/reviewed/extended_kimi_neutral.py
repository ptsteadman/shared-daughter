import numpy as np

def fit(X, Y):
    np.random.seed(42)

    # Preprocess training data
    n_samples = X.shape[0]
    n_options = 20

    # For each sample, find which indices are optimal
    optimal_mask = (Y > 0.5).astype(np.int32)

    # Analyze patterns: costs and estimates for optimal vs non-optimal
    # X[:, :, 0] = own cost, X[:, :, 1] = partner estimate

    own_costs = X[:, :, 0]
    partner_est = X[:, :, 1]

    # Calculate statistics for learning
    # True total cost (what we want to minimize) isn't directly available,
    # but we know which splits are globally optimal

    # Strategy: Learn to predict which indices are likely to be optimal
    # based on own cost and partner estimate patterns

    # Compute features that might predict optimality
    # Lower own cost is better, lower partner estimate suggests partner might prefer

    # Simple heuristic: rank by combined score
    # We'll learn weights for how to combine own_cost and partner_est

    # For each sample, get the optimal indices
    optimal_indices = [np.where(optimal_mask[i])[0] for i in range(n_samples)]

    # Learn a scoring function: score = w0 * own_cost + w1 * partner_est + w2 * own_cost*partner_est
    # Lower score = more likely to be optimal

    # Grid search for good weights
    best_acc = 0
    best_weights = (1.0, 0.5, 0.0, 0.0)

    # Try different weight combinations
    for w_own in [0.5, 0.7, 1.0, 1.3, 1.5]:
        for w_part in [0.0, 0.3, 0.5, 0.7, 1.0]:
            for w_prod in [-0.2, 0.0, 0.2]:
                # Score: lower is better
                scores = w_own * own_costs + w_part * partner_est + w_prod * own_costs * partner_est

                # Check how often we include at least one optimal in top 2
                top2 = np.argpartition(scores, 2, axis=1)[:, :2]

                correct = 0
                for i in range(n_samples):
                    opts = set(optimal_indices[i])
                    if len(opts) > 0:
                        if top2[i, 0] in opts or top2[i, 1] in opts:
                            correct += 1
                    else:
                        correct += 1

                acc = correct / n_samples
                if acc > best_acc:
                    best_acc = acc
                    best_weights = (w_own, w_part, w_prod)

    w_own, w_part, w_prod = best_weights

    # Additional analysis: look at correlation patterns
    # When is partner estimate reliable?

    # Try to learn per-index biases (some splits might be more commonly optimal)
    index_optimal_count = optimal_mask.sum(axis=0)
    index_prior = index_optimal_count / (index_optimal_count.sum() + 1e-10)

    # Normalize to avoid extreme values
    index_prior = np.log(index_prior + 0.001)
    index_prior = (index_prior - index_prior.min()) / (index_prior.max() - index_prior.min() + 1e-10)

    # Store learned parameters
    def choose(x):
        # x shape: (20, 2) = [own_cost, partner_est] for each of 20 options

        own = x[:, 0]
        part_est = x[:, 1]

        # Base score (lower is better)
        scores = w_own * own + w_part * part_est + w_prod * own * part_est

        # Add small prior bias
        scores = scores - 0.05 * index_prior

        # Diversify: if two options have similar scores, prefer those that are "different"
        # We don't know what partner will do, so we should cover different cost ranges

        # Get top candidates
        sorted_idx = np.argsort(scores)

        # Greedy selection: pick best, then pick next best that's "different enough"
        first = sorted_idx[0]

        # For second choice, try to pick something with different characteristics
        # to increase chance of overlap with partner's diverse choices

        best_second = sorted_idx[1]
        best_score = scores[best_second]

        # Look for alternatives that might be better for coordination
        for i in range(2, min(6, len(sorted_idx))):
            candidate = sorted_idx[i]
            # Prefer candidates with different cost profile
            cost_diff = abs(own[first] - own[candidate])
            est_diff = abs(part_est[first] - part_est[candidate])

            # Score based on being cheap but different
            diversity_bonus = 0.02 * (cost_diff + est_diff)
            adjusted_score = scores[candidate] - diversity_bonus

            if adjusted_score < best_score:
                best_score = adjusted_score
                best_second = candidate

        # Ensure we return exactly 2 different indices
        result = np.array([int(first), int(best_second)], dtype=np.int32)

        # Safety check: ensure different
        if result[0] == result[1]:
            # Find alternative
            for i in range(20):
                if i != result[0]:
                    result[1] = i
                    break

        return result

    return choose
