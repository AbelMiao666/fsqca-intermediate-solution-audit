import csv,random,itertools as it,time,sys,math,json
from functools import lru_cache,reduce
from collections import Counter
from operator import or_
from pathlib import Path
now=time.perf_counter
def union(x):return reduce(or_,x,0)
def draw(q,p,n,seed,cl,d=None):
 r=random.Random(seed);pool=range(1<<q)
 if not cl:
  z=r.sample(pool,p+n);P,N=z[:p],z[p:]
 else:
  P=[r.choice(pool)]
  while len(P)<p:
   x=r.choice(P)^1<<r.randrange(q)
   if x not in P:P.append(x)
  N=r.sample(sorted(set(pool)-set(P)),n)
 return q,sorted(P),sorted(N),d or '1'*(q-1)+('-' if seed%2 else '1')
def prepare(row):
 q,P,N,d=row;P=sorted(P);N=sorted(N)
 up=int(d.replace('-','0'),2);down=int(''.join('1' if t=='0' else '0' for t in d),2)
 def ok(x,r):return not ((x&~r&~down)|(r&~x&~up))
 D=sorted(r for r in set(range(1<<q))-set(P)-set(N) if any(ok(x,r) for x in P))
 U=[sum(1<<i for i,r in enumerate(D) if ok(x,r)) for x in P]
 def span(t,B):return sum(1<<i for i,x in enumerate(B) if x&t[0]==t[1])
 terms={(2**q-1,x) for x in P};cp=[]
 while terms:
  parents=set()
  for m,v in terms:
   siblings=[1<<i for i in bits(m) if (m,v^(1<<i)) in terms]
   if not siblings:cp.append((m,v))
   parents.update((m^b,v&~b) for b in siblings)
  terms=parents
 def order(t):return next(i for i,x in enumerate(P) if x&t[0]==t[1]),t
 X=[span(t,P) for t in sorted(cp,key=order)];Y=sorted(primes(P,N,q),key=order)
 A=[span(t,P) for t in Y];V=[span(t,D) for t in Y]
 H=[union(U[i] for i in bits(x)) for x in X]
 groups=[]
 for a in A:
  groups=[b for b in groups if not b&a]+[a|union(b for b in groups if b&a)]
 return D,[(g,[x for x in X if x&g],[a for a in A if a&g],[u for x,u in zip(X,H) if x&g],[v for a,v in zip(A,V) if a&g],len(D)) for g in groups]
def dag(full,A):
 suffix=[0]*(len(A)+1)
 for j in reversed(range(len(A))):suffix[j]=suffix[j+1]|A[j]
 nodes=[()];inf=10**6
 @lru_cache(None)
 def f(j,left):
  if not left:return 0,1,0
  if left&~suffix[j]:return inf,0,0
  if not A[j]&left:return f(j+1,left)
  a,b,c=f(j+1,left);x,y,z=f(j+1,left&~A[j])
  if a<x+1:return a,b,c
  nodes.append((j,z,c if a==x+1 else -1))
  return x+1,y+(b if a==x+1 else 0),len(nodes)-1
 k,n,r=f(0,full);f.cache_clear()
 return k,n,r,nodes
def paths(d):
 def go(i,v):
  if not i:yield v;return
  j,z,c=d[3][i]
  if c>=0:yield from go(c,v)
  yield from go(z,v+(j,))
 return go(d[2],())
def hist(d,labels):
 memo={0:{0:1}}
 def go(i):
  if i in memo:return memo[i]
  j,z,c=d[3][i];l=labels[j]
  t=go(c).copy() if c>=0 else {}
  for v,w in go(z).items():t[v|l]=t.get(v|l,0)+w
  memo[i]=t;return t
 g=go(d[2]);memo.clear();return g
