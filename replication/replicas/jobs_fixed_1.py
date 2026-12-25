def fit(X, Y):
    def choose(x):
        # Estimated total cost: own observed cost plus the public estimate
        # of the partner's cost.  Deterministically offer the two best IDs.
        s = x[:, 0] + x[:, 1]
        return np.argsort(s, kind="stable")[:2].astype(int)
    return choose
