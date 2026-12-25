import numpy as np

def fit(X,Y):
    X=np.array(X,copy=True); Y=np.array(Y,copy=True).astype(int); n=len(X)
    S=np.empty_like(X)
    for i,t in enumerate(X):
        o=np.lexsort((t[:,2],t[:,1],t[:,0])); S[i]=t[o]
        k=np.flatnonzero(o==Y[i]); Y[i]=k[0]
    r=np.random.RandomState(20240517)
    def feat(z):
        a=z[:,:,0]; d=z[:,:,1]; b=z[:,:,2]; N=len(z)
        E=np.stack((a,b),2)
        ca=np.clip(a+1,0,8); cb=np.clip(b+1,0,8)
        A=np.eye(9,dtype=np.float32)[ca]; B=np.eye(9,dtype=np.float32)[cb]
        D=np.eye(4,dtype=np.float32)[np.clip(d,0,3)]
        fa=((a[:,:,None,None]==E[:,None,:,:]).sum((2,3)))
        fb=((b[:,:,None,None]==E[:,None,:,:]).sum((2,3)))
        sa=np.zeros((N,3),np.float32); sb=sa.copy(); ov=sa.copy(); rev=sa.copy()
        ok=np.zeros((N,3),np.float32); ik=ok.copy()
        for i in range(3):
            for j in range(3):
                if i==j: continue
                ea=(a[:,i]==a[:,j])|(a[:,i]==b[:,j]); eb=(b[:,i]==a[:,j])|(b[:,i]==b[:,j])
                sa[:,i]+=ea; sb[:,i]+=eb; ov[:,i]+=ea|eb
                rev[:,i]+=(a[:,i]==b[:,j])&(b[:,i]==a[:,j])
                ok[:,i]+=(a[:,j]==0)|(a[:,j]==1)|(b[:,j]==0)|(b[:,j]==1)
                ik[:,i]+=((a[:,j]>=2)&(b[:,j]>=2))
        ka=(a==0)|(a==1); kb=(b==0)|(b==1)
        q=np.concatenate((A,B,D,(a/8)[:,:,None],(b/8)[:,:,None],
            ka[:,:,None],kb[:,:,None],(a==b)[:,:,None],(fa/4)[:,:,None],(fb/4)[:,:,None],
            sa[:,:,None],sb[:,:,None],ov[:,:,None],rev[:,:,None],(ok/2)[:,:,None],(ik/2)[:,:,None],
            D*ka[:,:,None],D*kb[:,:,None],np.eye(3,dtype=np.float32)[None].repeat(N,0)),2)
        return q.astype(np.float32)
    F=feat(S); m=F.shape[2]
    I=r.randint(0,m,320); J=r.randint(0,m,320); K=r.randint(0,m,320); L=r.randint(0,m,320)
    P=np.concatenate((F[:,:,I]*F[:,:,J],(F[:,0,K]*F[:,1,L])[:,:,None],
        (F[:,0,K]*F[:,2,L])[:,:,None],(F[:,1,K]*F[:,2,L])[:,:,None]),1).reshape(n,-1)
    Z=np.concatenate((F.reshape(n,-1),P,np.ones((n,1),np.float32)),1).astype(np.float64)
    g=r.permutation(n); v=g[:max(1,n//6)]; tr=g[max(1,n//6):]
    mu=Z[tr].mean(0); sd=Z[tr].std(0); sd[sd<1e-5]=1
    Z=(Z-mu)/sd; T=np.eye(3)[Y]
    def solve(ids,lam):
        C=Z[ids].T@Z[ids]; c=Z[ids].T@T[ids]
        return np.linalg.solve(C+lam*np.eye(Z.shape[1]),c)
    best=(1e9,None)
    for lam in (1.,10.,100.,1000.):
        W=solve(tr,lam); e=np.mean(np.argmax(Z[v]@W,1)!=Y[v])
        if e<best[0]: best=(e,(lam,W))
    lam=best[1][0]; W=solve(np.arange(n),lam)
    def choose(x):
        z=np.array(x,copy=True); o=np.lexsort((z[:,2],z[:,1],z[:,0])); z=z[o]
        q=(np.concatenate((feat(z[None]).reshape(1,-1),
            (np.concatenate((feat(z[None])[:,:,I]*feat(z[None])[:,:,J],
             (feat(z[None])[:,0,K]*feat(z[None])[:,1,L])[:,:,None],
             (feat(z[None])[:,0,K]*feat(z[None])[:,2,L])[:,:,None],
             (feat(z[None])[:,1,K]*feat(z[None])[:,2,L])[:,:,None]),1)).reshape(1,-1),
             np.ones((1,1))),1)-mu)/sd
        return int(o[np.argmax(q@W)])
    return choose
