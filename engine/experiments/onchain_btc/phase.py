# Which BTC rule works in which cycle phase (phase = NUPL level, lagged 1 day). Pick per phase on 2014-2021, test 2022+.
exec(open('test_a.py').read().split("PER = {")[0])
d = P.diff(); rs = 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1/14).mean() / (-d).clip(lower=0).ewm(alpha=1/14).mean())
def hold(entry, n):   # in market n days after each entry day
    s = pd.Series(0.0, idx); e = entry.reindex(idx).fillna(False)
    for t in idx[e.values]: s[t:t + pd.Timedelta(days=n - 1)] = 1
    return s.astype(bool)
nsma = NUPL > NUPL.rolling(180).mean()
RULES = {'cash': pd.Series(False, idx), 'buy-hold': pd.Series(True, idx), 'trend 20d': trend, 'NUPL>SMA180': nsma,
         'trend AND NUPL': trend & nsma, 'dip RSI14<30 hold 30d': hold(rs < 30, 30), 'trend OR NUPL': trend | nsma}
ph = pd.cut(NUPL, [-9, 0, .25, .5, .75, 9], labels=['1 capitulation <0', '2 hope 0-.25', '3 optimism .25-.5', '4 belief .5-.75', '5 euphoria >.75']).shift(1)
def ret(s):
    pos = s.reindex(idx).fillna(False).astype(float).shift(1).fillna(0); return pos * r - pos.diff().abs().fillna(0) * .001
X = pd.DataFrame({k: ret(v) for k, v in RULES.items()})
ERA = {'2014-21': ('2014', '2021'), '2022+': ('2022', '2026')}
print('days per phase:', ph['2014':].value_counts().sort_index().to_dict())
print('\nmean daily return x365 (%) inside each phase  [2014-21 | 2022+]')
tab = {}
for p in ph.cat.categories:
    m_ = ph == p; row = {}
    for k in RULES:
        a = X[k][m_]['2014':'2021']; b = X[k][m_]['2022':]
        row[k] = f"{a.mean()*365*100:6.0f} | {b.mean()*365*100:6.0f}" if len(b) else f"{a.mean()*365*100:6.0f} |    n/a"
    tab[f"{p} ({m_['2014':'2021'].sum()}d|{m_['2022':].sum()}d)"] = row
print(pd.DataFrame(tab).T.to_string())
# switcher: per phase choose the rule with best 2014-21 annualised return inside that phase (ties -> simpler)
pick = {}
for p in ph.cat.categories:
    m_ = (ph == p)['2014':'2021']; sc = {k: X[k]['2014':'2021'][m_].mean() for k in RULES}
    pick[p] = max(sc, key=sc.get)
print('\npicked on 2014-21:', pick)
sw = pd.Series(False, idx)
for p, k in pick.items(): sw |= (ph == p) & RULES[k].reindex(idx).fillna(False)
X['phase switcher'] = ret(sw)
def st(x):
    e = (1 + x).cumprod(); y = len(x) / 365; return f"{(e.iloc[-1]**(1/y)-1)*100:6.1f}% Sh {x.mean()/x.std()*np.sqrt(365):5.2f} DD {(e/e.cummax()-1).min()*100:6.1f}%"
print('\nwhole strategy:'.ljust(28) + '2014-21'.ljust(34) + '2022+')
for k in ['buy-hold', 'trend 20d', 'trend AND NUPL', 'phase switcher']:
    print(f"  {k:24s} {st(X[k]['2014':'2021'])}   {st(X[k]['2022':])}")
print('\ncurrent phase:', ph.iloc[-1], f"(NUPL {NUPL.iloc[-1]:.3f})")
pd.DataFrame({'sw': sw, 'and': trend & nsma}).to_parquet('phase_sig.parquet')
