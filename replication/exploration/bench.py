"""Python 3.11+, no dependencies. python bench.py"""
from pathlib import Path
RESULTS = Path(__file__).resolve().parents[1] / 'results'
import csv,random,statistics as st
from functools import lru_cache
from time import perf_counter_ns as clock

def bits(x):
    while x:
        b=x&-x
        yield b.bit_length()-1
        x-=b

def primes(P,N,q):
    # For each positive, retain inclusion-minimal masks separating it from N.
    out=set()
    for p in P:
        masks={0}
        for y in N:
            diff=p^y
            keep={m for m in masks if m&diff}
            masks=keep|{m|(1<<i) for m in masks if not m&diff for i in bits(diff)
                        if not any(k&(m|(1<<i))==k for k in keep)}
        out.update((m,p&m) for m in masks)
    return sorted(out)

def solve(A,p,first=False):
    # Split on first chosen PI covering a pivot. Earlier choices are
    # excluded in sibling branches, avoiding duplicates.
    by=[sum(1<<j for j,a in enumerate(A) if a>>i&1) for i in range(p)]
    def dfs(left,free,budget,S):
        if not left:
            yield S
            return
        if not budget:return
        opts=min((by[i]&free for i in bits(left)),key=int.bit_count)
        for j in bits(opts):
            free ^= 1<<j
            if budget==1 and left&~A[j]:continue
            yield from dfs(left&~A[j],free,budget-1,S|(1<<j))
    for k in range(1,p+1):
        it=dfs((1<<p)-1,(1<<len(A))-1,k,0)
        a=next(it,None)
        if a is not None:
            yield a
            if not first: yield from it
            return
    raise ValueError

def prepare(q,p,n,seed):
    rng=random.Random(seed)
    rows=rng.sample(range(1<<q),p+n)
    P,N=rows[:p],rows[p:]
    # One exact complex cover: grow subcubes inside positives.
    terms={(2**q-1,x) for x in P}
    cp=[]
    while terms:
        parents=set()
        for m,v in terms:
            siblings=[1<<i for i in bits(m) if (m,v^(1<<i)) in terms]
            if not siblings: cp.append((m,v))
            parents.update((m^b,v&~b) for b in siblings)
        terms=parents
    def mask(t,X):
        m,v=t
        return sum(1<<i for i,x in enumerate(X) if x&m==v)
    cp.sort()
    CA=[mask(t,P) for t in cp]
    C=next(solve(CA,p,True))
    PI=primes(P,N,q)
    A=[mask(t,P) for t in PI]
    # first coordinate unspecified in half the runs, others upward
    fixed=seed%2
    R=sorted(set(range(1<<q))-set(rows))
    D=[r for r in R if any(x&r==x and not (x^r)&fixed for x in P)]
    up=[sum(1<<i for i,r in enumerate(D) if x&r==x and not (x^r)&fixed) for x in P]
    V=[mask(t,D) for t in PI]
    H=[]
    for a,v in zip(A,V):
        reach=0
        for j in bits(C):
            if CA[j]&a==CA[j]:
                for i in bits(CA[j]):reach|=up[i]
        H.append(v&reach)
    return A,p,H,V,len(D)

def enum(A,p,H,V,h):
    # tally common support masks before expanding back to individual rows
    freq={}
    K=0
    for s in solve(A,p):
        K+=1
        e=b=0
        for j in bits(s):
            e|=H[j]; b|=V[j]
        freq[e,b]=freq.get((e,b),0)+1
    E=[0]*h; B=[0]*h
    for (e,b),count in freq.items():
        for i in bits(e):E[i]+=count
        for i in bits(b):B[i]+=count
    return s.bit_count(),K,[(a,b-a,K-b) for a,b in zip(E,B)]

def dp(A,p,H,V,h):
    # Group equal coverage masks with multiplicity. A minimum cover
    # can never take two PIs with identical observed coverage.
    groups={}
    for j,a in enumerate(A):groups[a]=groups.get(a,0)|(1<<j)
    full=(1<<p)-1
    def count(omit):
        states={0:(0,1)}
        for a,ids in groups.items():
            w=(ids&~omit).bit_count()
            if not w:continue
            new=states.copy()
            for u,(k,num) in states.items():
                t=u|a
                if t==u:continue
                best,total=new.get(t,(p+1,0))
                if k+1<best:new[t]=(k+1,num*w)
                elif k+1==best:new[t]=(best,total+num*w)
            states=new
        return states.get(full,(p+1,0))
    tau,K=count(0)
    memo={0:K}
    def avoid(ids):
        if ids not in memo:
            k,v=count(ids)
            memo[ids]=v if k==tau else 0
        return memo[ids]
    def transpose(X):
        T=[0]*h
        for j,a in enumerate(X):
            for i in bits(a):T[i]|=1<<j
        return T
    out=[]
    for t,v in zip(transpose(H),transpose(V)):
        a,b=avoid(t),avoid(v)
        out.append((K-a,a-b,b))
    return tau,K,out

def main():
    with open(RESULTS / ('bench.csv'),'w',newline='') as f:
        w=csv.writer(f)
        w.writerow('q p negatives seed PI D tau K sensitive enum_ms dp_ms match'.split())
        for q in range(6,11):
            for p in [4,6,8]:
                for n in [8,24]:
                    for i in range(10):
                        seed=q*100000+p*1000+n*10+i
                        args=prepare(q,p,n,seed)
                        times={enum:[],dp:[]}
                        ans={}
                        for j in range(3):
                            for fn in ([dp,enum] if (i+j)%2 else [enum,dp]):
                                t=clock()
                                try: result=fn(*args)
                                except OverflowError: result=None
                                times[fn].append((clock()-t)/1e6)
                                ans[fn]=result
                        k,K,out=ans[dp]
                        match=ans[enum]==ans[dp] if ans[enum] else 'cap'
                        w.writerow([q,p,n,seed,len(args[0]),args[-1],k,K,sum(0<a<K for a,b,c in out),
                                    st.median(times[enum]),st.median(times[dp]),match])
                        if match is False:raise AssertionError(seed)
                f.flush()
                print(q,p,flush=True)
if __name__=='__main__':main()
