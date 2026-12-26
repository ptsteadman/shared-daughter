import numpy as np

def _site_score(public, own=None):
    p = np.asarray(public, dtype=float)
    # Estimated readiness: public travel/work and road delay.
    # Larger road condition is treated as a larger delay.
    score = 130.0 - p[:, 1] - p[:, 3] - 8.0 * p[:, 4]
    if own is not None:
        own = np.asarray(own, dtype=float)
        # Blend observed readiness with the public estimate.
        score = 0.75 * own + 0.25 * score
    return score

def _best(public, own=None):
    s = _site_score(public, own)
    return int(np.argmax(s))

def use(state, q):
    public = q["public"]
    own = q["own"]
    role = int(q.get("role", 0))
    mine = _best(public, own)

    if q["phase"] == "send":
        if not q.get("radio", False):
            return "0"
        # Bytes 1..24 identify sites 0..23. Zero remains silence.
        return str(mine + 1)

    if q.get("radio", False) and q.get("packets"):
        a, b = [int(x) for x in q["packets"]]
        choices = []
        for x in (a, b):
            if 1 <= x <= 24:
                choices.append(x - 1)
        if choices:
            # Symmetric agreement rule known before play.
            return str(min(choices))

    # Silent rounds, silence packets, or malformed packets.
    return str(_best(public))
