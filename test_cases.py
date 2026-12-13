import csv
from pathlib import Path
import core
from tempfile import TemporaryDirectory
import pandas as pd
from sensitivity import read, calculate, selected_profile

root = Path(__file__).parent
for name,d in [('case1',[1]*6+[None]),('case2',[1]*5)]:
    path = root/'true_table'/(name+'_true_table.csv')
    assert path.read_bytes()==(root/'replication/inputs'/path.name).read_bytes()
    data = read(path)
    df,k,mean = calculate(data,d)
    C,S,pairs,conflicts = core.analyze_all(data,d)
    assert len(C)*len(S)==k
    with (root/'replication/output'/(name+'.csv')).open() as f:
        expected = list(csv.reader(f))
    assert list(csv.reader(df.to_csv(index=False).splitlines()))==expected
    for row in df.itertuples():
        r = tuple(map(int,row.row))
        assert [row.E,row.A,row.B]==[sum(r in getattr(p,field) for p in pairs) for field in ('used_remainders','GA','GB')]
    _, _, _, choices_c, choices_s, _, _, _ = calculate(data, d, choices=True)
    by_cover = {(frozenset(C[r.complex_id-1]),frozenset(S[r.parsimonious_id-1])):r for r in pairs}
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"check.xlsx"
        core.make_report(data,C,S,pairs,conflicts,d,path)
        sheet = pd.read_excel(path, sheet_name="Intermediate_All", keep_default_na=False)
    for c in choices_c:
        for s in choices_s:
            r = by_cover[frozenset(c),frozenset(s)]
            profile, total, score = selected_profile(data,d,df,k,c,s)
            assert total == sum(len(r.used_remainders - x.used_remainders) for x in pairs)
            assert score == (total/(k-1) if k>1 else 'NA')
            row = sheet.iloc[pairs.index(r)]
            assert row.omissions == total
            assert row.L_sel == score or abs(row.L_sel-score)<1e-12
    profile, total, score = selected_profile(data,d,df,k,choices_c[0],choices_s[0])
    if name == 'case1':
        assert (total,score)==(49,3.5)
        assert set(profile.loc[profile.omitted_by.eq(12),'row'])=={'1101011','1101111'}
    else:
        assert score=='NA'
    print(name,len(df),k,mean,score)
