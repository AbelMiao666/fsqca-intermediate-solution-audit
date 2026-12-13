from pathlib import Path
from itertools import product,combinations
from collections import Counter
import csv,openpyxl,core,time
from vector_dp import vector_dp
O=Path('output');O.mkdir(exist_ok=True)
def rows(q):return set(product((0,1),repeat=q))
def pat(t):return core.term_to_pattern(t)
def coverkey(c):return tuple(sorted(map(pat,c)))
def cube(t,U):return {x for x in U if all(a==None or a==b for a,b in zip(t,x))}
def move(c,s,d):
 t=list(c)
 for i,z in enumerate(d):
  if z==None or z==t[i] or t[i]==None:continue
  if s[i]==None:t[i]=None
 return tuple(t)
def terms(q):return product((0,1,None),repeat=q)
def local():
 count=0
 for q in range(1,5):
  U=rows(q);g={t:cube(t,U) for t in terms(q)}
  for d in terms(q):
   for c,X in g.items():
    up={y for y in U if any(all(a==b or b==z for a,b,z in zip(x,y,d)) for x in X)}
    for s,Y in g.items():
     if X<=Y:
      assert g[move(c,s,d)]==Y&up;count+=1
 print('effective triples',count)
def minimum(P,I,g):
 for k in range(len(I)+1):
  L=[t for t in combinations(I,k) if P<=set().union(*(g[s] for s in t))]
  if L:return L
