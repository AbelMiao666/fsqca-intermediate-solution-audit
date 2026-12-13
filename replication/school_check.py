"""Run python school_check.py PATH_TO_CALIBRATED_CSV [encoding]. No school records are bundled."""
from pathlib import Path
from collections import Counter, defaultdict
import sys
import pandas as pd
import numpy as np

def check(path, encoding="gb18030"):
    data = pd.read_csv(path, encoding=encoding)
    names = 'ZCZC KTQD JPJL BZJZ JCSSJS SZZYCY JXSQXT'.split()
    X = data[names].to_numpy(float)
    y = data.ZF.to_numpy(float)
    assert len(X)==58 and data.iloc[:,0].nunique()==58
    assert all(((v>=0)&(v<=1)).all() for v in (X,y))
    groups = defaultdict(list)
    for code,x in zip(data.iloc[:,0],X):
        groups[tuple(a for a,v in zip('ABCDEFG',x) if v==.5)].append(code)
    assert len(groups[()])==19
    for cols,codes in sorted(groups.items()):
        if cols:
            print(','.join(cols), len(codes), *codes)
    counts = Counter(tuple(x>.5) for x in X if not (x==.5).any())
    table = pd.read_csv(Path(__file__).parent/'inputs'/'case1_true_table.csv')
    assert len(counts)==len(table)==12
    errors = []
    for _,row in table.iterrows():
        a = row[list('ABCDEFG')].to_numpy(int)
        m = np.where(a,X,1-X).min(axis=1)
        assert (m>.5).sum()==counts[tuple(a)]==row.number
        i = np.minimum(m,y).sum()
        j = np.minimum.reduce([m,y,1-y]).sum()
        raw,pri = i/m.sum(),(i-j)/(m.sum()-j)
        errors.append(max(abs(raw-row['raw consist.']),abs(pri-row['PRI consist.'])))
        assert int(raw>=.8 and pri>=.7)==row.Y
    assert max(errors)<.000002
    print('12 rows matched. Maximum absolute difference:',max(errors))

if __name__=='__main__':
    check(*sys.argv[1:])
