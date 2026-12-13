import pandas as pd
from pathlib import Path
import os
os.chdir(Path(__file__).parent)
d=pd.concat([pd.read_csv(f,keep_default_na=False,dtype={'P':str,'N':str}) for f in ['profiles.csv','compatible.csv']],ignore_index=True)
def rows(s):return [int(x,2) for x in s.split()]
def reach(a):
 P,N=rows(a.P),rows(a.N)
 U={r for r in range(1<<a.q) if any(x&r==x and not (r^x)&a.fixed for x in P)}
 return tuple(sorted(U-set(P)-set(N))),bool(U.intersection(N))
d['reach'],d['conflict']=zip(*(reach(x) for x in d.itertuples()))
assert (d.reach.map(len)==d.D).all()
d['stable']=d.variable==0;d['more']=d.extra>0;d['miss']=d.hidden>0;d['split']=d.stable&d.more
v=d[(d.K>1)&(d.D>0)].copy()
v['meanE']=v.meanE.astype(float)
def summary(data):
 return data.groupby(['q','fixed']).agg(total=('K','size'),stable=('stable','sum'),extra=('more','sum'),hidden=('miss','sum'),split=('split','sum'),maxK=('K','max'))
assert not d[d['sample']=='compatible'].conflict.any()
assert len(d)==33540
stats=[]
for (a,q,f),x in d.groupby(['sample','q','fixed']):
 y=x[(x.D>0)&(x.K>1)]
 stats.append([a,q,f,len(x),x.conflict.sum(),len(y),y.stable.sum(),y.more.sum(),y.miss.sum(),y.split.sum()])
z=pd.DataFrame(stats,columns='design q fixed all conflicts eligible stable more hidden split'.split())
z.to_csv('summary.csv',index=False)
print(z.groupby(['design','fixed']).sum().to_string())
print(z[z.design=='compatible'].to_string(index=False))
for key,x in v[v.q>=5].groupby(['sample','fixed']):
 print(key,x.K.rank().corr(x.meanE.rank()),len(x[x.K==2]),len(x[(x.K==2)&x.stable]))
x=v[(v['sample']=='compatible')&v.split&(v.fixed==0)].sort_values(['q','K','neg','D'])
print(x.head(2).to_string(index=False))
