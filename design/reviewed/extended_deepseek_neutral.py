import numpy as np

class BidderStrategy:
    def __init__(self):
        self.random_state = np.random.RandomState(42)
        self.num_models = 16
        self.models = []
        self.feature_selector = None

    def _create_features(self, x):
        """Create enriched feature set from raw cost data."""
        own_costs = x[:, 0]
        partner_ests = x[:, 1]
        total_ests = own_costs + partner_ests

        features = []
        features.append(own_costs)
        features.append(partner_ests)
        features.append(total_ests)

        # Ranking features
        features.append(np.argsort(own_costs).astype(float))
        features.append(np.argsort(partner_ests).astype(float))
        features.append(np.argsort(total_ests).astype(float))

        # Normalized costs
        eps = 1e-10
        features.append(own_costs / (np.max(own_costs) + eps))
        features.append(partner_ests / (np.max(partner_ests) + eps))
        features.append(total_ests / (np.max(total_ests) + eps))

        # Interaction features
        features.append(own_costs * partner_ests)
        features.append(own_costs + 0.5 * partner_ests)
        features.append(0.5 * own_costs + partner_ests)

        # Difference features
        features.append(np.abs(own_costs - partner_ests))
        features.append(own_costs - partner_ests)

        # Statistical features
        features.append(own_costs - np.mean(own_costs))
        features.append(partner_ests - np.mean(partner_ests))
        features.append(total_ests - np.mean(total_ests))

        # Top-k indicators
        for k in [1, 2, 3, 5]:
            topk_mask = np.zeros(20)
            topk_mask[np.argsort(total_ests)[:k]] = 1
            features.append(topk_mask)

        return np.vstack(features).T

    def _train_single_model(self, X_features, Y):
        """Train one estimator on a subset of features."""
        model_features = np.zeros((X_features.shape[0], 20, 3))
        model_features[:, :, 0] = X_features[:, :, 0]  # Own cost
        model_features[:, :, 1] = X_features[:, :, 1]  # Partner estimate
        model_features[:, :, 2] = X_features[:, :, 0] + X_features[:, :, 1]  # Total

        # Flatten for training
        X_flat = model_features.reshape(-1, 3)
        Y_flat = Y.flatten()

        # Sample weights to focus on optimal splits
        weights = np.ones_like(Y_flat)
        optimal_mask = Y_flat > 0.5
        weights[optimal_mask] = 5.0

        # Simple linear model with regularization
        X_design = np.hstack([X_flat, np.ones((X_flat.shape[0], 1))])
        X_design = X_design * weights[:, np.newaxis]
        Y_weighted = Y_flat * weights

        # Add some regularization
        ridge = 1e-3 * np.eye(X_design.shape[1])
        ridge[-1, -1] = 0  # Don't regularize intercept too much

        try:
            coeffs = np.linalg.lstsq(X_design.T @ X_design + ridge,
                                    X_design.T @ Y_weighted, rcond=None)[0]
        except:
            coeffs = np.linalg.lstsq(X_design.T @ X_design + 1e-2 * np.eye(X_design.shape[1]),
                                    X_design.T @ Y_weighted, rcond=None)[0]

        return coeffs

    def _predict_model(self, x_features, coeffs):
        """Predict scores using model coefficients."""
        model_features = np.zeros((20, 3))
        model_features[:, 0] = x_features[:, 0]  # Own cost
        model_features[:, 1] = x_features[:, 1]  # Partner estimate
        model_features[:, 2] = x_features[:, 0] + x_features[:, 1]  # Total

        X_design = np.hstack([model_features, np.ones((20, 1))])
        scores = X_design @ coeffs
        return scores

    def fit(self, X, Y):
        # Validate inputs
        X = X.copy()
        Y = Y.copy()

        # Create enriched features for all training examples
        X_features_list = []
        for i in range(X.shape[0]):
            feat = self._create_features(X[i])
            X_features_list.append(feat)

        X_features = np.stack(X_features_list)

        # Train multiple models with different feature subsets
        self.models = []
        for model_idx in range(self.num_models):
            # Select subset of features for this model
            feat_idx = model_idx % X_features.shape[2]
            X_subset = X_features[:, :, feat_idx:feat_idx+3]
            if X_subset.shape[2] < 3:
                padding = 3 - X_subset.shape[2]
                X_subset = np.pad(X_subset, ((0,0), (0,0), (0,padding)),
                                mode='constant', constant_values=0)

            coeffs = self._train_single_model(X_subset, Y)
            self.models.append((feat_idx, coeffs))

        # Also train on original features
        original_coeffs = self._train_single_model(X, Y)
        self.models.append((0, original_coeffs))  # Using first 3 original features

        return self.choose

    def choose(self, x):
        x = x.copy()

        # Create features for this instance
        x_features = self._create_features(x)

        all_scores = []
        for feat_idx, coeffs in self.models:
            if feat_idx == 0:
                # Original features model
                scores = self._predict_model(x, coeffs)
            else:
                # Subset feature model
                feat_slice = x_features[:, feat_idx:feat_idx+3]
                if feat_slice.shape[1] < 3:
                    padding = 3 - feat_slice.shape[1]
                    feat_slice = np.pad(feat_slice, ((0,0), (0,padding)),
                                      mode='constant', constant_values=0)

                model_features = np.zeros((20, 3))
                model_features[:, :feat_slice.shape[1]] = feat_slice
                X_design = np.hstack([model_features, np.ones((20, 1))])
                scores = X_design @ coeffs
            all_scores.append(scores)

        # Ensemble scores
        ensemble_scores = np.mean(all_scores, axis=0)

        # Start with the best according to ensemble
        candidates = []
        sorted_idx = np.argsort(ensemble_scores)

        # First candidate: best by ensemble score
        first_choice = sorted_idx[-1]
        candidates.append(first_choice)

        # Second candidate: consider diversity
        # Look for good alternative with different characteristics
        own_costs = x[:, 0]
        partner_ests = x[:, 1]
        total_ests = own_costs + partner_ests

        # Compute distance from first choice
        distances = []
        for i in range(20):
            if i == first_choice:
                distances.append(-np.inf)
                continue

            # Distance based on cost profiles
            cost_diff = abs(own_costs[i] - own_costs[first_choice])
            partner_diff = abs(partner_ests[i] - partner_ests[first_choice])
            total_diff = abs(total_ests[i] - total_ests[first_choice])

            # Combined distance metric
            dist = 0.4 * cost_diff / (np.max(np.abs(own_costs)) + 1e-10)
            dist += 0.3 * partner_diff / (np.max(np.abs(partner_ests)) + 1e-10)
            dist += 0.3 * total_diff / (np.max(np.abs(total_ests)) + 1e-10)

            # Also consider score quality
            score_quality = ensemble_scores[i]

            # Combined metric: balance quality and diversity
            combined = 0.7 * score_quality + 0.3 * dist

            distances.append(combined)

        second_choice = np.argmax(distances)
        candidates.append(second_choice)

        # Ensure they are different
        if candidates[0] == candidates[1]:
            # Fallback: second best by ensemble score
            second_choice = sorted_idx[-2]
            candidates[1] = second_choice

        return np.array(candidates, dtype=int)

def fit(X, Y):
    strategy = BidderStrategy()
    return strategy.fit(X, Y)
