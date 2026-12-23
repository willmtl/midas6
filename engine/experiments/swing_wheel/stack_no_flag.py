# User doubt (2026-12-23): flagship lost Oct/Nov(/Dec) 2026. (1) how normal is a 3-month losing run for flagship;
# (2) the QQQ-200d rotation of stack_full_grid.py with flagship forced to 0, weights re-picked on IS.
src = open('engine/experiments/swing_wheel/stack_full_grid.py').read()
exec(src[:src.index('grid =')])
f = FL[FL.index <= '2026-12-01']   # drop the bad 2026-12-31 row
mo = (1 + f).groupby(f.index.to_period('M')).prod() - 1
run_ = (mo < 0).astype(int); streak = run_.groupby((run_ == 0).cumsum()).cumsum()
print('flagship months', len(mo), 'losing', (mo < 0).sum(), '| runs of >=3 losing months end:', [str(p) for p in streak[streak == 3].index])
eq = (1 + f).cumprod(); fdd = eq / eq.cummax() - 1
print(f'flagship DD now {fdd.iloc[-1]*100:.1f}%  worst {fdd.min()*100:.1f}% on {fdd.idxmin().date()}  last 3m {((1+mo[-3:]).prod()-1)*100:.1f}%')
print('flagship Sharpe by yr ' + ' '.join(f"{y}:{sh(x):.1f}" for y, x in f[f.index >= '2016'].groupby(f.index.year)))
print('worst 3-month returns:', (((1 + mo).rolling(3).apply(lambda x: x.prod()) - 1) * 100).nsmallest(5).round(1).to_dict())
grid = list(itertools.product(('c0', 'c3'), (.7, 1.0), (0, .2, .3), (0,), (0, .1), (0, .1, .25)))
res = sorted(grid, key=lambda g: -sh(mk(*g)[IS]))
lab = lambda g: f"{g[0]} core {g[1]} shells {g[2]} flag {g[3]} BTC {g[4]} putratio {g[5]}"
show('static best IS, no flagship: ' + lab(res[0]), mk(*res[0]))
r = pd.Series(0.0, index=sess)
for reg in (True, False):
    msk = (up.reindex(sess).fillna(False) == reg)
    g = max(grid, key=lambda g: sh(mk(*g)[IS][msk[IS]]))
    print(('up  ' if reg else 'down') + ' pick: ' + lab(g)); r[msk] = mk(*g)[msk]
show('rotation by QQQ 200d, no flagship', r)
