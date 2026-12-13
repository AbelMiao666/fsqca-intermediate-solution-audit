import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine import *

import statistics as st
from run import select
def load(name):
 with open(name) as f:return list(csv.DictReader(f))
def write(name,arr):
 with open(name,'w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(arr[0]));w.writeheader();w.writerows(arr)
def label(r):
 return r['family'] if r['family'] not in ('uniform','cluster') else 'main'
def main():
 checks=load('check_0.csv') if Path('check_0.csv').exists() else load('recorded/verified.csv')
 assert len(set((i['q'],i['seed_or_index']) for i in checks))==len(checks)==8805
 assert sum(int(i['directions']) for i in checks)==172735
 write('verified.csv',checks)
 R=[];raw=[]
 for f in sorted(Path('.').glob('trial_*.csv')):
  R+=load(f);raw.extend(map(json.loads,open(str(f).replace('trial','raw').replace('.csv','.jsonl'))))
 assert len(R)==len(raw)==821
 for row,(f,k,t,typ,e,l),record in zip(R,select(),raw):
  assert [f,k]==record[:2]==[row['family'],row['key']]
  m,n=int(row['m']),int(row['n']);K=m*n
  D,O=record[-2:];assert len(D)==len(O)==int(row['D'])
  assert tuple(int(row[col]) for col in 'sensitive affected sumE sum3'.split())==stats((0,0,m,n,O))
  if f=='stressC':assert all((a,x,b)==((0,0,K) if r%16==1 else (K,0,0)) for r,(a,x,b) in zip(D,O))
  if f=='cases':assert (m,n,len(D),int(row['sensitive']),int(row['sumE']))=={'case1':(1,15,22,7,318),'case2':(1,1,1,0,0),'Africa':(2,1,11,0,0),'Krook':(1,2,7,1,1),'Burnout':(1,3,1,0,0)}[k]
  row['mean_difference']=2*int(row['sumE'])/(K*(K-1)) if K>1 else ''
  row['fraction']=int(row['sensitive'])/len(D) if D else ''
 write('results.csv',R)
 with open('runs.jsonl','w') as g:
  for x in raw:print(json.dumps(x),file=g)
 groups=[]
 def report(name,A):
  if not A:return
  d=dict(group=name,count=len(A),changed=sum(int(i['sensitive'])>0 for i in A),changed3=sum(int(i['affected'])>0 for i in A))
  for k in ['fraction','mean_difference']:
   vals=[x[k] for x in A if x[k]!=''];d[k]=st.mean(vals) if vals else ''
  for mode in main_modes():
   d[mode+'_TO']=sum(i[mode]=='TO' for i in A)
   for tag in [mode,mode+'_total']:
    vals=[float(x[tag]) for x in A if x[tag]!='TO']
    if vals:
     t=st.quantiles(vals,n=4,method='inclusive') if len(vals)>1 else vals*3
    else:t=['']*3
    for j,v in enumerate(t):d[tag+str(j+1)]=v
  for tail in ['','_total']:
   wins=Counter(min(main_modes(),key=lambda k:float(x[k+tail]) if x[k]!='TO' else math.inf) for x in A)
   for k in main_modes():d[k+tail+'_wins']=wins[k]
  groups.append(d)
  print(name,len(A),d['changed'],d['changed3'],*[round(d[k+'2'] or 0,3) for k in main_modes()],*[d[k+'_wins'] for k in main_modes()],*[d[k+'_TO'] for k in main_modes()])
 for family in ['main','original','cases','stressB','stressC','stressS']:
  a=[x for x in R if label(x)==family];report(family,a)
  if family in ('main','original'):
   for typ in ['I','II','III','IV']:report(family+typ,[x for x in a if x['type']==typ])
   for k1,k2 in [(1,1),(2,9),(10,99),(100,999),(1000,10**15)]:
    report(family+'_Q'+str(k1),[x for x in a if k1<=int(x['Q'])<=k2])
    report(family+'_K'+str(k1),[x for x in a if k1<=int(x['m'])*int(x['n'])<=k2])
 write('groups.csv',groups)
if __name__=='__main__':main()