def local(t,mode,deadline):
 full,X,A,U,V,h=t;C=dag(full,X);S=dag(full,A)
 m=C[1];n=S[1];K=m*n
 def finish(rows):return C[0],S[0],m,n,rows
 if not h:return finish([])
 L=[[j for j,a in enumerate(A) if x&a==x] for x in X]
 if mode=='dual':
  out=[];cache={};L=[sum(1<<j for j in ls) for ls in L]
  for i in range(h):
   if i%64==0 and now()>deadline:raise TimeoutError
   b=sum(1<<j for j,v in enumerate(V) if v>>i&1)
   ls=tuple(l&b if u>>i&1 else 0 for u,l in zip(U,L));key=b,ls
   if key not in cache:
    F=hist(C,ls);G=hist(S,[b&(1<<j) for j in range(len(A))])
    Z=sum(w*v for f,w in F.items() for g,v in G.items() if not g&f)
    y=m*G.get(0,0);cache[key]=(K-Z,Z-y,y)
   out.append(cache[key])
  return finish(out)
 if mode=='enum':
  freq=Counter();k=0
  for c in paths(C):
   H=[0]*len(A)
   for i in c:
    for j in L[i]:H[j]|=U[i]&V[j]
   for s in paths(S):
    e=b=0
    for j in s:e|=H[j];b|=V[j]
    freq[e,b]+=1;k+=1
    if not k%4096 and now()>deadline:raise TimeoutError
  assert k==K
  E=[0]*h;B=[0]*h
  for (e,b),w in freq.items():
   for i in bits(e):E[i]+=w
   for i in bits(b):B[i]+=w
  return finish([(a,b-a,K-b) for a,b in zip(E,B)])
 assert mode=='vector'
 rev=m>n;outer,inner=(S,C) if rev else (C,S)
 width=inner[1].bit_length();mask=(1<<width)-1;unit=((1<<(width*h))-1)//mask
 def pack(a):return sum(mask<<(i*width) for i in bits(a))
 def avoid(H):
  memo={0:unit};M=[~pack(v) for v in H]
  def go(i):
   if i in memo:return memo[i]
   j,z,c=inner[3][i];memo[i]=(go(z)&M[j])+(go(c) if c>=0 else 0)
   return memo[i]
  x=go(inner[2]);memo.clear();return x
 Z=[0]*h;B=[0]*h
 if not rev:
  y=avoid(V);B=[m*((y>>(i*width))&mask) for i in range(h)]
 else:
  revL=[[] for _ in A]
  for i,ls in enumerate(L):
   for j in ls:revL[j].append(i)
 for step,path in enumerate(paths(outer)):
  if step%128==0 and now()>deadline:raise TimeoutError
  if rev:
   H=[0]*len(X);b=0
   for j in path:
    b|=V[j]
    for i in revL[j]:H[i]|=V[j]&U[i]
   for i in bits(((1<<h)-1)^b):B[i]+=m
  else:
   H=[0]*len(A)
   for i in path:
    for j in L[i]:H[j]|=U[i]&V[j]
  z=avoid(H)
  for i in range(h):Z[i]+=(z>>(width*i))&mask
 return finish([(K-z,z-b,b) for z,b in zip(Z,B)])
def calc(parts,mode,deadline=math.inf):
 vals=[local(t,mode,deadline) for t in parts]
 if len(vals)==1:return vals[0]
 a,b,m,n,O=zip(*vals);M=math.prod(m);N=math.prod(n);out=[]
 for rows in zip(*O):
  Z=math.prod(x+y for e,x,y in rows);B=math.prod(y for e,x,y in rows)
  out.append((M*N-Z,Z-B,B))
 return sum(a),sum(b),M,N,out
def stats(v):
 a,b,m,n,O=v;K=m*n
 assert all(min(e,x,y)>=0 and e+x+y==K for e,x,y in O)
 return (sum(0<e<K for e,x,y in O),sum(max(e,x,y)<K for e,x,y in O),sum(e*(x+y) for e,x,y in O),sum(e*(x+y)+x*y for e,x,y in O))
def main_modes():return ['enum','vector','dual']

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


