import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine import *

def ref(q,P,N):
 P=set(P);N=set(N);W=set(range(1<<q));R=W-N-P
 def covers(allowed):
  cubes=[]
  for m in range(1<<q):
   for v in sorted({p&m for p in P}):
    a={p for p in W if p&m==v}
    if a<=allowed and not any(a<=b for b in cubes):cubes.append(a)
  return [[cubes[i] for i in bits(s)] for s in solve([sum(1<<j for j,p in enumerate(sorted(P)) if p in a) for a in cubes],len(P))]
 C=covers(P);S=covers(P|R)
 def check(d):
  def ok(x,y):return all(a==b or b==z for a,b,z in zip(format(x,'0%db'%q),format(y,'0%db'%q),d))
  reachable={r:{x for x in P if ok(x,r)} for r in R}
  D=sorted(r for r in R if reachable[r]);counts=[]
  for r in D:
   z=[0,0,0]
   for c,s in it.product(C,S):
    good=[b for b in s if r in b]
    z[0 if any(a<=b and a&reachable[r] for a in c for b in good) else 1 if good else 2]+=1
   counts.append(tuple(z))
  return D,(len(C[0]),len(S[0]),len(C),len(S),counts)
 return check
def cases(q):
 if q==3:
  for i,a in enumerate(it.product(range(3),repeat=8)):
   if 1 in a:yield i,[j for j,v in enumerate(a) if v==1],[j for j,v in enumerate(a) if v==2],[''.join(x) for x in it.product('10-',repeat=3)]
 else:
  for i in range(500 if q==6 else 1000):
   seed=q*100000+i;r=random.Random(seed);p=r.randint(2,{4:9,5:12,6:14}[q]);n=r.randint(1,min((1<<q)-p-1,3*q))
   _,P,N,_=draw(q,p,n,seed,i%2)
   yield seed,P,N,[''.join(r.choices('10-',k=q))]
start,end=map(int,sys.argv[1:]) if len(sys.argv)>1 else (0,1000000)
with open('check_%d.csv'%start,'w',newline='') as f:
 w=csv.writer(f);w.writerow('q seed_or_index directions m n row_checks components'.split())
 for q in [3,4,5,6]:
  tests=rows=multi=0
  for idx,P,N,dirs in cases(q):
   if not start<=idx<end:continue
   r=ref(q,P,N);rc=0
   for d in dirs:
    D,v=r(d);D1,T=prepare((q,P,N,d))
    assert D==D1,(q,idx,d)
    for k in main_modes():
     u=calc(T,k)
     assert v==u and stats(u)==stats(v),(q,idx,d,k,v,u)
    tests+=1;rc+=len(D);multi+=int(min(v[2:4])>1)
   rows+=rc;w.writerow([q,idx,len(dirs),*v[2:4],rc,len(T)])
  f.flush();print(q,tests,rows,multi,flush=True)

