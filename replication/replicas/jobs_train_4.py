import numpy as np

def fit(X, Y):
    rng = np.random.default_rng(1729)
    A = np.asarray(X, dtype=np.float64)
    T = np.asarray(Y, dtype=np.float64)
    n, m, _ = A.shape

    # Robust standardization, with extra polynomial terms for the cost tradeoff.
    med = np.median(A.reshape(-1, 2), axis=0)
    q = np.percentile(A.reshape(-1, 2), [25, 75], axis=0)
    sc = np.maximum(q[1] - q[0], 1e-6)

    def feats(Z):
        z = np.clip((np.asarray(Z, dtype=np.float64)[..., :2] - med) / sc, -8.0, 8.0)
        a, b = z[..., 0], z[..., 1]
        return np.stack((a, b, a*a, b*b, a*b, a*a*a, b*b*b,
                         a*a*b, a*b*b, np.tanh(a-b)), axis=-1)

    F = feats(A).reshape(n*m, 10)
    d, h = F.shape[1], 64
    W1 = rng.normal(0, 0.08, (d, h)); b1 = np.zeros(h)
    W2 = rng.normal(0, 0.08, (h, h)); b2 = np.zeros(h)
    W3 = rng.normal(0, 0.08, (h, 1));  b3 = np.zeros(1)
    params = [W1, b1, W2, b2, W3, b3]
    mt = [np.zeros_like(p) for p in params]
    vt = [np.zeros_like(p) for p in params]

    Q = T / np.maximum(T.sum(axis=1, keepdims=True), 1e-12)
    epochs = 500
    for t in range(1, epochs+1):
        H1 = np.tanh(F @ W1 + b1)
        H2 = np.tanh(H1 @ W2 + b2)
        L = (H2 @ W3 + b3).reshape(n, m)
        L -= L.max(axis=1, keepdims=True)
        E = np.exp(L); P = E / E.sum(axis=1, keepdims=True)
        G = ((P-Q).reshape(n*m, 1) / n)

        gW3 = H2.T @ G + 1e-4*W3; gb3 = G.sum(axis=0)
        dH2 = (G @ W3.T) * (1-H2*H2)
        gW2 = H1.T @ dH2 + 1e-4*W2; gb2 = dH2.sum(axis=0)
        dH1 = (dH2 @ W2.T) * (1-H1*H1)
        gW1 = F.T @ dH1 + 1e-4*W1; gb1 = dH1.sum(axis=0)
        grads = [gW1, gb1, gW2, gb2, gW3, gb3]

        lr = 0.003 * (1-t/(epochs+1))
        for i, (p, g) in enumerate(zip(params, grads)):
            mt[i] = 0.9*mt[i] + 0.1*g
            vt[i] = 0.999*vt[i] + 0.001*g*g
            p -= lr*(mt[i]/(1-0.9**t))/(np.sqrt(vt[i]/(1-0.999**t))+1e-8)

    def choose(x):
        z = feats(np.asarray(x, dtype=np.float64))
        a = np.tanh(z @ W1 + b1)
        a = np.tanh(a @ W2 + b2)
        s = (a @ W3 + b3).ravel()
        out = np.argsort(-s, kind="stable")[:2].astype(int)
        if out[0] == out[1]:
            out[1] = (out[0]+1) % len(s)
        return out
    return choose
