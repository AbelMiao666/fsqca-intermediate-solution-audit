import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine import *

def stress(k,f):
 b=(k-1).bit_length()+1;P=[];N=[];count=0
 for i in range(1<<b):
  live=i.bit_count()%2==0 and count<k
  if live:
   count+=1
   if f=='S':ps={0,1};allow={0,1,2,3,4,5}
   else:
    ps=set(range(1,7));allow=set(range(16)) if f=='C' else ps|{j+8 for j in ps}
  else:ps=set();allow={1}
  P.extend(i*16+j for j in sorted(ps));N.extend(i*16+j for j in range(16) if j not in allow)
 return b+4,P,N,'1'*(b+4)
def raw():
 for q,p,n,seed in [map(int,line) for line in list(csv.reader(open('design.csv')))[1:]]:
  yield 'original',str(seed),draw(q,p,n,seed,0)
 for q,p,n in [(5,10,8),(5,14,8),(6,12,12),(6,16,16),(7,14,20),(7,16,24)]:
  for cl in [0,1]:
   for i in range(60):
    seed=100000*q+1000*p+100*cl+i
    yield ['uniform','cluster'][cl],str(seed),draw(q,p,n,seed,cl)
 for f in 'SCB':
  for k in [2,3,4,5,6,7,8,9,10,11,12,16]:yield 'stress'+f,str(k),stress(k,f)
 for name,row in json.load(open('cases.json')):yield 'cases',name,row
if __name__=='__main__':
 counts=Counter()
 with open('pool.jsonl','w') as out:
  for family,key,row in raw():
   D,T=prepare(row)
   loc=[(dag(g,x)[1],dag(g,a)[1]) for g,x,a,*_ in T]
   m=math.prod(a for a,b in loc);n=math.prod(b for a,b in loc)
   typ=('I','II','III','IV')[2*(m>1)+(n>1)]
   eligible=len(T)==1 and len(D)>0
   counts[family,typ,eligible]+=1
   if family.startswith('stress'):
    k=int(key);assert m==(1 if family=='stressS' else 2**k) and n==(1 if family=='stressC' else 2**k) and eligible,(family,key,m,n)
   print(json.dumps([family,key,row,typ,eligible,loc]),file=out)
 print(counts)

