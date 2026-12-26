import numpy as np

def fit(X, Y):
    X = np.asarray(X, float)
    Y = np.asarray(Y, float)
    # Ridge regression on [HP, damage, buried, distance, bias]
    A = np.c_[X, np.ones(len(X))]
    w = np.linalg.solve(A.T @ A + 1e-3 * np.eye(A.shape[1]), A.T @ Y)

    def enc(site, tier, mode):
        v = site % 9025
        b = [ord(mode), 33 + v // 95, 33 + v % 95, 33 + int(tier)]
        return ''.join(map(chr, b + [(b[0] ^ b[1] ^ b[2] ^ b[3]) % 94 + 33]))

    def dec(m):
        if len(m) != 5:
            return None
        o = list(map(ord, m))  # FIX: map object is not subscriptable
        if (o[0] ^ o[1] ^ o[2] ^ o[3]) % 94 + 33 != o[4]:
            return None
        return chr(o[0]), (o[1] - 33) * 95 + o[2] - 33, o[3] - 33

    def score(it):
        if 'HP' in it:
            t = np.array([it['HP'], it['damage'], it['buried'], it['distance_m'], 1.0])
            pred = float(t @ w)
            denom = it['distance_m'] + 30 * it['buried'] + 200 * it['damage'] + 1.0
            return pred / denom
        return it['area'] * it['floors'] / (it['distance_m'] + 300.0)

    def advise(menu, heard):
        # --- Before radio: broadcast our best target ---
        if not heard:
            if not menu:
                return "~~~~~"  # fallback: no valid menu, stay silent-ish
            best = max(menu, key=score)
            mode = 'R' if 'HP' in best else 'S'
            # normalize score to a 0..94 tier (heuristic scaling)
            raw = score(best)
            tier = max(0, min(94, int(94 * raw / 10000.0)))
            return enc(best['site'], tier, mode)

        # --- After radio: decode all claims ---
        # claims: site_code -> (tier, sender, mode)
        claims = {}
        for s, m in heard.items():
            d = dec(m)
            if d:
                mode, code, tier = d
                # keep highest tier, then lowest sender for tie-breaking
                if code not in claims or (tier, -s) > (claims[code][0], -claims[code][1]):
                    claims[code] = (tier, s, mode)

        resc = [i for i in menu if 'HP' in i]
        if resc:
            # If any of our rescue sites were claimed by others, converge on the
            # highest-tier claimed rescue present in our menu.
            claimed_resc = [i for i in resc if i['site'] % 9025 in claims]
            if claimed_resc:
                # pick highest tier claim, then best score, then lowest site
                c = max(claimed_resc,
                        key=lambda i: (claims[i['site'] % 9025][0], score(i), -i['site']))
                # but if our own best is clearly (>35%) better, keep it
                own_best = max(resc, key=score)
                if score(own_best) > 1.35 * score(c):
                    return str(own_best['index'])
                return str(c['index'])
            # no claimed rescue in our menu: take our best rescue
            return str(max(resc, key=score)['index'])

        # --- Search phase ---
        claimed_codes = set(claims)
        me = min(heard) if heard else 0
        av = [i for i in menu if i['site'] % 9025 not in claimed_codes]
        if not av:
            # all our search sites claimed by others: fall back to best-scoring
            # (least-bad duplicate) or any menu item
            if menu:
                return str(max(menu, key=score)['index'])
            return "0"
        # prefer site reserved for our number, then nearest
        av.sort(key=lambda i: (i['site'] % 12 != me % 12, i['distance_m']))
        return str(av[0]['index'])

    return advise
