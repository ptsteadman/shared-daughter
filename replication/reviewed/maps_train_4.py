import numpy as np

def fit(X,Y):
    X=np.asarray(X); Y=np.asarray(Y,dtype=np.int64)
    N=X.shape[0]

    def feats(A):
        A=np.asarray(A)
        single=A.ndim==2
        if single: A=A[None,:,:]
        v=(A.reshape(A.shape[0],9)+1).astype(np.int64)
        n=v.shape[0]
        ids=[]
        # singleton field values
        p=np.arange(9,dtype=np.int64)
        ids.append(v+p[None,:]*7)                      # 63
        # all ordered-position pair conjunctions
        q=[]
        for i in range(9):
            for j in range(i+1,9):
                q.append(v[:,i]*7+v[:,j]+(i*9+j)*49)
        ids.append(np.stack(q,1))                      # +1764
        # exact triple for each listed edge
        e=v.reshape(n,3,3)
        s=e[:,:,0]*49+e[:,:,1]*7+e[:,:,2]
        ids.append(s.reshape(n,3)+np.arange(3)*343)    # +1029
        # hashed conjunctions between whole edge triples
        z=[]
        for i in range(3):
            for j in range(i+1,3):
                a=s[:,i]; b=s[:,j]
                z.append((a*733+b*389+(i*3+j)*977)%4096)
        ids.append(np.stack(z,1))                      # +4096
        # hashed full ordered view
        h=np.zeros(n,dtype=np.int64)
        for j in range(9): h=(h*131+v[:,j])%2048
        ids.append(h[:,None])                          # +2048
        off=np.array([0,63,1827,2856,6952],dtype=np.int64)
        idx=np.concatenate(ids,1)+off[:-1][None,:]
        F=np.zeros((n,9000),dtype=np.float32)
        np.add.at(F,(np.repeat(np.arange(n),idx.shape[1]),idx.ravel()),1.)
        # signed secondary relation hash
        z=[]
        for i in range(3):
            for j in range(i+1,3):
                z.append((s[:,i]*197+s[:,j]*269+571*(i+j))%2048)
        z=np.stack(z,1)+6952
        np.add.at(F,(np.repeat(np.arange(n),3),z.ravel()),-1.)
        return F[0] if single else F

    F=feats(X)
    # deterministic validation split
    r=np.random.default_rng(12345)
    o=r.permutation(N); nv=max(1,N//10); vi=o[:nv]; tr=o[nv:]
    Ft=F[tr]; yt=Y[tr]
    K=np.zeros((len(tr),3),dtype=np.float32); K[np.arange(len(tr)),yt]=1
    W=np.zeros((9000,3),dtype=np.float32)
    m=np.zeros_like(W); u=np.zeros_like(W)
    best=None; ba=-1.
    lr=.04; b1=.9; b2=.999; eps=1e-8
    for t in range(1,401):
        S=Ft@W
        S-=S.max(1,keepdims=True)
        P=np.exp(S); P/=P.sum(1,keepdims=True)
        G=(Ft.T@(P-K))/len(tr)+2e-5*W
        m=b1*m+(1-b1)*G; u=b2*u+(1-b2)*G*G
        W-=lr*(m/(1-b1**t))/(np.sqrt(u/(1-b2**t))+eps)
        if t%10==0:
            q=F[vi]@W
            q[ (X[vi,:,:] == -1).all(2) ] = -1e9
            a=(q.argmax(1)==Y[vi]).mean()
            if a>=ba: ba=a; best=W.copy()
    W=best if best is not None else W
    def choose(x):
        a=np.asarray(x)
        valid=~((a==-1).all(1))
        p=feats(a)@W
        p[~valid]=-1e9
        return int(np.argmax(p))
    return choose
