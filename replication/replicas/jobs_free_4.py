import numpy as np

def fit(X, Y):
    X = np.asarray(X, float)
    Y = np.asarray(Y, float)
    n, m, _ = X.shape

    mu = X.reshape(-1, 2).mean(0)
    sd = X.reshape(-1, 2).std(0) + 1e-8

    def rank(v):
        q = np.argsort(np.argsort(v, axis=1), axis=1)
        return q / max(1, m - 1) - 0.5

    def feats(Z):
        z = (Z - mu) / sd
        a, b = z[..., 0], z[..., 1]
        t, d = a + b, a - b
        st = t.std(1, keepdims=True) + 1e-6
        sa = a.std(1, keepdims=True) + 1e-6
        f = np.stack((
            a, b, t, d, a * a, b * b, a * b,
            rank(a), rank(b), rank(t),
            (t - t.min(1, keepdims=True)) / st,
            (a - a.min(1, keepdims=True)) / sa,
            t - t.mean(1, keepdims=True),
            np.ones_like(a)
        ), -1)
        return f

    F = feats(X)
    p = F.shape[-1]
    T = Y / np.maximum(Y.sum(1, keepdims=True), 1e-12)

    # Multiclass logistic scorer shared by all 20 split IDs.
    w = np.zeros(p)
    v1 = np.zeros(p)
    v2 = np.zeros(p)
    lr = 0.02
    for k in range(1, 5001):
        S = np.einsum("nmp,p->nm", F, w)
        S -= S.max(1, keepdims=True)
        P = np.exp(S)
        P /= P.sum(1, keepdims=True)
        g = np.einsum("nmp,nm->p", F, P - T) / n
        v1 = 0.9 * v1 + 0.1 * g
        v2 = 0.999 * v2 + 0.001 * g * g
        w -= lr * (v1 / (1 - 0.9**k)) / (
            np.sqrt(v2 / (1 - 0.999**k)) + 1e-8
        )

    # A common focal fallback guarantees that the two bidders overlap.
    counts = np.zeros(m)
    for i in range(m):
        counts[i] = Y[:, i].sum()
    focal = int(np.argmax(counts))

    def choose(x):
        z = np.asarray(x, float).reshape(1, m, 2)
        s = feats(z)[0] @ w
        r = np.argsort(-s, kind="stable")
        a = int(r[0])
        if a != focal:
            return (a, focal)
        return (a, int(r[1]))

    return choose
