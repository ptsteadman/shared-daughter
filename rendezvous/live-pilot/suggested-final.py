import json
import numpy as np

# One shared quadratic ridge model for each role. build() is run once on the
# 4096 practice boards; use() is deterministic and requires no communication.

def _features(p, role):
    p = np.asarray(p, dtype=float)
    n = p.shape[0]
    travel = p[:, role]
    work = p[:, role + 2]
    road = p[:, 4]
    x = np.column_stack([
        np.ones(n), travel, work, road,
        travel * travel, work * work, road * road,
        travel * work, travel * road, work * road
    ])
    return x

def _fit_role(X, Y, role):
    F = np.vstack([_features(x, role) for x in X])
    y = Y[:, :, role].reshape(-1).astype(float)
    # Centering plus a small ridge gives stable coefficients.
    mu = F.mean(axis=0)
    A = F - mu
    reg = 1e-3 * np.eye(A.shape[1])
    beta = np.linalg.solve(A.T @ A + reg, A.T @ y)
    intercept = float(y.mean() - mu @ beta)
    return [intercept] + beta.tolist()

def build(X, Y):
    X = np.asarray(X, dtype=float)
    Y = np.asarray(Y, dtype=float)
    model = [_fit_role(X, Y, 0), _fit_role(X, Y, 1)]
    return json.dumps({"coef": model}, separators=(",", ":"))

# Conservative fallback if a trained state is unavailable.
_FALLBACK = [
    [130.0, -1.0, -1.0, -8.0] + [0.0] * 6,
    [130.0, -1.0, -1.0, -8.0] + [0.0] * 6,
]

def _coef(state, role):
    if state:
        try:
            return np.asarray(json.loads(state)["coef"][role], dtype=float)
        except Exception:
            pass
    return np.asarray(_FALLBACK[role], dtype=float)

def _predict(public, role, state):
    f = _features(public, role)
    c = _coef(state, role)
    return np.clip(c[0] + f @ c[1:], 0.0, 100.0)

def _public_choice(public, state):
    f = _predict(public, 0, state)
    a = _predict(public, 1, state)
    return int(np.argmax(np.minimum(f, a)))

def _recommend(q, state):
    public = q["public"]
    own = np.asarray(q["own"], dtype=float)
    role = int(q.get("role", 0))
    other = _predict(public, 1 - role, state)
    return int(np.argmax(np.minimum(own, other)))

def use(state, q):
    phase = q.get("phase")
    if phase == "send":
        if not q.get("radio", False):
            return "0"
        return str(_recommend(q, state) + 1)

    if q.get("radio", False) and q.get("packets"):
        sites = []
        try:
            for packet in q["packets"]:
                packet = int(packet)
                if 1 <= packet <= 24:
                    sites.append(packet - 1)
        except Exception:
            sites = []
        if sites:
            return str(min(sites))

    return str(_public_choice(q["public"], state))
