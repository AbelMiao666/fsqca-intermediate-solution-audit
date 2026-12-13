"""Check published summaries from archived measurements. No stopwatch runs."""
import csv, json, os, sys, statistics, math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import select
from engine import calc,prepare,stats,main_modes
from summary import load
os.chdir(Path(__file__).resolve().parent)
base=Path('recorded')
v=load(base/'verified.csv')
assert len(v)==len({(r['q'],r['seed_or_index']) for r in v})==8805
assert sum(int(r['directions']) for r in v)==172735
assert sum(int(r['row_checks']) for r in v)==175544
pool=list(map(json.loads,open(base/'pool.jsonl')))
assert list(map(json.loads,open('pool.jsonl')))==pool
eligible=[i for i in pool if i[4] and i[0] in ('cluster','uniform')]
assert len(eligible)==550 and sum(i[3]=='II' for i in eligible)==289
rows=load(base/'results.csv')
assert len(rows)==821
for x,(family,key,row,typ,eligible,loc),rec in zip(rows,select(),map(json.loads,open(base/'runs.jsonl')),strict=True):
 f,k,order,prep,tim,D,O=rec
 assert [f,k]==[family,key]==[x['family'],x['key']]
 assert x['type']==typ
 for mode in main_modes():
  t=tim[mode]
  if t is None:assert x[mode]=='TO'
  else:
   assert len(t)==3 and statistics.median(t)==float(x[mode])
   assert statistics.median(a+b for a,b in zip(prep,t))==float(x[mode+'_total'])
 ans=(*[int(x[j]) for j in ['tc','ts','m','n']],list(map(tuple,O)))
 assert stats(ans)==tuple(int(x[j]) for j in ('sensitive','affected','sumE','sum3'))
 assert int(x['Q'])==sum(a*b for a,b in loc)
 if family in ('cases','stressB') or '--all' in sys.argv:
  D1,T=prepare(row)
  assert D==D1 and calc(T,'dual')==ans
 if f=='stressB':
  K=ans[2]*ans[3]
  assert all((e,a,b)==((0,0,K) if j%16==1 else (K//2,K//2,0)) for j,(e,a,b) in zip(D,ans[-1]))
  if key in ['9','10','11']:
   z=json.load(open(base/('stressB_'+key+'_enum.json')))[0]
   assert z['D']==D and z['counts']==O and z['match']
main=[x for x in rows if x['family'] in ('uniform','cluster')]
assert len(main)==480 and sum(int(r['sensitive'])>0 for r in main)==355 and sum(int(r['affected'])>0 for r in main)==386
for family,a in [('main',main),('original',[x for x in rows if x['family']=='original'])]:
 for low,high in [(1,1),(2,9),(10,99),(100,999),(1000,10**10)]:
  subset=[x for x in a if low<=int(x['Q'])<=high]
  print(family,low,len(subset),*[round(statistics.median(float(x[k]) for x in subset if x[k]!='TO'),3) for k in main_modes()])
  if low>=100:assert all(float(x['vector'])<min(float(x['dual']),float(x['enum']) if x['enum']!='TO' else 2000) for x in subset)
print('Verified archived tables and timings.')
