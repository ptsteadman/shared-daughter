import numpy as np

def fit(X,Y):
    rng=np.random.default_rng(12345)
    X=np.asarray(X,float); Y=np.asarray(Y,float)
    n=X.shape[0]; ids=np.arange(20)
    o=X[:,:,0].copy(); e=X[:,:,1].copy(); t=o+e; d=o-e
    F=np.stack((o,e,t,d,o*e,o*o,e*e,t*t),2)
    mu=F.reshape(-1,8).mean(0); sd=F.reshape(-1,8).std(0)+1e-8
    F=(F-mu)/sd
    A=Y.reshape(-1)
    # Multiclass logistic model with generic cost features, split bias, and split-specific total-cost slopes.
    W=np.zeros((8,20)); B=np.zeros(20); G=np.zeros(20)
    mW=np.zeros_like(W); vW=np.zeros_like(W); mB=np.zeros_like(B); vB=np.zeros_like(B); mG=np.zeros_like(G); vG=np.zeros_like(G)
    eye=np.eye(20)
    for it in range(700):
        Z=F@W+B+eye*(t@np.diag(G))
        Z-=Z.max(1,keepdims=True)
        P=np.exp(Z); P/=P.sum(1,keepdims=True)
        P-=Y
        gW=np.einsum('nij,nik->jk',F,P)/n+1e-4*W
        gB=P.sum(0)/n+1e-4*B
        gG=np.sum((eye*t[:,:,None])*P,axis=(0,1))/n+1e-4*G
        b1,b2=.9,.999; q=1-b1**(it+1); r=1-b2**(it+1)
        mW=b1*mW+(1-b1)*gW; vW=b2*vW+(1-b2)*gW*gW; W-=.03*mW/q/(np.sqrt(vW/r)+1e-8)
        mB=b1*mB+(1-b1)*gB; vB=b2*vB+(1-b2)*gB*gB; B-=.03*mB/q/(np.sqrt(vB/r)+1e-8)
        mG=b1*mG+(1-b1)*gG; vG=b2*vG+(1-b2)*gG*gG; G-=.03*mG/q/(np.sqrt(vG/r)+1e-8)
    def score(x):
        oo=x[:,0]; ee=x[:,1]; tt=oo+ee; dd=oo-ee
        f=np.stack((oo,ee,tt,dd,oo*ee,oo*oo,ee*ee,tt*tt),1)
        return (f-mu)/sd@W+B+G*tt
    S=F@W+B+eye*(t@np.diag(G))
    p1=np.argmax(S,1); p2=np.argsort(-S,axis=1)[:,1]
    truth=np.argmax(Y,1)
    # Compare the fitted ranker with the obvious estimated-total-cost ranker.
    q1=np.argmax(t,1); q2=np.argsort(-t,axis=1)[:,1]
    def anchored(a,b):
        hit=np.zeros(20)
        for z in range(20):
            c=np.where(a==z,b,a)
            hit[z]=np.mean((c==truth)|(truth==z))
        return hit.max(),int(hit.argmax())
    results=[]
    for a,b in ((p1,p2),(q1,q2)):
        results.append((*anchored(a,b),a,b))
        i=rng.permutation(n); j=rng.permutation(n)
        common=(a[i,None]==a[j])|(a[i,None]==b[j])|(b[i,None]==a[j])|(b[i,None]==b[j])
        good=common&((truth[i,None]==a[j])|(truth[i,None]==b[j])|(truth[i,None]==a[i,None])|(truth[i,None]==b[i,None]))
        results.append((good.mean(),-1,a,b))
    _,anchor,top,second=max(results,key=lambda z:z[0])
    def choose(x):
        x=np.asarray(x,float)
        if anchor<0:
            s=score(x); r=np.argsort(-s)[:2]
            return int(r[0]),int(r[1])
        s=score(x); r=np.argsort(-s)
        a=int(r[0] if r[0]!=anchor else r[1])
        return anchor,a
    return choose
