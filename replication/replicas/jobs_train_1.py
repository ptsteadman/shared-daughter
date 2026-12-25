def fit(X, Y):
    X = np.asarray(X, dtype=float)
    Y = np.asarray(Y, dtype=float)
    n = X.shape[0]

    def feats(o, e):
        s = o + e
        d = o - e
        return np.stack([o, e, s, d, np.abs(d), o * o, e * e], axis=-1)

    F = feats(X[..., 0], X[..., 1])            # (n,20,7)
    d = F.shape[-1]
    mu = F.reshape(-1, d).mean(0)
    sd = F.reshape(-1, d).std(0) + 1e-9
    F = (F - mu) / sd

    T = Y / np.maximum(Y.sum(1, keepdims=True), 1e-9)
    w = np.zeros(d)
    lr, reg = 0.5, 1e-3
    for _ in range(1500):
        S = F @ w                               # (n,20)
        S = S - S.max(1, keepdims=True)
        P = np.exp(S)
        P /= P.sum(1, keepdims=True)
        G = P - T
        g = np.einsum('ndf,nd->f', F, G) / n + reg * w
        w -= lr * g

    def choose(x):
        x = np.asarray(x, dtype=float)
        f = (feats(x[:, 0], x[:, 1]) - mu) / sd
        s = f @ w
        order = np.lexsort((np.arange(len(s)), -s))
        return [int(order[0]), int(order[1])]

    return choose
