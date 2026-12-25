def fit(X,Y):
    X=np.asarray(X,dtype=np.float64).copy(); Y=np.asarray(Y,dtype=np.float64).copy()
    n,k=X.shape[:2]; I=np.eye(k)
    def feats(A):
        a=np.asarray(A,dtype=np.float64)
        if a.ndim==2: a=a[None]
        c,e=a[...,0],a[...,1]; t=c+e
        z=lambda v:(v-v.mean(1,keepdims=True))/(v.std(1,keepdims=True)+1e-9)
        rc=c.argsort(1,kind="stable").argsort(1,kind="stable")/(k-1)
        rt=t.argsort(1,kind="stable").argsort(1,kind="stable")/(k-1)
        b=np.stack([c,e,t,c-e,z(c),z(e),z(t),z(c-e),rc,rt],2)
        return np.concatenate([b,np.tile(I,(a.shape[0],1,1))],2).astype(np.float64)
    F=feats(X); P=Y/(Y.sum(1,keepdims=True)+1e-12); d=F.shape[-1]; h=56; E=1100; lr=.025
    def one(seed):
        r=np.random.default_rng(seed)
        W1=r.normal(0,(1.0/d)**.5,(d,h)); b1=np.zeros(h)
        W2=r.normal(0,(1.0/h)**.5,(h,1)); b2=np.zeros(1)
        ps=[W1,b1,W2,b2]; ms=[np.zeros_like(p) for p in ps]; vs=[np.zeros_like(p) for p in ps]
        for it in range(E):
            H=np.tanh(F@W1+b1); L=H@W2+b2
            S=np.exp(L-L.max(1,keepdims=True)); S/=S.sum(1,keepdims=True)
            dL=(S[...,0]-P)/n; dW2=H.reshape(-1,h).T@dL.reshape(-1,1); db2=dL.sum().reshape(1)
            dH=(dL[...,None]@W2.T)*(1-H*H)
            dW1=F.reshape(-1,d).T@dH.reshape(-1,h); db1=dH.sum((0,1))
            gs=[dW1,db1,dW2,db2]; t=it+1
            for j in range(4):
                ms[j]=.9*ms[j]+.1*gs[j]; vs[j]=.999*vs[j]+.001*gs[j]*gs[j]
                mh=ms[j]/(1-.9**t); vh=vs[j]/(1-.999**t)
                ps[j]-=lr*mh/(np.sqrt(vh)+1e-8)
        return ps
    mods=[one(s) for s in (0,1,2)]
    def choose(x):
        G=feats(x)
        L=sum(np.tanh(G@m[0]+m[1])@m[2]+m[3] for m in mods)[0,:,0]/len(mods)
        q=np.argsort(-L,kind="stable")[:2]
        return [int(q[0]),int(q[1])]
    return choose
