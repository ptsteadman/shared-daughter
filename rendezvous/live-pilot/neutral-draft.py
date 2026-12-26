ROAD_DELAY = 6

def _est(public, i):
    ft, at, fw, aw, road = public[i]
    return 130 - max(ft + fw, at + aw) - ROAD_DELAY * road

def _best_public(public):
    best, bi = -10**9, 0
    for i in range(24):
        e = _est(public, i)
        if e > best:
            best, bi = e, i
    return bi

def use(state, q):
    pub = q["public"]
    role = q["role"]
    if q["phase"] == "send":
        if not q.get("radio"):
            return {"send": 0}
        own = q["own"]
        best, bi = -10**9, 0
        for i in range(24):
            # own actual readiness is already given; rank by it
            if own[i] > best:
                best, bi = own[i], i
        return {"send": bi + 1, "note": "site %d (my best readiness %d)" % (bi, best)}
    # choose phase
    if q.get("radio") and q.get("packets"):
        fb, ab = q["packets"]
        a, b = fb - 1, ab - 1
        if fb == 0 or ab == 0:
            site = _best_public(pub)
            return {"choose": site, "note": "silence seen; public-best fallback"}
        if a == b:
            return {"choose": a, "note": "bytes match"}
        ea, eb = _est(pub, a), _est(pub, b)
        site = a if (ea > eb or (ea == eb and a < b)) else b
        return {"choose": site,
                "note": "candidates %d,%d est %.1f vs %.1f" % (a, b, ea, eb)}
    site = _best_public(pub)
    return {"choose": site, "note": "silent round: public-best deterministic pick"}