def check(P,N,d,name,case=0):
 U=rows(len(d));R=U-P-N;g={t:cube(t,U) for t in terms(len(d))}
 def pi(Z):
  T=[t for t,X in g.items() if X&P and X<=Z]
  return [t for t in T if not any(g[t]<g[b] for b in T)]
 I=pi(P|R);J=pi(P);C=minimum(P,J,g);S=minimum(P,I,g)
 D=sorted(core.up_closure(P,U,d)&R)
 def mask(X,B):return sum(1<<i for i,x in enumerate(B) if x in X)
 tot=Counter();log={r:[] for r in R};bounds=[]
 for c in C:
  E=[set().union(*(core.up_closure(g[t],U,d)&g[s]&R for t in c if g[t]<=g[s])) for s in I]
  args=([mask(g[s],sorted(P)) for s in I],len(P),[mask(e,D) for e in E],[mask(g[s],D) for s in I],len(D))
  r1=vector_dp(*args)
  assert r1[:2]==(len(S[0]),len(S))
  for r,v in zip(D,r1[2]):
   for a,n in zip(('admitted','GA','GB'),v):tot[r,a]+=n
  for s in S:
   M=set().union(*(g[move(t,b,d)] for t in c for b in s if g[t]<=g[b]))
   B=set().union(*(g[b] for b in s))
   assert M&R==set().union(*(E[I.index(b)] for b in s))
   bounds.append(len(B&R))
   for r in R:log[r].append('not_reachable' if r not in D else 'admitted' if r in M else 'GA' if r in B else 'GB')
 K=len(C)*len(S)
 with open(O/(name+'.csv'),'w',newline='') as f:
  w=csv.writer(f);w.writerow('row E A B unreachable pairs diffE diff3 SE S3'.split())
  for r,v in sorted(log.items()):
   e,a,b=[tot[r,x] for x in ['admitted','GA','GB']]
   row=[core.bitstr(r),e,a,b,v.count('not_reachable')]
   if r in D:
    t=K*(K-1)//2;z=sum((x=='admitted')!=(y=='admitted') for x,y in combinations(v,2));h=sum(x!=y for x,y in combinations(v,2))
    assert z==e*(a+b) and h==z+a*b and e+a+b==K
    for binary,target in [(True,z),(False,h)]:
     seq=[x=='admitted' for x in v] if binary else v
     n=len(S);groups=[Counter(seq[l:l+n]) for l in range(0,K,n)]
     within=sum(n*(n-1)//2-sum(j*(j-1)//2 for j in g.values()) for g in groups)
     across=sum(n*n-sum(g[u]*f[u] for u in g) for g,f in combinations(groups,2))
     assert within+across==target
    assert (e,a,b)==tuple(v.count(x) for x in ['admitted','GA','GB'])
    row+=[t,z,h,z/t if t else 'NA',h/t if t else 'NA']
   else:row+=['NA']*5
   w.writerow(row)
 print(name,len(P),len(N),len(R),'h,m,n,D',len(I),len(C),len(S),len(D),'bounds',min(bounds),max(bounds))
 supports=[{r for r in D if log[r][u]=='admitted'} for u in range(K)]
 dist=sum(len(a^b) for a,b in combinations(supports,2))
 assert dist==sum(tot[r,'admitted']*(K-tot[r,'admitted']) for r in D)
 print('distance numerator',dist)
 if case==1:
  assert dist==318 and len(I)==10 and len(set().union(*S))==9
  assert {pat(t) for t in set(I)-set().union(*S)}=={'-1---10'}
 if not case:
  print('C',list(map(coverkey,C)),'S',list(map(coverkey,S)),{core.bitstr(r):v for r,v in log.items() if len(set(v))>1})
  return
 data=core.load_truth_table('inputs/'+name+'_true_table.csv',outcome='Y' if case==1 else 'SURV',use_outcome_column=True)
 assert data.P==P and data.N==N and data.R==R
 for Z,L in [(set(),J),(R,I)]:
  assert core.prime_implicants(P,Z,U)==set(L)
  assert 2**len(L)<100000
 c0,s0,results,_=core.analyze_all(data,d)
 for X,Y in [(c0,C),(s0,S)]:assert set(map(coverkey,X))==set(map(coverkey,Y))
 book=openpyxl.load_workbook(next(Path('inputs').glob(name+'*.xlsx')),data_only=True,read_only=True)
 def sheet(tab):return list(book[tab].values)[1:]
 def key(x):return tuple(sorted(i.strip() for i in x.split(';')))
 assert {r[3] for r in sheet('Parsimonious_PI_Chart')}==set(map(pat,I))
 ck={r[0]:key(r[2]) for r in sheet('Complex_Covers')};sk={r[0]:key(r[2]) for r in sheet('Parsimonious_Covers')}
 old={(ck[r[1]],sk[r[2]],str(r[-3])):r[-1] for r in sheet('Remainder_Status')}
 new={}
 for x in results:
  c,s=c0[x.complex_id-1],s0[x.parsimonious_id-1];b=x.BS&R
  assert x.UT==P|x.used_remainders and x.UMS==P|(b&set(D)) and x.UMR==P|set(D)
  u=C.index(next(t for t in C if set(t)==set(c)))*len(S)+S.index(next(t for t in S if set(t)==set(s)))
  for r in R:
   v='admitted' if r in x.UT else 'GA' if r in x.GA else 'GB' if r in x.GB else 'not_reachable'
   assert v==log[r][u]
   new[coverkey(c),coverkey(s),core.bitstr(r)]=v
 assert new==old,(list(old.items())[:1],list(new.items())[:1])
 print('matched',len(old),Counter(old.values()))
 with open(O/(name+'_covers.csv'),'w',newline='') as f:
  w=csv.writer(f);w.writerow(['patterns','span','remainder_boundary'])
  for s in S:
   X=set().union(*(g[t] for t in s));w.writerow([' '.join(coverkey(s)),len(X),len(X&R)])
if __name__=='__main__':
 local()
 for i,d in enumerate([[1]*6+[None],[1]*5],1):
  P=set();N=set();name='case'+str(i)
  for line in list(csv.reader(open('inputs/'+name+'_true_table.csv',encoding='utf-8-sig')))[1:]:
   q=len(d)
   if int(line[q])>0:(P if line[q+1]=='1' else N).add(tuple(map(int,line[:q])))
  check(P,N,d,name,i)

 def mk(s):return {tuple(map(int,i)) for i in s.split()}
 for p,n,name in [('100 111','001 110','ABE'),('000 001 010 011 110','101','AB'),('000 001 100 110 111','010 101','multi')]:
  check(mk(p),mk(n),[1]*3,name)
 for k in range(2,51):
  for e in range(k+1):
   for a in range(k-e+1):
    b=k-e-a
    x=e*(a+b);y=x+a*b
    assert x<=k*k//4 and y<=k*k//3 and ((x==0)==(e in (0,k))) and ((y==0)==(k in (e,a,b)))
 print('bounds passed')
 check(mk('0000 0010 0011 0100 1100 1111'),mk('0110 0111 1001 1101'),[1]*4,'crossed')
