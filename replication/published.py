"""Fixed truth-table analysis using the original audit core."""
import csv
from pathlib import Path
import tempfile
import pandas as pd
import core
from vector_dp import vector_dp


def calculate(data, directions):
    P,R,U = data.P,data.R,data.universe
    if len(directions)!=len(data.condition_cols) or any(v not in (0,1,None) for v in directions):
        raise ValueError("Invalid directions")
    C = core.minimize_tied_covers(P,set(),U)
    I = list(core.prime_implicants(P,R,U))
    D = sorted(core.up_closure(P,U,directions) & R)
    totals = {r:[0,0,0] for r in D}
    def mask(S,B):
        return sum(1<<i for i,x in enumerate(B) if x in S)
    spans = [core.gamma(s,U) for s in I]
    A = [mask(S,sorted(P)) for S in spans]
    V = [mask(S,D) for S in spans]
    K = 0
    for c in C:
        H = [mask(core.compute_E(c,(s,),P,R,U,directions),D) for s in I]
        _,n,counts = vector_dp(A,len(P),H,V,len(D))
        K += n
        for r,v in zip(D,counts):
            totals[r] = [x+y for x,y in zip(totals[r],v)]
    T = K*(K-1)//2
    rows = []
    distance = 0
    for r in sorted(R):
        e,a,b = totals.get(r,(0,0,0))
        if r in totals and e+a+b != K:
            raise ArithmeticError("Partition error")
        x = e*(a+b)
        distance += x
        scores = [T,x,x+a*b,x/T if T else 'NA',(x+a*b)/T if T else 'NA']
        rows.append([core.bitstr(r),e,a,b,K-e-a-b]+(scores if r in totals else ['NA']*5))
    return pd.DataFrame(rows,columns='row E A B unreachable pairs diffE diff3 SE S3'.split()),K,distance/T if T else 'NA'



from itertools import combinations
base = Path(__file__).resolve().parent
out = base/'output/published'
out.mkdir(parents=True,exist_ok=True)
summary = []
for name, d in [('case1',[1]*6+[None]), ('case2',[1]*5), ('Krook',[1]*5),
                ('Africa',[1,1,1,1,0]), ('Burnout',[1]*4)]:
    f = base/'inputs'/(name+'_true_table.csv' if name.startswith('case') else 'published/'+name+'.csv')
    data = core.load_truth_table(f, use_outcome_column=True)
    df,k,mean = calculate(data,d)
    C,S,pairs,_ = core.analyze_all(data,d)
    assert len(C)*len(S)==k==len(pairs)
    for row in df.itertuples():
        r = tuple(map(int,row.row))
        counts = [sum(r in getattr(p,field) for p in pairs) for field in ('used_remainders','GA','GB')]
        assert counts == [row.E,row.A,row.B] and k-sum(counts)==row.unreachable
    dist = sum(len(a.used_remainders ^ b.used_remainders) for a,b in combinations(pairs,2))
    assert mean == (dist/(k*(k-1)//2) if k>1 else 'NA')
    live = df[df.unreachable==0]
    if name == 'case1':
        # Identify functions by the full Boolean support of the final expression.
        groups = {}
        for pair in pairs:
            support = frozenset(core.gamma_cover(pair.intermediate_cover, data.universe))
            assert support == data.P | pair.used_remainders
            groups.setdefault(support, []).append(pair)
        supports = sorted(groups, key=lambda x: (len(x), sorted(x)))
        assert [(len(x-data.P),len(groups[x])) for x in supports] == [
            (15,2),(17,2),(18,4),(20,4),(21,1),(22,2)]
        assert sum(len(groups[x])*len(groups[y])*len(x^y)
                   for x,y in combinations(supports,2)) == dist
        with (out/'school_functions.csv').open('w',newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['function','records','admitted_count','complex_id',
                             'parsimonious_id','admitted_rows'])
            for j,x in enumerate(supports,1):
                for pair in groups[x]:
                    writer.writerow([j,len(groups[x]),len(x-data.P),pair.complex_id,
                                     pair.parsimonious_id,' '.join(sorted(map(core.bitstr,x-data.P)))])
        aligned = []
        for x in supports:
            for a,b in combinations(groups[x],2):
                changed = a.GA ^ b.GA
                assert changed == a.GB ^ b.GB
                aligned.append([a.parsimonious_id,b.parsimonious_id,len(changed),
                                ' '.join(sorted(map(core.bitstr,changed)))])
        assert len(aligned) == 15 and sum(row[2]>0 for row in aligned) == 4
        with (out/'school_equal_functions.csv').open('w',newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['parsimonious_id_1','parsimonious_id_2','rows_switching_exclusion','rows'])
            writer.writerows(aligned)
        # Retain every minimum-term cover with the lowest total literal count.
        assert len(C) == 1
        costs = [sum(v is not None for term in cover for v in term) for cover in S]
        selected = [s for s,cost in zip(S,costs) if cost == min(costs)]
        assert len(selected) == 1 and min(costs) == 5
        patterns = sorted(core.term_to_pattern(t) for t in selected[0])
        assert patterns == sorted(['---1---','-11----','1-----0'])
        admitted = core.compute_E(C[0],selected[0],data.P,data.R,data.universe,d)
        assert len(admitted) == len(live) == 22
        variable = live[(live.E>0)&(live.E<k)]
        assert len(variable) == 7
        with (out/'school_tiebreak.csv').open('w',newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['row','original_E','original_K','share','selected_PI_patterns',
                             'literals','selected_admission','restricted_K','restricted_mean'])
            for row in variable.itertuples():
                keep = tuple(map(int,row.row)) in admitted
                assert keep
                writer.writerow([row.row,row.E,k,row.E/k,' '.join(patterns),min(costs),int(keep),1,'NA'])
    summary.append([name,len(C),len(S),k,len(live),int((live.E==k).sum()),int(((live.E>0)&(live.E<k)).sum()),dist,mean])
    print(summary[-1],live[live.S3!=live.SE].row.tolist())
    df.to_csv(out/(name+'.csv'),index=False)
with (out/'summary.csv').open('w',newline='') as stream:
    csv.writer(stream).writerows([['study','complex','parsimonious','K','reachable','always','variable','distance_sum','mean']]+summary)
