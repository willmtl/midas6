exec(open('test_c.py').read().split("S = {")[0])
def di(n):
    a_ = lambda s: s.ewm(alpha=1/n, adjust=False).mean(); at = a_(tr); return 100 * a_(pdm) / at > 100 * a_(mdm) / at
PER = {'2014-19': ('2014', '2019'), '2020-23': ('2020', '2023'), '2024+': ('2024', '2026')}
def strat(sg):
    pos = sg.reindex(idx).fillna(False).astype(float).shift(1).fillna(0); return pos * r - pos.diff().abs().fillna(0) * .001, pos
def sh(x): return x.mean() / x.std() * np.sqrt(365)
def line(n, sg):
    x, pos = strat(sg); return f"{n:44s} " + '  '.join(f"{sh(x[a_:b]):5.2f}" for a_, b in PER.values()) + f"  in {pos['2014':].mean():.0%}  switches/yr {pos['2014':].diff().abs().sum()/13:.0f}"
print(' ' * 45 + '2014-19 2020-23 2024+')
print(line('ADOPTED trend AND NUPL', AND))
for n in (7, 10, 14, 21, 28):
    print(line(f'adopted AND +DI>-DI({n})', AND & di(n)))
print(line('NUPL AND +DI>-DI(14) (DI replaces trend)', nsma & di(14)))
print(line('control: adopted AND close > 10d ago', AND & (P > P.shift(10))))
print(line('control: adopted AND close > 50d ago', AND & (P > P.shift(50))))
pd.DataFrame({'and': AND, 'and_di': AND & di(14), 'btc_ret': r}).to_parquet('di_legs.parquet')
