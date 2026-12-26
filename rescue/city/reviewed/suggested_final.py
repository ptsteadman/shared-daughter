import numpy as np
_A="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"

def fit(X,Y):
    X=np.asarray(X,float); Y=np.asarray(Y,float)
    # Practice showed regression is worse than the survival baseline; keep only a tiny bounded correction.
    corr=0.0
    if X.size and len(X)>=8:
        try:
            base=np.maximum(X[:,0]-40.0*X[:,1],0.0)
            r=Y-base
            corr=float(np.clip(np.mean(r),-25.0,25.0))
        except Exception:
            corr=0.0

    def ok(site):
        try:
            return 38000<=int(site)<=44999
        except Exception:
            return False

    def enc(site,prio,kind):
        if not ok(site): return ""
        o=max(0,min(6999,int(site)-38000))
        p=max(0,min(9,int(prio)))
        return kind+_A[o//4096]+_A[(o//64)%64]+_A[o%64]+str(p)

    def dec(m):
        if not isinstance(m,str) or len(m)!=5 or m[0] not in "CS" or not m[4].isdigit():
            return None
        try:
            o=_A.index(m[1])*4096+_A.index(m[2])*64+_A.index(m[3])
        except ValueError:
            return None
        site=38000+o
        if not ok(site): return None
        return m[0],site,int(m[4])

    def time_cost(it):
        return float(it.get("distance_m",0))/12.0+float(it.get("buried",0))*2.5+8.0

    def civ_score(it,claim):
        hp=float(it.get("HP",0)); dmg=float(it.get("damage",0)); bur=float(it.get("buried",0))
        t=time_cost(it)
        surv=max(hp-dmg*t,0.0)+corr
        val=(surv+1.0)/max(t,1.0)
        if claim:
            c,p=claim
            if bur>=30.0 and c<3:
                val*=1.15+0.05*c
            elif c>=3:
                val*=0.05
            else:
                val/= (1.0+c)
        return val

    def search_score(it):
        return float(it.get("area",0))*float(it.get("floors",1))/(float(it.get("distance_m",0))+80.0)

    def rank(menu,claims,searches):
        best=None; bs=-1e100
        for it in menu:
            site=int(it.get("site",-1))
            if "HP" in it:
                s=civ_score(it,claims.get(site))
            else:
                if site in searches: continue
                s=search_score(it)
            key=(int(it.get("index",10**9)),site)
            if best is None or s>bs or (s==bs and key<(int(best.get("index",10**9)),int(best.get("site",-1)))):
                best=it; bs=s
        return best,bs

    def advise(menu,heard):
        menu=list(menu or [])
        if not menu: return "" if not heard else "0"
        if not heard:
            best,bs=rank(menu,{},set())
            if best is None: return ""
            pri=max(0,min(9,int(bs)))
            return enc(best.get("site",-1),pri,"C" if "HP" in best else "S")
        claims={}; searches=set()
        for _,m in (heard or {}).items():
            d=dec(m)
            if not d: continue
            k,site,p=d
            if k=="S": searches.add(site)
            else:
                c,op=claims.get(site,(0,0))
                claims[site]=(c+1,max(op,p))
        best,_=rank(menu,claims,searches)
        if best is not None:
            return str(int(best.get("index",0)))
        cand=[it for it in menu if "HP" not in it and int(it.get("site",-1)) not in searches]
        if cand:
            return str(int(min(cand,key=lambda it:(int(it.get("index",10**9)),int(it.get("site",-1)))).get("index",0)))
        return str(int(min(menu,key=lambda it:int(it.get("index",10**9))).get("index",0)))

    return advise
