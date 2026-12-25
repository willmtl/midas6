"""When does a stock that is cheap vs its own P/E history turn up? Event = first month-end with z < -1.5 on both P/E measures
(pe_zscore.py), S&P 500 member, none in the prior 12 months. (1) hindsight: where the low falls in the next 252 sessions, vs all
other members the same month. (2) tradable: first session a trigger fires after the event, bought at the NEXT close, held 21/63/126
sessions, minus the equal-weight members; the same trigger on not-cheap stocks (z > -0.5) is the control. t on calendar-quarter means.
  python -I engine/experiments/pe_reversal.py engine/.cache/pe_z"""
import glob, json, os, sys
import numpy as np
import pandas as pd

P = sys.argv[1]; pk = pd.read_pickle(f'{P}/z_panel.pkl'); Z, ZN, M = pk['Z'], pk['ZN'], pk['M']
D = {}
for t in Z.columns:
    f = f'{P}/d1/{t}.json'
    if os.path.exists(f): j = json.load(open(f)); s = pd.Series(j['a'], pd.to_datetime(j['t'], unit='s').normalize(), dtype=float).dropna(); D[t] = s[~s.index.duplicated(keep='last')]
X = pd.DataFrame(D).sort_index(); X = X[X.notna().sum(axis=1) > 200]; Z, ZN, M = (q.reindex(columns=X.columns) for q in (Z, ZN, M)); n = len(X); ix = X.index
r = X.pct_change(fill_method=None); r = r.where(r.abs() < .8)
Md = M.astype(float).reindex(ix, method='ffill').fillna(0) > 0
U = (1 + r.where(Md).mean(axis=1).fillna(0)).cumprod(); V = X.values; Uv = U.values
fut = {h: (X.shift(-1 - h) / X.shift(-1) - 1).sub(U.shift(-1 - h) / U.shift(-1) - 1, axis=0).values for h in (21, 63, 126)}
sma = lambda k: X.rolling(k).mean(); s50, s200 = sma(50), sma(200)
up = r.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); dn = (-r.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean(); rsi = 100 * up / (up + dn)
Zd = Z.reindex(ix, method='ffill')
crs = lambda a: a & ~a.shift(1, fill_value=False)
lo252 = X.rolling(252, min_periods=60).min()
TR = {'close crosses above 50-day average': crs(X > s50), 'close crosses above 200-day average': crs(X > s200), '50-day average turns up': crs(s50 > s50.shift(10)), 'new 20-day high': crs(X >= X.rolling(20).max()), 'new 60-day high': crs(X >= X.rolling(60).max()),
      'RSI(14) back above 30': crs(rsi > 30), 'RSI(14) crosses 50': crs(rsi > 50), 'up 10% from the 1-year low': crs(X > 1.10 * lo252), 'up 20% from the 1-year low': crs(X > 1.20 * lo252), 'one-day jump of 5%+': r > .05, 'no new 1-year low for 60 sessions': crs((X > lo252).rolling(60).sum() == 60),
      'golden cross (50d over 200d)': crs(s50 > s200), 'beats the market over 3 months': crs((X / X.shift(63)).gt(U / U.shift(63), axis=0))}
TR = {k: v.values for k, v in TR.items()}
cheap = (Z < -1.5) & (ZN < -1.5) & M; other = (Z > -.5) & M


def events(c):
    o = []
    for t in c.columns:
        last = None
        for m in c.index[c[t].values]:
            if m < pd.Timestamp('2013-01-31'): continue
            if last is None or (m - last).days > 365:
                i = ix.searchsorted(m, side='right') - 1
                if i < n - 22 and np.isfinite(V[i, X.columns.get_loc(t)]): o.append((i, X.columns.get_loc(t)))
                last = m
    return np.array(o)


E = events(cheap); rng = np.random.default_rng(0)
C = events(other); print(len(E), 'cheap events,', len(C), 'control events; by year', pd.Series(ix[E[:, 0]].year).value_counts().sort_index().to_dict())


def path(ev):
    o = []
    for i, c in ev:
        if i + 252 >= n: continue
        p = V[i:i + 253, c] / V[i, c]
        if np.isnan(p).sum() > 5: continue
        k = int(np.nanargmin(p)); hi = np.nanmax(p[k:]); o.append((k, p[k] - 1, hi / p[k] - 1, p[252] - 1, Uv[i + 252] / Uv[i] - 1, V[i, c] / np.nanmax(V[max(0, i - 252):i + 1, c]) - 1))
    return pd.DataFrame(o, columns=['days', 'drop', 'reb', 'r12', 'u12', 'dd'])


# control matched by month: for each cheap event, 5 random not-cheap members on the same date
mt = []
for i, c in E:
    m = Z.index[Z.index.searchsorted(ix[i] + pd.offsets.MonthEnd(0))]; pool = np.where(other.loc[m].values & np.isfinite(V[i]))[0]
    if len(pool) >= 5: mt += [(i, x) for x in rng.choice(pool, 5, replace=False)]
print('\n=== 1. hindsight: the low within 252 sessions after the event')
for lab, e in (('cheap', E), ('not cheap, same dates', np.array(mt))):
    a = path(e); q = a.days.quantile([.25, .5, .75]).astype(int).tolist(); print(f'{lab}: n{len(a)} already {a.dd.median() * 100:.0f}% off its high | sessions to low: quartiles {q}; low in first 5 {(a.days <= 5).mean() * 100:.0f}%, by 21 {(a.days <= 21).mean() * 100:.0f}%, by 63 {(a.days <= 63).mean() * 100:.0f}%, by 126 {(a.days <= 126).mean() * 100:.0f}%, after 189 {(a.days > 189).mean() * 100:.0f}% | further drop median {a["drop"].median() * 100:.0f}%, worst tenth {a["drop"].quantile(.1) * 100:.0f}% | best rebound off the low {a.reb.median() * 100:+.0f}% | 12m later {a.r12.median() * 100:+.0f}% median, beats universe {(a.r12 > a.u12).mean() * 100:.0f}%')
a = path(E); print('by further drop: ', {lab: int(v) for lab, v in pd.cut(a['drop'], [-1, -.3, -.2, -.1, -.05, .01], labels=['>30%', '20-30%', '10-20%', '5-10%', '<5%']).value_counts().items()})


def score(idx):   # idx: list of (signal row, col); quarter-clustered mean
    if len(idx) < 20: return 'n/a'
    idx = np.array(idx); o = []
    for h in (21, 63, 126):
        v = fut[h][idx[:, 0], idx[:, 1]]; d = ix[idx[:, 0]]; g = np.isfinite(v); s = pd.Series(v[g], d[g]); qm = s.groupby(s.index.to_period('Q')).mean(); t = s.mean() / (qm.std() / len(qm) ** .5) if len(qm) > 3 else np.nan
        a_, b_ = s[s.index < '2020'], s[s.index >= '2020']; o.append(f'{h}d {s.mean() * 100:+5.1f}% med {s.median() * 100:+5.1f} t{t:+4.1f} [{a_.mean() * 100:+4.1f}|{b_.mean() * 100:+4.1f}]')
    return '  '.join(o)


def fire(ev, T_, w=252):
    o = []; lag = []; rise = []
    for i, c in ev:
        k = np.flatnonzero(T_[i + 1:min(i + 1 + w, n - 1), c])
        if len(k): j = i + 1 + k[0]; o.append((j, c)); lag.append(k[0] + 1); lowp = np.nanmin(V[i:j + 1, c]); rise.append((V[j, c] / lowp - 1, np.nanmin(V[j:min(j + 253, n), c]) >= lowp))
    return o, lag, rise


print('\n=== 2. tradable: excess over the average member after each trigger [to 2019 | 2020+]')
print(f"{'buy at once, no trigger':38s} n{len(E):4d}  {score(E)}"); print(f"{'   control: not cheap':38s} n{len(C):4d}  {score(C)}")
for k, T_ in TR.items():
    o, lag, ri = fire(E, T_); u = np.array(ri); print(f'{k:38s} n{len(o):4d}  {score(o)}  | fires after {int(np.median(lag))} sessions, {u[:, 0].mean() * 100:.0f}% above the low; low then holds 12m {u[:, 1].mean() * 100:.0f}%'); print(f"{'   control: not cheap':38s} n{len(C):4d}  {score(fire(C, T_)[0])}")

print('\n=== 3. does the market turn them? cheap events by universe drawdown at the event, buy at once')
dd = (U / U.cummax() - 1).values
for lab, a_, b_ in (('market within 5% of high', -.05, 1), ('market 5-10% down', -.10, -.05), ('market > 10% down', -1, -.10)): e = [x for x in E if a_ < dd[x[0]] <= b_]; print(f'{lab:28s} n{len(e):4d} {score(e)}')
print('\n=== 4. now: cheap on both; which turn signs are on'); L = Z.index[-1]; now = [t for t in Z.columns if Z.loc[L, t] < -1.5 and ZN.loc[L, t] < -1.5 and M.loc[L, t]]; last = X.ffill(limit=3).iloc[-1]
tb = pd.DataFrame({'z': Z.loc[L, now], 'off_high%': (last / X.iloc[-252:].max() - 1)[now] * 100, 'above_low%': (last / X.iloc[-252:].min() - 1)[now] * 100, 'days_since_low': [len(X) - 1 - int(np.nanargmin(X[t].iloc[-252:].values)) - (len(X) - 252) for t in now], '>50d': (last > s50.iloc[-1])[now], '>200d': (last > s200.iloc[-1])[now], '50d_rising': (s50.iloc[-1] > s50.iloc[-11])[now], 'beats_mkt_3m': (last / X.iloc[-64] > U.iloc[-1] / U.iloc[-64])[now]}); tb['signs'] = tb[['>50d', '>200d', '50d_rising', 'beats_mkt_3m']].sum(axis=1)
print(ix[-1].date()); print(tb.sort_values(['signs', 'z'], ascending=[False, True]).round(1).to_string())
