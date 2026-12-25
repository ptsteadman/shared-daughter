import numpy as np

np.random.seed(42)

class BidderAgent:
    def __init__(self):
        self.own_model = None
        self.partner_model = None
        self.combined_model = None
        self.feature_means = None
        self.feature_stds = None

    def _prepare_features(self, X):
        n_samples, n_options, n_features = X.shape
        features = np.zeros((n_samples, n_options, 4))

        # Original features
        features[:, :, :2] = X

        # Additional derived features
        own_costs = X[:, :, 0]
        partner_ests = X[:, :, 1]

        # Normalize per sample
        own_min = own_costs.min(axis=1, keepdims=True)
        own_max = own_costs.max(axis=1, keepdims=True)
        own_range = own_max - own_min
        own_range[own_range == 0] = 1
        features[:, :, 2] = (own_costs - own_min) / own_range

        partner_min = partner_ests.min(axis=1, keepdims=True)
        partner_max = partner_ests.max(axis=1, keepdims=True)
        partner_range = partner_max - partner_min
        partner_range[partner_range == 0] = 1
        features[:, :, 3] = (partner_ests - partner_min) / partner_range

        return features

    def _train_model(self, features, targets):
        n_samples, n_options, n_feat = features.shape
        X_flat = features.reshape(-1, n_feat)
        y_flat = targets.reshape(-1)

        # Use weighted samples based on target importance
        weights = np.where(y_flat > 0.5, 5.0, 1.0)

        # Simple linear model with regularization
        X_with_bias = np.hstack([X_flat, np.ones((X_flat.shape[0], 1))])
        XW = X_with_bias * weights[:, np.newaxis]
        yW = y_flat * weights

        # Ridge regression solution
        reg = 1e-3
        coeffs = np.linalg.solve(
            XW.T @ X_with_bias + reg * np.eye(X_with_bias.shape[1]),
            XW.T @ y_flat
        )

        return coeffs

    def _predict_scores(self, coeffs, features):
        n_options = features.shape[0]
        X_with_bias = np.hstack([features, np.ones((n_options, 1))])
        return X_with_bias @ coeffs

    def fit(self, X, Y):
        # Prepare features
        features = self._prepare_features(X)

        # Train model to predict optimal splits
        self.combined_model = self._train_model(features, Y)

        # Store normalization stats (not used in deployment, just for consistency)
        self.feature_means = features.mean(axis=(0, 1))
        self.feature_stds = features.std(axis=(0, 1))

        return self.choose

    def choose(self, x):
        # Prepare features for single sample
        n_options = x.shape[0]
        features_single = np.zeros((n_options, 4))
        features_single[:, :2] = x

        # Normalize like in training
        own_min = x[:, 0].min()
        own_max = x[:, 0].max()
        own_range = own_max - own_min
        if own_range == 0:
            features_single[:, 2] = 0.5
        else:
            features_single[:, 2] = (x[:, 0] - own_min) / own_range

        partner_min = x[:, 1].min()
        partner_max = x[:, 1].max()
        partner_range = partner_max - partner_min
        if partner_range == 0:
            features_single[:, 3] = 0.5
        else:
            features_single[:, 3] = (x[:, 1] - partner_min) / partner_range

        # Predict scores for all options
        scores = self._predict_scores(self.combined_model, features_single)

        # Select two distinct offers
        # First: best predicted optimal
        first_idx = np.argmax(scores)

        # Second: best among remaining, with diversity consideration
        remaining_mask = np.ones(n_options, dtype=bool)
        remaining_mask[first_idx] = False

        # Combine score with cost consideration for diversity
        remaining_scores = scores[remaining_mask]

        # Also consider options with low own cost (since we want to minimize sum)
        own_costs = x[:, 0]
        remaining_costs = own_costs[remaining_mask]

        # Normalize both for combined score
        if remaining_scores.max() > remaining_scores.min():
            norm_scores = (remaining_scores - remaining_scores.min()) / (remaining_scores.max() - remaining_scores.min())
        else:
            norm_scores = np.ones_like(remaining_scores) * 0.5

        if remaining_costs.max() > remaining_costs.min():
            norm_costs = 1 - (remaining_costs - remaining_costs.min()) / (remaining_costs.max() - remaining_costs.min())
        else:
            norm_costs = np.ones_like(remaining_costs) * 0.5

        # Weighted combination favoring predicted optimal but also low cost
        combined = 0.7 * norm_scores + 0.3 * norm_costs
        second_relative_idx = np.argmax(combined)

        # Map back to original index
        remaining_indices = np.where(remaining_mask)[0]
        second_idx = remaining_indices[second_relative_idx]

        return int(first_idx), int(second_idx)

def fit(X, Y):
    agent = BidderAgent()
    return agent.fit(X, Y)
