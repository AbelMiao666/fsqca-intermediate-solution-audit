from streamlit.testing.v1 import AppTest

app = AppTest.from_file('app.py', default_timeout=30).run()
app.button[0].click().run()
assert not app.exception and not app.error
assert app.metric[0].value == '3.50'
for scope, size in [('Selected admissions',22),('Admission changes',7),('Reachable',22),('Unreachable',94),('All',116)]:
    next(x for x in app.selectbox if x.label=='Show remainders').select(scope).run()
    assert not app.exception and len(app.dataframe[-1].value)==size
    print(scope,size)
pars = next(x for x in app.selectbox if x.label=='Parsimonious cover')
pars.select_index(5).run()
assert not app.exception and app.metric[0].value != '3.50'
next(x for x in app.selectbox if x.label=='Example').select('case2_true_table.csv').run()
app.button[0].click().run()
assert not app.exception and not app.error and len(app.dataframe[-1].value)==1
assert app.dataframe[-1].value.iloc[0]['SE']=='NA'
assert app.metric[0].value=='NA'
print("Single record passed")
