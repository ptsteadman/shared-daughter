import numpy as np

def fit(X,Y):
    X=np.asarray(X,dtype=np.int64); Y=np.asarray(Y,dtype=np.int64)
    n=X.shape[0]; D=520
    F=np.zeros((n,3,D),dtype=np.float32)
    for i in range(n):
        v=X[i]
        for j in range(3):
            a,d,b=map(int,v[j]); ok=a>=0
            f=F[i,j]; f[0]=1.; f[1+j]=1.
            if not ok: continue
            a=min(a,7); b=min(b,7); d=int(d)&3
            f[4]=1.; f[5+a]=1.; f[13+b]=1.; f[21+d]=1.
            for k,(s,t) in enumerate(((a,0),(b,0),(a,1),(b,1))):
                if s==t: f[25+4*k+d]=1.
            lo,hi=(a,b) if a<b else (b,a)
            cd=d if a<b else d^2
            f[41+cd]=1.; f[45+lo]=1.; f[53+hi]=1.; f[61+8*lo+hi]=1.
            f[125+(a*8+b)*4+d]=1.
            ca=cb=sh=0; od=np.zeros(4)
            for k in range(3):
                if k==j or v[k,0]<0: continue
                aa,dd,bb=map(int,v[k]); od[int(dd)&3]+=1
                hit=(a==aa)+(a==bb)+(b==aa)+(b==bb)
                ca+=(a==aa)|(a==bb); cb+=(b==aa)|(b==bb); sh+=hit>0
            f[449+min(ca,3)]=1.; f[453+min(cb,3)]=1.; f[457+min(sh,2)]=1.
            f[460:464]=od/2.; f[464]=ca/2.; f[465]=cb/2.; f[466]=np.sum(v[:,0]>=0)/3.
    W=np.zeros((D,3),dtype=np.float32); m=np.zeros_like(W); s=np.zeros_like(W)
    y=np.zeros((n,3),dtype=np.float32); y[np.arange(n),Y]=1.
    valid=X[:,:,0]>=0
    for t in range(1,1201):
        z=F@W; z=np.where(valid,z,-1e20)
        z-=z.max(1,keepdims=True); p=np.exp(z); p/=p.sum(1,keepdims=True)
        g=F.transpose(0,2,1)@(p-y)/n+1e-4*W
        m=.9*m+.1*g; s=.999*s+.001*g*g
        W-=.08*(m/(1-.9**t))/(np.sqrt(s/(1-.999**t))+1e-8)
    def choose(x):
        x=np.asarray(x,dtype=np.int64); f=np.zeros((3,D),dtype=np.float32)
        for j in range(3):
            a,d,b=map(int,x[j]); q=f[j]; q[0]=1.; q[1+j]=1.
            if a<0: continue
            a=min(a,7); b=min(b,7); d=int(d)&3
            q[4]=1.; q[5+a]=1.; q[13+b]=1.; q[21+d]=1.
            for k,(u,t) in enumerate(((a,0),(b,0),(a,1),(b,1))):
                if u==t: q[25+4*k+d]=1.
            lo,hi=(a,b) if a<b else (b,a); cd=d if a<b else d^2
            q[41+cd]=1.; q[45+lo]=1.; q[53+hi]=1.; q[61+8*lo+hi]=1.; q[125+(a*8+b)*4+d]=1.
            ca=cb=sh=0; od=np.zeros(4)
            for k in range(3):
                if k==j or x[k,0]<0: continue
                aa,dd,bb=map(int,x[k]); od[int(dd)&3]+=1
                ca+=(a==aa)|(a==bb); cb+=(b==aa)|(b==bb)
                sh+=bool((a==aa)+(a==bb)+(b==aa)+(b==bb))
            q[449+min(ca,3)]=1.; q[453+min(cb,3)]=1.; q[457+min(sh,2)]=1.; q[460:464]=od/2.
            q[464]=ca/2.; q[465]=cb/2.; q[466]=np.sum(x[:,0]>=0)/3.
        z=f@W; z[x[:,0]<0]=-1e20
        return int(np.argmax(z))
    return choose
