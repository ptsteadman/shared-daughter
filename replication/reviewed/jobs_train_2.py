import numpy as np

def fit(X,Y):
    rng=np.random.default_rng(12345)
    A=np.asarray(X,dtype=float)
    T=np.asarray(Y,dtype=float)
    N=A.shape[0]
    c,e=A[:,:,0],A[:,:,1]
    F=np.stack((c,e,c+e,c-e,c*e,c*c+e*e),axis=2)
    mu=F.reshape(-1,6).mean(0); sd=F.reshape(-1,6).std(0)+1e-8
    F=(F-mu)/sd
    T=T/T.sum(1,keepdims=True)
    idx=rng.permutation(N); tr=idx[:3500]; va=idx[3500:]
    H=24
    W1=rng.normal(0,0.25,(6,H)); b1=np.zeros(H)
    W2=rng.normal(0,0.15,(H,1)); b2=np.zeros(1)
    pars=(W1,b1,W2,b2); mw=[np.zeros_like(p) for p in pars]; vw=[np.zeros_like(p) for p in pars]
    def forward(Z):
        h=np.tanh(Z@W1+b1); s=(h@W2+b2)[:,:,0]
        s-=s.max(1,keepdims=True)
        q=np.exp(s); return h,q/q.sum(1,keepdims=True)
    def acc(ii):
        _,q=forward(F[ii])
        return (q.argmax(1)==T[ii].argmax(1)).mean()
    best=(-1,None); lr=.004
    for it in range(1,12001):
        h,q=forward(F[tr])
        ds=(q-T[tr])/len(tr)
        g2=h.reshape(-1,H).T@ds.reshape(-1)
        gb2=ds.sum()
        dh=(ds@W2.T)*(1-h*h)
        g1=F[tr].reshape(-1,6).T@dh.reshape(-1,H)
        gb1=dh.sum((0,1))
        gs=(g1+1e-4*W1,gb1,g2[:,None]+1e-4*W2,np.array([gb2]))
        for j,(p,g) in enumerate(zip(pars,gs)):
            mw[j]=.9*mw[j]+.1*g; vw[j]=.999*vw[j]+.001*g*g
            p-=lr*(mw[j]/(1-.9**it))/(np.sqrt(vw[j]/(1-.999**it))+1e-8)
        if it%100==0:
            z=acc(va)
            if z>best[0]: best=(z,tuple(p.copy() for p in pars))
    if best[1] is not None: W1,b1,W2,b2=best[1]
    def choose(x):
        z=np.asarray(x,dtype=float)
        c,e=z[:,0],z[:,1]
        f=np.stack((c,e,c+e,c-e,c*e,c*c+e*e),axis=1)
        f=(f-mu)/sd
        h=np.tanh(f@W1+b1)
        s=(h@W2+b2)[:,0]
        return tuple(np.argsort(-s,kind="stable")[:2].astype(int))
    return choose
