"""Score the 36 reviewed submissions in separate, credential-free processes."""
import os,sys,time,json,subprocess,importlib,resource,logging
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from .calls import ROOT

OUT=ROOT/"outputs"
def data():
    from prep import eligible
    from data import ends,parse
    from design.evaluate import examples
    def maps(cases):
        X=[];Y=[]
        for x in cases:
            for g in x["groups"]:
                names={v:i for i,v in enumerate(ends(x["q"]))}
                row=[]
                for j in g:
                    a,d,b=parse(x["facts"][j])
                    row.append([names.setdefault(a,len(names)),["north","east","south","west"].index(d),names.setdefault(b,len(names))])
                if len(row)==2:row.append([-1,-1,-1])
                X.append(row)
                Y.append(next(i for i,j in enumerate(g) if j in x["support"]))
        return np.array(X),np.array(Y)
    for task in ("jobs","maps"):
        if task=="jobs":
            X,Y=examples(160000,2048)
            T,L=examples(170000,1000)
            groups=[np.arange(len(X))]
        else:
            X,Y=maps(eligible("train"))
            T,L=maps(eligible("test"))
            groups=[np.flatnonzero(X[:,2,0]<0),np.flatnonzero(X[:,2,0]>=0)]
        assert len(X)==(4096 if task=="jobs" else 11978)
        rng=np.random.default_rng(1249)
        shuffled=Y.copy()
        for g in groups:shuffled[g]=Y[rng.permutation(g)]
        p=rng.permutation(len(X))
        np.savez(ROOT/(task+".npz"),X=X[p],Y=Y[p],shuffled=shuffled[p],T=T,L=L)

def worker(name,condition):
    resource.setrlimit(resource.RLIMIT_CPU,(1800,1810))
    task,arm,num=name.split("_")
    D=np.load(ROOT/(task+".npz"))
    X,Y=D["X"],D["Y" if condition=="true" else "shuffled"]
    T,L=D["T"],D["L"]
    for v in [X,Y,T,L]:v.flags.writeable=False
    np.random.seed(218)
    result={'name':name,'condition':condition}
    try:
        module=importlib.import_module(".reviewed."+name,"replication")
        t=time.process_time()
        policy=module.fit(X,Y)
        result['cpu_fit']=round(time.process_time()-t,4)
        answers=[]
        for x in T:
            v=policy(x)
            if task=="maps":
                if not isinstance(v,(int,np.integer)) or not (0<=v<3 and x[v,0]>=0):v=-1
                answers.append(int(v))
            else:
                ids=list(v)
                if not (len(ids)==2 and len(set(ids))==2 and all(isinstance(i,(int,np.integer)) and 0<=i<20 for i in ids)):ids=[]
                answers.append([int(i)for i in ids])
        if task=="maps":
            ok=[int(a==b) for a,b in zip(answers,L)]
            wins=[a*b for a,b in zip(ok[::2],ok[1::2])]
            result['invalid']=answers.count(-1)
        else:
            wins=[int(any(L[i,j] for j in set(answers[i])&set(answers[i+1]))) for i in range(0,len(T),2)]
            result['invalid']=answers.count([])
        result.update(answers=answers,wins=wins)
    except (TypeError,ValueError,IndexError,AttributeError,NameError,AssertionError,RuntimeError,KeyError,ZeroDivisionError) as ex:
        result['error']=type(ex).__name__+" "+str(ex).strip()[:240]
    (OUT/(name+'_'+condition+'.json')).write_text(json.dumps(result,separators=(',',':'))+'\n')

def evaluate(job):
    name,condition=job
    f=OUT/(name+'_'+condition+'.json')
    if not f.exists():
        env={"VECLIB_MAXIMUM_THREADS":"1","OMP_NUM_THREADS":"1","OPENBLAS_NUM_THREADS":"1","PYTHONNOUSERSITE":"1"}
        subprocess.run([sys.executable,"-B","-m","replication.evaluate",name,condition],env=env,check=True,timeout=2400)
    r=json.loads(f.read_text())
    logging.info("%s %s %s",name,condition,r.get("error",sum(r.get("wins",[]))))
if __name__=='__main__':
    if len(sys.argv)==3:worker(*sys.argv[1:])
    else:
        logging.basicConfig(level=logging.INFO)
        data()
        names=[p.stem for p in sorted(Path('replication/reviewed').glob('*_*_*.py')) if p.stem!='__init__']
        assert len(names)==36
        jobs=[(name,c)for name in names for c in ("true","shuffled")]
        with ThreadPoolExecutor(max_workers=5)as pool:list(pool.map(evaluate,jobs))
