"""Fixed truth-table analysis using the original audit core."""
import csv
from pathlib import Path
import tempfile
import pandas as pd
import core
from vector_dp import vector_dp


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        header = next(csv.reader(f), [])
    if not header or len(set(header)) != len(header):
        raise ValueError("Missing or duplicate headers")
    df = pd.read_csv(path)
    cols, y, number, *_ = core.infer_columns(df)
    if not y or not 1 <= len(cols) <= 9:
        raise ValueError("Use 1–9 binary conditions followed by an optional number and a binary outcome")
    if number:
        n = df[number]
        if not all(str(x).isascii() and str(x).isdigit() for x in n):
            raise ValueError("Invalid number")
        df = df[n > 0]
    if not df[cols+[y]].isin([0,1]).all().all() or df.duplicated(cols).any():
        raise ValueError("Check binary cells and duplicate configurations")
    if not 1 <= df[y].sum() <= 14:
        raise ValueError("Expected 1–14 positive rows")
    return core.load_truth_table(path, outcome=y, use_outcome_column=True)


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


def panel(st,zh):
    tr = lambda a,b: a if zh else b
    st.title(tr("逻辑余项敏感性分析","Logical remainder sensitivity"))
    st.caption(tr("直接使用真值表的结果列。每个观测组态占一行，省略的组态作为余项。","Use the assigned outcome. Supply one row per observed configuration. Omitted configurations are remainders."))
    file = st.file_uploader(tr("上传真值表 CSV","Upload truth table CSV"),type=["csv"])
    base = Path(__file__).parent/'true_table'
    if not file:
        name = st.selectbox(tr("示例","Example"),sorted(p.name for p in base.glob('*.csv')))
        raw = (base/name).read_bytes()
    else:
        raw = file.getvalue()
    try:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td)/'input.csv'
            path.write_bytes(raw)
            data = read(path)
        st.write(f"P = {len(data.P)} · N = {len(data.N)} · R = {len(data.R)} · Y = {data.outcome_col}")
        st.dataframe(data.df)
        d = []
        for c in data.condition_cols:
            val = st.sidebar.selectbox(c,["1 ↑","0 ↓","– fixed"],index=2 if c=="G" and raw==(base/'case1_true_table.csv').read_bytes() else 0,key="sensitivity_"+c+str(hash(raw)))
            d.append({"1":1,"0":0,"–":None}[val[0]])
        key = (raw,tuple(d))
        if st.button(tr("计算敏感性","Calculate sensitivity")):
            st.session_state["profiles"] = (key,calculate(data,d))
        if st.session_state.get("profiles",(None,))[0] == key:
            df,k,mean = st.session_state["profiles"][1]
            live = df.unreachable.eq(0)
            change = live & df.E.gt(0) & df.E.lt(k)
            pairs = k*(k-1)//2
            avg = f"{mean:.6f}" if pairs else "NA"
            st.write(tr(f"覆盖记录 {k} · 记录对 {pairs} · 平均布尔距离 {avg}",
                        f"Records {k} · Record pairs {pairs} · Mean Hamming distance {avg}"))
            st.write(tr(f"可达 {live.sum()} · 纳入变化 {change.sum()} · 不可达 {(~live).sum()}",
                        f"Reachable {live.sum()} · Admission changes {change.sum()} · Unreachable {(~live).sum()}"))
            if not pairs:
                st.info(tr("只有一条记录，没有可比较的记录对。分歧率为 NA。","One record gives no distinct pairs. Both scores are NA."))
            st.caption(tr("E 纳入，A 边界内排除，B 边界外排除。SE 为纳入分歧，S3 为三态分歧。","E admitted, A excluded inside, B excluded outside. SE measures admission disagreement and S3 measures three-state disagreement."))
            options = ["纳入变化","可达","不可达","全部"] if zh else ["Admission changes","Reachable","Unreachable","All"]
            masks = [change,live,~live,live | ~live]
            active = [i for i,m in enumerate(masks) if m.any() or i==3]
            pick = st.selectbox(tr("显示余项","Show remainders"),[options[i] for i in active],key="scope_"+str(hash(key)))
            view = df.loc[masks[options.index(pick)]].copy()
            if view.unreachable.gt(0).any():
                st.info(tr(f"不可达行在全部 {k} 条记录中均不可达，配对统计不适用。NA 不代表零分歧。",
                           f"Unreachable rows are outside directional reach in all {k} records. Pair statistics are inapplicable (NA)."))
            view.insert(1,tr("状态","Status"),[tr("不可达","Unreachable") if u else tr("纳入变化","Admission changes") if 0<e<k else tr("始终纳入","Always admitted") if e else tr("始终排除","Always excluded") for e,u in zip(view.E,view.unreachable)])
            view = view.drop(columns="unreachable")
            for col in ["SE","S3"]:
                view[col] = view[col].map(lambda x: x if x=="NA" else f"{x:.6f}")
            st.dataframe(view.astype(str),hide_index=True)
            st.caption(tr(f"显示 {len(view)} 行，CSV 导出全部 {len(df)} 行，保留完整精度。",f"Showing {len(view)} rows. CSV includes all {len(df)} rows at full precision."))
            st.download_button("CSV",df.to_csv(index=False).encode("utf-8-sig"),"profiles.csv","text/csv")
    except (ValueError,RuntimeError,ArithmeticError) as error:
        st.error(str(error))
