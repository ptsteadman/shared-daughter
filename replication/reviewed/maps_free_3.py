import numpy as np

def fit(X,Y):
    X=np.asarray(X); Y=np.asarray(Y).astype(int)
    def canon(e):
        a,d,b=map(int,e)
        if a<=b: return (a,b,d)
        return (b,a,(d+2)%4)
    def local(e):
        lo,hi,d=canon(e)
        return np.array([lo,hi,d,d==0,d==1,d==2,d==3,lo==0,lo==1,hi==0,hi==1,hi-lo],float)
    def context(x):
        z=sorted(canon(e) for e in x if min(e)>=0)
        return np.array(sum((list(q) for q in z),[])+[-1]*(9-3*len(z)),float)
    Fs=[]; ys=[]; cuts=[0]
    for x,y in zip(X,Y):
        c=context(x)
        for i,e in enumerate(x):
            if min(e)>=0:
                Fs.append(np.r_[local(e),c]); ys.append(i==y)
        cuts.append(len(Fs))
    F=np.array(Fs); y=np.array(ys,float); cuts=np.array(cuts)
    n=len(X); val=np.arange(n)%10==0; tr=~val
    Ftr=np.vstack([F[cuts[i]:cuts[i+1]] for i in np.where(tr)[0]])
    ytr=np.concatenate([y[cuts[i]:cuts[i+1]] for i in np.where(tr)[0]])
    vi=np.where(val)[0]
    def prep(A):
        a=A[:,:12]; b=A[:,12:]
        return (a-a.mean(0))/(a.std(0)+1e-9),(b-b.mean(0))/(b.std(0)+1e-9)
    A,B=prep(Ftr); ks=(5,13,29,61); best=(-1,1,1,13)
    for aw in (.6,1.,1.7):
      for bw in (.6,1.,1.7):
        T=np.c_[A*aw,B*bw]; hit=np.zeros(len(ks))
        for s in range(0,len(vi),128):
            ids=vi[s:s+128]; Q=[]
            for i in ids:
                q=F[cuts[i]:cuts[i+1]]
                Q.append(np.c_[((q[:,:12]-A.mean(0))/(A.std(0)+1e-9))*aw,
                               ((q[:,12:]-B.mean(0))/(B.std(0)+1e-9))*bw])
            correct=[np.where(y[cuts[i]:cuts[i+1]]>.5)[0][0] for i in ids]
            for q,co in zip(Q,correct):
                d=((T-q[:,None,:])**2).sum(2)
                p=np.argpartition(d,ks[-1],axis=1)[:,:ks[-1]]
                o=np.argsort(np.take_along_axis(d,p,1),axis=1)
                p=np.take_along_axis(p,o,1); dd=np.take_along_axis(d,p,1)
                for j,k in enumerate(ks):
                    w=1/(dd[:,:k]+1e-7)
                    hit[j]+=np.argmax((w*ytr[p[:,:k]]).sum(1)/(w.sum(1)))==co
        j=int(np.argmax(hit)); score=hit[j]
        if score>best[0]: best=(score,aw,bw,ks[j])
    _,aw,bw,k=best
    A,B=prep(F); T=np.c_[A*aw,B*bw]; am=A.mean(0); ast=A.std(0)+1e-9
    bm=B.mean(0); bst=B.std(0)+1e-9
    def choose(x):
        x=np.asarray(x); c=context(x); Q=[]
        for e in x:
            if min(e)>=0: Q.append(local(e))
        Q=np.array(Q,float)
        Z=np.c_[((Q[:,:12]-am)/ast)*aw,((np.tile(c,(len(Q),1))-bm)/bst)*bw]
        d=((T-Z[:,None,:])**2).sum(2)
        p=np.argpartition(d,k,axis=1)[:,:k]
        o=np.argsort(np.take_along_axis(d,p,1),axis=1)
        p=np.take_along_axis(p,o,1); dd=np.take_along_axis(d,p,1)
        w=1/(dd+1e-7)
        return int(np.argmax((w*y[p]).sum(1)/(w.sum(1))))
    return choose
