import numpy as np

def fit(X,Y):
    X=np.asarray(X); Y=np.asarray(Y,dtype=int); n=len(Y)
    Eoh=np.eye(7); Doh=np.eye(5); Coh=np.eye(3); Poh=np.eye(6)

    def feat(v):
        v=np.asarray(v); out=[]
        for i,(a,d,b) in enumerate(v):
            z=[i]; aa,dd,bb=int(a),int(d),int(b)
            z += list(Eoh[aa+1])+list(Eoh[bb+1])+list(Doh[dd+1])
            ca=0 if aa<0 else (1 if aa<2 else 2); cb=0 if bb<0 else (1 if bb<2 else 2)
            z += list(Coh[ca])+list(Coh[cb])+list(np.eye(9)[ca*3+cb])
            cnt=np.sum(np.all(v[:,[0,2]]==aa,axis=1))+np.sum(np.all(v[:,[0,2]]==bb,axis=1)) if aa>=0 else 0
            deg=np.zeros(7,int)
            for q in v[:,[0,2]].ravel():
                if q>=0: deg[min(int(q),6)]+=1
            da=deg[min(aa,6)] if aa>=0 else 0; db=deg[min(bb,6)] if bb>=0 else 0
            z += [aa>=0,aa==0,aa==1,bb==0,bb==1,aa==bb,aa<bb,da,db,cnt]
            z += list(Poh[min(da,5)])+list(Poh[min(db,5)])
            rel=[]
            for j,(c,e,f) in enumerate(v):
                if j==i: continue
                cc,ee,ff=int(c),int(e),int(f)
                common=(aa==cc)+(aa==ff)+(bb==cc)+(bb==ff)
                sh=aa if aa==cc or aa==ff else (bb if bb==cc or bb==ff else -1)
                r=[cc>=0,common>0,common]+list(Eoh[sh+1])
                r += [aa==cc,aa==ff,bb==cc,bb==ff]
                r += list(Doh[ee+1])
                if dd>=0 and ee>=0:
                    r += list(np.eye(4)[(ee-dd)%4])
                else: r += [0,0,0,0]
                rel.append(r)
            rel.sort(key=lambda q:tuple(q))
            for r in rel: z += r
            dc=np.array([np.sum(v[:,1]==q) for q in range(-1,4)])
            touch0=np.sum((v[:,0]==0)|(v[:,2]==0)); touch1=np.sum((v[:,0]==1)|(v[:,2]==1))
            pairs=0
            for p in range(3):
                for q in range(p+1,3):
                    pairs += len(set(v[p,[0,2]])&set(v[q,[0,2]])-{-1})>0
            z += list(dc)+list(deg)+[touch0,touch1,pairs,pairs>=2,np.sum(v[:,0]>=0)]
            z += list(np.eye(3)[i])
            out.append(z)
        return np.array(out,float)

    F=np.stack([feat(x) for x in X])
    sh=F.shape; A=F.reshape(-1,sh[-1])
    mu=A.mean(0); sd=A.std(0)+1e-6
    F=((A-mu)/sd).reshape(sh)
    W=np.zeros(sh[-1]); m=np.zeros_like(W); s=np.zeros_like(W)
    eye=np.eye(3)[Y]; b1,b2,eps=.9,.999,1e-8
    for t in range(1,901):
        z=F@W; z-=z.max(1,keepdims=True)
        p=np.exp(z); p/=p.sum(1,keepdims=True)
        G=np.einsum('nkd,nk->d',F,p-eye)/n+1e-4*W
        m=b1*m+(1-b1)*G; s=b2*s+(1-b2)*G*G
        W-=.04*(m/(1-b1**t))/(np.sqrt(s/(1-b2**t))+eps)

    def choose(x):
        x=np.asarray(x); valid=x[:,0]>=0
        f=(feat(x)-mu)/sd; q=f@W
        q=np.where(valid,q,-1e30)
        return int(np.argmax(q))
    return choose
