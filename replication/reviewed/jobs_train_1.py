import numpy as np

def fit(X,Y):
    X=np.asarray(X,dtype=float).copy(); Y=np.asarray(Y,dtype=float).copy()
    n=X.shape[0]

    def prep(v):
        c=v[:,:,0]; e=v[:,:,1]; s=c+e
        mc=c.mean(); me=e.mean(); ms=s.mean()
        sc=c.std()+1e-6; se=e.std()+1e-6; ss=s.std()+1e-6
        c=(c-mc)/sc; e=(e-me)/se; s=(s-ms)/ss
        rc=np.argsort(np.argsort(v[:,:,0],1),1)/19.
        re=np.argsort(np.argsort(v[:,:,1],1),1)/19.
        rs=np.argsort(np.argsort(v[:,:,0]+v[:,:,1],1),1)/19.
        cen=np.stack((c-c.mean(1,keepdims=True),e-e.mean(1,keepdims=True),s-s.mean(1,keepdims=True)),2)
        dmin=np.stack((c-c.min(1,keepdims=True),e-e.min(1,keepdims=True),s-s.min(1,keepdims=True)),2)
        sd=np.stack((c.std(1,keepdims=True),e.std(1,keepdims=True),s.std(1,keepdims=True)),2)
        lo=np.stack((c.min(1,keepdims=True),e.min(1,keepdims=True),s.min(1,keepdims=True)),2)
        sd=np.repeat(sd,20,1); lo=np.repeat(lo,20,1)
        p=c*e; a=np.abs(c-e)
        p=(p-p.mean())/(p.std()+1e-6); a=(a-a.mean())/(a.std()+1e-6)
        return np.concatenate((c[:,:,None],e[:,:,None],s[:,:,None],rc[:,:,None],re[:,:,None],rs[:,:,None],cen,dmin,sd,lo,p[:,:,None],a[:,:,None]),2)

    F=prep(X).reshape(-1,Fdim if False else prep(X[:1]).shape[-1])
    d=F.shape[1]; F=F.reshape(n,20,d)
    fm=F.mean((0,1)); fs=F.std((0,1))+1e-6
    F=((F-fm)/fs).reshape(n*20,d)
    T=Y/(Y.sum(1,keepdims=True)+1e-12)
    models=[]

    for seed in (1,7,23):
        r=np.random.RandomState(seed)
        h1,h2=32,16
        P=[r.normal(0,(2/d)**.5,(d,h1)),np.zeros(h1),
           r.normal(0,(2/h1)**.5,(h1,h2)),np.zeros(h2),
           r.normal(0,(2/h2)**.5,(h2,1)),np.zeros(1)]
        M=[np.zeros_like(p) for p in P]; V=[np.zeros_like(p) for p in P]
        E=170; t=0
        for ep in range(E):
            t+=1
            z1=F@P[0]+P[1]; a1=np.maximum(z1,0)
            z2=a1@P[2]+P[3]; a2=np.maximum(z2,0)
            z3=(a2@P[4]+P[5]).reshape(n,20)
            z3-=z3.max(1,keepdims=True); q=np.exp(z3); q/=q.sum(1,keepdims=True)
            dz=(q-T).reshape(-1,1)/n
            g=[None]*6
            g[4]=a2.T@dz+1e-5*P[4]; g[5]=dz.sum(0)
            da=dz@P[4].T; da[z2<=0]=0
            g[2]=a1.T@da+1e-5*P[2]; g[3]=da.sum(0)
            da=da@P[2].T; da[z1<=0]=0
            g[0]=F.T@da+1e-5*P[0]; g[1]=da.sum(0)
            lr=.004*(.08+.92*(1+np.cos(np.pi*ep/E))/2)
            for j in range(6):
                M[j]=.9*M[j]+.1*g[j]; V[j]=.999*V[j]+.001*g[j]*g[j]
                P[j]-=lr*(M[j]/(1-.9**t))/(np.sqrt(V[j]/(1-.999**t))+1e-8)
        models.append(P)

    def choose(x):
        f=(prep(np.asarray(x,dtype=float).reshape(1,20,2)).reshape(20,d)-fm)/fs
        sc=np.zeros(20)
        for P in models:
            a=np.maximum(f@P[0]+P[1],0)
            a=np.maximum(a@P[2]+P[3],0)
            sc+=(a@P[4]+P[5]).ravel()
        return [int(i) for i in np.argsort(-sc,kind='mergesort')[:2]]

    return choose
