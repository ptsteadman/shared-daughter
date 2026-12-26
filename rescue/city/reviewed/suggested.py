import numpy as np
_A="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"

def fit(X,Y):
    X=np.asarray(X,float); Y=np.asarray(Y,float)
    if X.size==0:
        w=np.array([3500.,2500.,-14.,-35.,-650.,-9.])
    else:
        P=np.c_[np.ones(len(X)),X[:,0]/1000.,X[:,1],X[:,2],X[:,3]/1000.,X[:,1]*X[:,2]/1000.]
        w=np.linalg.solve(P.T@P+np.eye(6)*1e-3,P.T@Y)
    def enc(site,prio,kind):
        o=max(0,min(6999,int(site)-38000))
        return kind+_A[o//4096]+_A[(o//64)%64]+_A[o%64]+str(max(0,min(9,int(prio))))
    def dec(m):
        if not isinstance(m,str) or len(m)<5 or m[0] not in "CS": return None
        try: o=_A.index(m[1])*4096+_A.index(m[2])*64+_A.index(m[3])
        except ValueError: return None
        return m[0],38000+o,int(m[4]) if m[4].isdigit() else 0
    def score(it,join):
        if "HP" in it:
            f=np.array([1,it["HP"]/1000.,it["damage"],it["buried"],it["distance_m"]/1000.,it["damage"]*it["buried"]/1000.])
            base=max(1.,float(f@w))/(it["distance_m"]/12.+it["buried"]*2.5+8.)
            if join:
                c,b=join
                base*=1.25 if it["buried"]>=30 and c<3 else 1./(1.+c)
            return base
        return it["area"]*it["floors"]/(it["distance_m"]+80.)
    def advise(menu,heard):
        if not heard:
            best=max(menu,key=lambda it:score(it,None),default=None)
            if best is None: return ""
            pri=min(9,int(score(best,None)))
            return enc(best["site"],pri,"C" if "HP" in best else "S")
        cs={}; ss=set()
        for _,m in heard.items():
            d=dec(m)
            if not d: continue
            k,site,p=d
            if k=="S": ss.add(site)
            else:
                c,b=cs.get(site,(0,0))
                cs[site]=(c+1,max(b,p))
        best=None; bs=-1e18
        for it in menu:
            if "HP" in it:
                j=cs.get(it["site"])
                s=score(it,j)
            else:
                if it["site"] in ss: continue
                s=score(it,None)
            if s>bs or (s==bs and best is not None and (it["site"],it["index"])<(best["site"],best["index"])):
                best=it; bs=s
        if best is not None: return str(best["index"])
        cand=[it for it in menu if "HP" not in it and it["site"] not in ss]
        if cand: return str(min(cand,key=lambda it:(it["site"],it["index"]))["index"])
        return str(min(menu,key=lambda it:it["index"])["index"])
    return advise
