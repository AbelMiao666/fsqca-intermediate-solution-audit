import csv
from pathlib import Path
import core
from sensitivity import read,calculate

root = Path(__file__).parent
for name,d in [('case1',[1]*6+[None]),('case2',[1]*5)]:
    path = root/'true_table'/(name+'_true_table.csv')
    assert path.read_bytes()==(root/'replication/inputs'/path.name).read_bytes()
    data = read(path)
    df,k,mean = calculate(data,d)
    C,S,pairs,_ = core.analyze_all(data,d)
    assert len(C)*len(S)==k
    with (root/'replication/output'/(name+'.csv')).open() as f:
        expected = list(csv.reader(f))
    assert list(csv.reader(df.to_csv(index=False).splitlines()))==expected
    for row in df.itertuples():
        r = tuple(map(int,row.row))
        assert [row.E,row.A,row.B]==[sum(r in getattr(p,field) for p in pairs) for field in ('used_remainders','GA','GB')]
    print(name,len(df),k,mean)
