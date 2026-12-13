from bench import bits, primes, solve, enum
from vector_dp import vector_dp
from itertools import product
from pathlib import Path
import random,csv,os
os.chdir(Path(__file__).parent)
def calc(q,P,N,kind,idx):
 U=set(range(1<<q));R=sorted(U-set(P)-set(N));p=len(P)
 def mask(term,X):
  m,v=term
  return sum(1<<j for j,x in enumerate(X) if x&m==v)
 terms={(2**q-1,x) for x in P};cp=[]
 while terms:
  parents=set()
  for m,v in terms:
   ss=[1<<j for j in bits(m) if (m,v^(1<<j)) in terms]
   if not ss:cp.append((m,v))
   parents.update((m^b,v&~b) for b in ss)
  terms=parents
 CA=[mask(t,P) for t in sorted(cp)]
 C=list(solve(CA,p));I=primes(P,N,q);A=[mask(t,P) for t in I]
 for fixed in (0,1):
  D=[r for r in R if any(x&r==x and not (x^r)&fixed for x in P)]
  up=[sum(1<<i for i,r in enumerate(D) if x&r==x and not (x^r)&fixed) for x in P]
  V=[mask(t,D) for t in I];tot=[[0,0,0] for r in D]
  for c in C:
   H=[]
   for a,v in zip(A,V):
    reach=0
    for j in bits(c):
     if CA[j]&a==CA[j]:
      for i in bits(CA[j]):reach|=up[i]
    H.append(v&reach)
   args=A,p,H,V,len(D)
   ans=vector_dp(*args);tau,n,vals=ans
   assert ans==enum(*args)
   for l,w in zip(tot,vals):
    for j in range(3):l[j]+=w[j]
  k=len(C)*n;t=k*(k-1)//2
  assert all(sum(v)==k for v in tot)
  x=sum(e*(a+b) for e,a,b in tot);y=sum(a*b for e,a,b in tot)
  fmt=lambda X:' '.join(format(i,'0%db'%q) for i in X)
  out.writerow([kind,idx,q,p,len(N),fixed,len(C),n,k,len(D),sum(0<e<k for e,a,b in tot),sum(a*b>0 for e,a,b in tot),sum(e==0 and a*b>0 for e,a,b in tot),x,y,t,x/t/len(D) if t and D else '',y/t/len(D) if t and D else '',fmt(P),fmt(N)])
with open('profiles.csv','w',newline='') as f:
 out=csv.writer(f);out.writerow('sample id q p neg fixed m n K D variable extra hidden numerator gap pairs meanE meanGap P N'.split())
 for q in (2,3):
  for i,v in enumerate(product(range(3),repeat=1<<q)):
   if 1 in v:
    calc(q,[x for x,a in enumerate(v) if a==1],[x for x,a in enumerate(v) if a==2],'all',i)
  print(q,flush=True)
 for q,p,j in product((5,6,7),(3,5,8),(1,2,3)):
  size=(1<<q)*j//4
  if size<=p:continue
  for i in range(200):
   seed=2026121200000+q*100000+p*10000+j*1000+i
   rows=random.Random(seed).sample(range(1<<q),size)
   calc(q,sorted(rows[:p]),sorted(rows[p:]),'random',seed)
  print(q,p,j,flush=True)
with open('compatible.csv','w',newline='') as f:
 out=csv.writer(f);out.writerow('sample id q p neg fixed m n K D variable extra hidden numerator gap pairs meanE meanGap P N'.split())
 for q,p,j in product((5,6,7),(3,5,8),(1,2,3)):
  size=(1<<q)*j//4
  if size<=p:continue
  for i in range(200):
   seed=2026121300000+q*100000+p*10000+j*1000+i
   rng=random.Random(seed)
   for trial in range(100000):
    P=sorted(rng.sample(range(1<<q),p))
    pool=[y for y in range(1<<q) if all(x&y!=x for x in P)]
    if len(pool)>=size-p:break
   else:raise ValueError(seed)
   N=sorted(rng.sample(pool,size-p))
   calc(q,P,N,'compatible',seed)

