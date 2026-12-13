import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine import *

import statistics as st,gc,platform,tracemalloc
def select():
 pool=list(map(json.loads,open('pool.jsonl')))
 eligible=[x for x in pool if x[0] in ('cluster','uniform') and x[4]]
 other=[x for x in eligible if x[3]!='II']
 sampled=random.Random(16422).sample([x for x in eligible if x[3]=='II'],480-len(other))
 chosen=[x for x in pool if x[0] not in ('uniform','cluster')]+other+sampled
 assert len(chosen)==821
 random.Random(2301).shuffle(chosen)
 return chosen
def run(t,mode):
 start=now()
 v=calc(t,mode,start+2.)
 duration=now()-start
 if duration>2:raise TimeoutError
 return v,duration*1000
def measure(family,key,row,typ,eligible,loc):
 q,P,N,d=row;ts=[];results={};r=random.Random(family+key);modes=main_modes();times={k:[] for k in modes}
 order=[]
 for step in range(3):
  gc.collect();start=now();D,T=prepare(row);ts.append((now()-start)*1000)
  r.shuffle(modes);order.append(''.join(k[0] for k in modes))
  for k in modes:
   if times[k]==None:continue
   try:
    v,ms=run(T,k)
    if results:assert v==next(iter(results.values())),(family,key,k)
    results[k]=v;times[k].append(ms)
   except TimeoutError:times[k]=None
 assert results
 v=next(iter(results.values()));a,b,m,n,O=v
 assert m==math.prod(g for g,h in loc) and n==math.prod(h for g,h in loc)
 s,s3,de,d3=stats(v)
 if family.startswith('stress'):
  count=int(key)
  if family=='stressB':assert all((e,x,y)==((m*n//2,m*n//2,0) if j%16!=1 else (0,0,m*n)) for j,(e,x,y) in zip(D,O))
  if family=='stressS':assert all((e,x,y)==((n//2,0,n//2) if j%16!=1 else (0,0,n)) for j,(e,x,y) in zip(D,O))
  if family=='stressC':assert all(not y or y==m for e,x,y in O)
 Q=sum(g*h for g,h in loc);L=sum(min(g,h) for g,h in loc)
 info=[family,key,typ,q,len(P),len(N),len(D),len(T),max(t[0].bit_count() for t in T),sum(len(t[1]) for t in T),sum(len(t[2]) for t in T),a,b,m,n,Q,L,s,s3,de,d3,st.median(ts)]
 for k in main_modes():
  info.extend([st.median(times[k]),st.median(x+y for x,y in zip(ts,times[k]))] if times[k] else ['TO','TO'])
 return info,[family,key,order,ts,times,D,O]
if __name__=='__main__':
 start,end=map(int,sys.argv[1:]);cases=select()
 print(sys.version,platform.machine(),start,end,flush=True)
 for mode in main_modes():calc(prepare(cases[0][2])[1],mode)
 with open('trial_%03d.csv'%start,'w',newline='') as f,open('raw_%03d.jsonl'%start,'w') as g:
  w=csv.writer(f);w.writerow('family key type q p neg D blocks largest PIc PIs tc ts m n Q L sensitive affected sumE sum3 prep enum enum_total vector vector_total dual dual_total'.split())
  for i in range(start,end):
   args=cases[i];info,raw=measure(*args)
   w.writerow(info);print(json.dumps(raw),file=g);f.flush();g.flush()
   if 'TO' in info:print(i,args[:2],info[-6:],flush=True)
 print('done',end-start)

