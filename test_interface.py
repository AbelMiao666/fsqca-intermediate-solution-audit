from streamlit.testing.v1 import AppTest

app = AppTest.from_file('app.py', default_timeout=30).run()
app.button[0].click().run()
assert not app.exception and not app.error
for scope, size in [('Admission changes',7),('Reachable',22),('Unreachable',94),('All',116)]:
    next(x for x in app.selectbox if x.label=='Show remainders').select(scope).run()
    assert not app.exception and len(app.dataframe[-1].value)==size
    print(scope,size)
next(x for x in app.selectbox if x.label=='Example').select('case2_true_table.csv').run()
app.button[0].click().run()
assert not app.exception and not app.error and len(app.dataframe[-1].value)==1
assert app.dataframe[-1].value.iloc[0]['SE']=='NA'
print("Single record passed")
