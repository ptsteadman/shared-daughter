import numpy as np

def fit(X,Y):
    rng=np.random.default_rng(12345)
    D=1024

    def add(v,z,c):
        h=(int(c)*1000003+17)%D
        v[h]+=z

    def feats(e):
        v=np.zeros(D,np.float32)
        for i,(a,d,b) in enumerate(e):
            if a<0: continue
            s=(a+1)*80+(b+1)*16+d*4
            add(v,1.,s)
            add(v,1.,s+2000000+i)
            for j,(c,q,f) in enumerate(e):
                if j==i or c<0: continue
                o=(a==c)+2*(a==f)+4*(b==c)+8*(b==f)
                t=(c+1)*80+(f+1)*16+q*4
                add(v,1.,s*67+t+3000000+o*400000)
                add(v,.7,t*67+s+7000000+o*300000)
            # fixed endpoint/direction interactions
            add(v,1.,11000000+d*100+(a==0)*10+(b==0))
            add(v,1.,12000000+d*100+(a==1)*10+(b==1))
        return v

    F=np.stack([feats(z) for z in X]).astype(np.float32)
    n=len(Y); W=np.zeros((D,3),np.float32)
    order=rng.permutation(n)
    # Multiclass logistic regression over hashed unordered-view features.
    for ep in range(18):
        lr=.08/(1+ep*.28)
        for k in order:
            f=F[k]; p=f@W
            p-=p.max(); p=np.exp(p); p/=p.sum()
            p[int(Y[k])]-=1
            W-=lr*np.outer(f,p)
        W*=.9995

    def choose(x):
        valid=np.flatnonzero(x[:,0]>=0)
        if len(valid)==0: return 0
        return int(valid[np.argmax(feats(x)@W)])
    return choose
