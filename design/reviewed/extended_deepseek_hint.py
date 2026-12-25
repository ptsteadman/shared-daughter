import numpy as np

np.random.seed(42)

class BilinearModel:
    def __init__(self, n_options=20, rank=8):
        self.n_options = n_options
        self.rank = rank
        self.W_own = None
        self.W_part = None
        self.b = None
        self.option_embeddings = None

    def fit(self, X, Y, epochs=80, lr=0.001, batch_size=64, verbose=False):
        n_samples = X.shape[0]
        self.option_embeddings = np.random.randn(self.n_options, self.rank) * 0.1
        self.W_own = np.random.randn(self.rank, 16) * 0.1
        self.W_part = np.random.randn(self.rank, 16) * 0.1
        self.b = np.zeros(self.n_options)

        for epoch in range(epochs):
            indices = np.random.permutation(n_samples)
            total_loss = 0
            for i in range(0, n_samples, batch_size):
                batch_idx = indices[i:i+batch_size]
                X_batch = X[batch_idx]
                Y_batch = Y[batch_idx]

                own_costs = X_batch[:, :, 0]
                part_ests = X_batch[:, :, 1]

                # Encode features
                own_features = self._extract_features(own_costs)
                part_features = self._extract_features(part_ests)

                # Bilinear interaction
                own_proj = own_features @ self.W_own.T
                part_proj = part_features @ self.W_part.T

                logits = np.zeros((len(batch_idx), self.n_options))
                for opt in range(self.n_options):
                    opt_emb = self.option_embeddings[opt]
                    own_term = np.sum(own_proj * opt_emb, axis=1)
                    part_term = np.sum(part_proj * opt_emb, axis=1)
                    logits[:, opt] = own_term + part_term + self.b[opt]

                # Softmax with temperature
                temp = 2.0
                exp_logits = np.exp(logits / temp - np.max(logits / temp, axis=1, keepdims=True))
                probs = exp_logits / np.sum(exp_logits, axis=1, keepdims=True)

                # Weighted loss favoring optimal splits
                weights = np.where(Y_batch > 0, 5.0, 1.0)
                loss = -np.mean(weights * Y_batch * np.log(probs + 1e-12))
                total_loss += loss * len(batch_idx)

                # Gradient step
                grad_probs = -weights * Y_batch / (probs + 1e-12) / len(batch_idx)
                grad_logits = probs * grad_probs - probs * np.sum(probs * grad_probs, axis=1, keepdims=True)
                grad_logits *= temp

                grad_b = np.sum(grad_logits, axis=0)
                grad_emb = np.zeros_like(self.option_embeddings)
                grad_W_own = np.zeros_like(self.W_own)
                grad_W_part = np.zeros_like(self.W_part)

                for opt in range(self.n_options):
                    opt_emb = self.option_embeddings[opt]
                    grad_emb[opt] += np.sum(own_proj * grad_logits[:, opt:opt+1], axis=0)
                    grad_emb[opt] += np.sum(part_proj * grad_logits[:, opt:opt+1], axis=0)

                    grad_W_own += np.sum(own_features.T[:, :, None] * opt_emb[None, :] * grad_logits[:, opt, None, None], axis=0)
                    grad_W_part += np.sum(part_features.T[:, :, None] * opt_emb[None, :] * grad_logits[:, opt, None, None], axis=0)

                # Update parameters
                self.option_embeddings -= lr * grad_emb
                self.W_own -= lr * grad_W_own
                self.W_part -= lr * grad_W_part
                self.b -= lr * grad_b

            if verbose and (epoch + 1) % 20 == 0:
                print(f"Epoch {epoch+1}, Loss: {total_loss / n_samples:.4f}")

        return self

    def _extract_features(self, costs):
        # Create feature representation
        features = np.zeros((costs.shape[0], 16))
        features[:, :10] = np.sort(costs, axis=1)[:, :10]
        features[:, 10] = np.mean(costs, axis=1)
        features[:, 11] = np.std(costs, axis=1)
        features[:, 12] = np.min(costs, axis=1)
        features[:, 13] = np.max(costs, axis=1)
        features[:, 14] = np.median(costs, axis=1)
        features[:, 15] = np.percentile(costs, 75, axis=1) - np.percentile(costs, 25, axis=1)
        return features

    def predict_scores(self, x):
        own_costs = x[:, 0]
        part_ests = x[:, 1]

        own_features = self._extract_features(own_costs.reshape(1, -1)).flatten()
        part_features = self._extract_features(part_ests.reshape(1, -1)).flatten()

        own_proj = own_features @ self.W_own.T
        part_proj = part_features @ self.W_part.T

        scores = np.zeros(self.n_options)
        for opt in range(self.n_options):
            opt_emb = self.option_embeddings[opt]
            scores[opt] = np.dot(own_proj, opt_emb) + np.dot(part_proj, opt_emb) + self.b[opt]

        return scores

class CorrelationAwareSelector:
    def __init__(self):
        self.model = None
        self.correlations = None

    def fit(self, X, Y):
        n_samples = X.shape[0]
        self.model = BilinearModel().fit(X, Y, epochs=60, lr=0.002, verbose=False)

        # Estimate correlation between own cost and partner estimate
        own_costs = X[:, :, 0]
        part_ests = X[:, :, 1]
        correlations = np.zeros(n_samples)
        for i in range(n_samples):
            valid = np.isfinite(own_costs[i]) & np.isfinite(part_ests[i])
            if np.sum(valid) >= 2:
                correlations[i] = np.corrcoef(own_costs[i, valid], part_ests[i, valid])[0, 1]
        self.avg_correlation = np.nanmean(correlations)

        return self

    def choose(self, x):
        scores = self.model.predict_scores(x)

        # Strategy 1: Top scoring options
        sorted_idx = np.argsort(scores)[::-1]
        candidates = sorted_idx[:6]

        # Strategy 2: Consider cost imbalance
        own_costs = x[:, 0]
        part_ests = x[:, 1]
        total_est = own_costs + part_ests
        total_sorted = np.argsort(total_est)
        candidates = np.unique(np.concatenate([candidates, total_sorted[:3]]))

        # Strategy 3: Diversity in selection
        # Ensure our two choices are not too similar in cost structure
        if len(candidates) >= 2:
            chosen = []
            # First pick - best score
            chosen.append(candidates[0])

            # Second pick - different from first
            remaining = [c for c in candidates if c != chosen[0]]
            if len(remaining) >= 1:
                # Pick one with most different cost
                cost_diff = np.abs(own_costs[remaining] - own_costs[chosen[0]])
                second_idx = remaining[np.argmax(cost_diff)]
                chosen.append(second_idx)
            else:
                # Fallback to second best score
                chosen.append(sorted_idx[1])

            # Ensure they are different
            if chosen[0] == chosen[1]:
                chosen[1] = sorted_idx[2]

            return chosen[:2]

        fallback = [sorted_idx[0], sorted_idx[1]]
        if fallback[0] == fallback[1]:
            fallback[1] = sorted_idx[2]
        return fallback

def fit(X, Y):
    selector = CorrelationAwareSelector()
    selector.fit(X, Y)
    return selector.choose
