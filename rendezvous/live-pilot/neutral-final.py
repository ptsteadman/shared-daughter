ROAD_DELAY = 6

def _est_pair(public, i):
    ft, at, fw, aw, road = public[i]
    return 130 - max(ft + fw, at + aw) - ROAD_DELAY * road

def _est_other(public, i, role):
    ft, at, fw, aw, road = public[i]
    cost = (at + aw) if role == 0 else (ft + fw)
    return 130 - cost - ROAD_DELAY * road

def _best_public(public):
    best, bi = -10**9, 0
    for i in range(24):
        e = _est_pair(public, i)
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
            v = min(own[i], _est_other(pub, i, role))
            if v > best:
                best, bi = v, i
        return {"send": bi + 1,
                "note": "propose site %d (min of my actual and their est)" % bi}
    if q.get("radio") and q.get("packets"):
        fb, ab = q["packets"]
        if fb and ab:
            a, b = fb - 1, ab - 1
            if a == b:
                return {"choose": a, "note": "bytes match"}
            ea, eb = _est_pair(pub, a), _est_pair(pub, b)
            site = a if (ea > eb or (ea == eb and a < b)) else b
            return {"choose": site,
                    "note": "candidates %d,%d est %d vs %d" % (a, b, ea, eb)}
    site = _best_public(pub)
    return {"choose": site, "note": "public-best deterministic pick"}
