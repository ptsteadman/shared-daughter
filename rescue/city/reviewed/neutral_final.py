import numpy as np

def fit(X, Y):
    # Practice: ridge underperforms fixed rule max(HP-40*damage,0); use fixed rule.
    def enc(site, tier, mode):
        v = site % 9025
        b = [ord(mode), 33 + v // 95, 33 + v % 95, 33 + int(tier)]
        return ''.join(map(chr, b + [(b[0] ^ b[1] ^ b[2] ^ b[3]) % 94 + 33]))

    def dec(m):
        if not isinstance(m, str) or len(m) != 5:
            return None
        o = [ord(c) for c in m]
        if any(c < 32 or c > 126 for c in o):
            return None
        if (o[0] ^ o[1] ^ o[2] ^ o[3]) % 94 + 33 != o[4]:
            return None
        return chr(o[0]), (o[1] - 33) * 95 + o[2] - 33, o[3] - 33

    def survival(it):
        return max(it['HP'] - 40.0 * it['damage'], 0.0)

    def score(it):
        if 'HP' in it:
            denom = it['distance_m'] + 30.0 * it['buried'] + 200.0 * it['damage'] + 1.0
            return survival(it) / denom
        return it['area'] * it['floors'] / (it['distance_m'] + 300.0)

    def tier_of(it):
        if 'HP' in it:
            return max(0, min(94, int(94 * survival(it) / 2000.0)))
        return max(0, min(94, int(94 * score(it) / 100.0)))

    def advise(menu, heard):
        menu = list(menu or [])
        for k, it in enumerate(menu):
            it.setdefault('index', k)

        if not heard:
            if not menu:
                return "~~~~~"
            best = max(menu, key=score)
            return enc(best['site'], tier_of(best), 'R' if 'HP' in best else 'S')

        claims = {}
        for s, m in (heard or {}).items():
            d = dec(m)
            if d:
                mode, code, tier = d
                cur = claims.get(code)
                if cur is None or (tier, -int(s)) > (cur[0], -cur[1]):
                    claims[code] = (tier, int(s), mode)

        resc = [i for i in menu if 'HP' in i]
        if resc:
            claimed = [i for i in resc if i['site'] % 9025 in claims]
            own = max(resc, key=score)
            if claimed:
                c = max(claimed, key=lambda i: (claims[i['site'] % 9025][0], score(i), -i['site']))
                if score(own) > 1.35 * max(score(c), 1e-12):
                    return str(own['index'])
                return str(c['index'])
            return str(own['index'])

        me = min(heard) if heard else 0
        av = [i for i in menu if i['site'] % 9025 not in claims]
        if not av:
            return str(max(menu, key=score)['index']) if menu else "0"
        av.sort(key=lambda i: (i['site'] % 12 != me % 12, i['distance_m'], i['site']))
        return str(av[0]['index'])

    return advise
