import numpy as np

def fit(X,Y):
    X=np.asarray(X,float); Y=np.asarray(Y,float).reshape(-1)
    def feat(A):
        A=np.asarray(A,float).reshape(-1,A.shape[-2],2); a=A[...,0]; b=A[...,1]; t=a+b
        mu=lambda v:v.mean(1,keepdims=True); sd=lambda v:v.std(1,keepdims=True)+1e-9
        z=lambda v:(v-mu(v))/sd(v); mn=lambda v:v.min(1,keepdims=True)
        def rk(v):
            o=np.argsort(v,1); r=np.empty_like(o); np.put_along_axis(r,o,np.arange(v.shape[1])[None,:],1); return r/(v.shape[1]-1)
        return np.stack([a,b,t,z(a),z(b),z(t),rk(a),rk(b),rk(t),a-mn(a),b-mn(b),t-mn(t),np.exp((mn(t)-t)/sd(t))],-1)
    P=feat(X).reshape(-1,13); mu=P.mean(0); sd=P.std(0)+1e-9; P=(P-mu)/sd
    n,F=P.shape; H=48; g=np.random.default_rng(0)
    W1=g.normal(0,(2/F)**.5,(F,H)); b1=np.zeros(H); W2=g.normal(0,(2/H)**.5,(H,1)); b2=np.zeros(1)
    w=np.where(Y>0,8.,1.); m1={}; m2={}; v1={}; v2={}; ps=[W1,b1,W2,b2]; ms=[np.zeros_like(p) for p in ps]; vs=[np.zeros_like(p) for p in ps]
    for it in range(2200):
        H1=np.tanh(P@W1+b1); z=H1@W2+b2; p=1/(1+np.exp(-z))
        gz=((p-Y[:,None])*w[:,None])/n
        gW2=H1.T@gz+1e-4*W2; gb2=gz.sum(0); gH=(gz@W2.T)*(1-H1*H1)
        gW1=P.T@gH+1e-4*W1; gb1=gH.sum(0); gs=[gW1,gb1,gW2,gb2]
        for i,(pa,gr) in enumerate(zip(ps,gs)):
            ms[i]=.9*ms[i]+.1*gr; vs[i]=.999*vs[i]+.001*gr*gr
            mh=ms[i]/(1-.9**(it+1)); vh=vs[i]/(1-.999**(it+1)); pa-=3e-3*mh/(np.sqrt(vh)+1e-8)
    def choose(x):
        Q=(feat(x).reshape(-1,13)-mu)/sd
        s=(np.tanh(Q@W1+b1)@W2+b2).ravel()
        return [int(i) for i in np.argsort(-s)[:2]]
    return choose
