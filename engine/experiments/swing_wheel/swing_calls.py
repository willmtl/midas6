# Covered calls on the 4% day pullback10 swing trades (+20% / 21 sessions / no stop), then the sleeve in the live stack.
# Calls sold at the EOD bid, bought back at the ask when the trade exits first, cash-settled at expiry (intrinsic), open
# shorts marked at mid. Only trades whose ticker-years have cached chains get an overlay; the rest keep their path.
# shortcut: 1h/4h momentum is proxied by daily closes (no intraday bars cached for these names); fetch 5m bars if a proxy wins.
import os, numpy as np, pandas as pd
import engine.data as D
CAP, COST = 422_594, 0.001
E = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)   # stack_equity_dump.py; no wheel rerun
sess = E.index[E.index >= '2020-03-02']
T = pd.read_csv('engine/.cache/swing_entry.csv', parse_dates=['d_in', 'd_out'])
T = T[T.rule.str.contains('4%') & (T.d_in > sess[1]) & T.d_in.isin(sess) & T.d_out.isin(sess)].sort_values('d_in')
src = open('engine/experiments/swing_wheel/swing_sleeve.py').read()
exec(src[src.index('def sleeve'):src.index('print(')])
src = open('engine/experiments/wheel_swing_switch.py').read()
exec(src[src.index('def st('):src.index('def basket')])
CH = {}
def chain(t, y):
    if (t, y) not in CH:
        f = f'engine/.cache/chain_eod/{t}/{y}.parquet'
        CH[t, y] = pd.read_parquet(f).query("right == 'C'").set_index('date').sort_index() if os.path.exists(f) else None
    return CH[t, y]
def quotes(t, d):
    c = chain(t, d.year)
    return None if c is None or d not in c.index else c.loc[[d]]
def overlay(x, pol):
    """pol(i, s, p) -> (min_days, max_days, strike_mult) or None; returns the per-$1 path with option cash + mark, or None."""
    i0 = sess.get_loc(x.d_in); p = np.array(x.path.split(), float); p[-1] = 1 + x.r; idx = sess[i0:i0 + len(p)]
    if any(chain(x.t, y) is None for y in {d.year for d in idx}): return None
    b = D.bars(x.t, f'{idx[0]:%Y-%m-%d}'); o = b.open.loc[idx[0]]; S = b.close.reindex(idx).values
    cash, pos, out = 0.0, None, []
    for k, d in enumerate(idx):
        if pos is not None and d >= pos[0]:                                     # expiry: settle intrinsic
            cash -= max(0, S[k] - pos[1]) / o; pos = None
        if pos is None and k < len(idx) - 1 and (rule := pol(k, S[k] / o, p)) is not None and (q := quotes(x.t, d)) is not None:
            lo, hi, m = rule; dte = (q.expiration - d).dt.days
            q = q[(dte >= lo) & (dte <= hi) & (q.strike >= S[k] * m) & (q.bid > 0.05)]
            if len(q):
                r = q.sort_values(['expiration', 'strike']).iloc[0]; cash += r.bid / o; pos = (r.expiration, r.strike)
        mark = 0.0
        if pos is not None:
            q = quotes(x.t, d); q = None if q is None else q[(q.expiration == pos[0]) & (q.strike == pos[1])]
            ok = q is not None and len(q) and q.ask.iloc[0] > 0
            px = (q.ask.iloc[0] if k == len(idx) - 1 else (q.bid.iloc[0] + q.ask.iloc[0]) / 2) if ok else max(0, S[k] - pos[1])
            mark = max(px, max(0, S[k] - pos[1])) / o
        out.append(p[k] + cash - mark)
    return np.array(out)
up = lambda s, a: s >= 1 + a
red = lambda k, p: k > 0 and p[k] < p[k - 1]
POL = {
    'T20 call to exit (strike +20% of entry)': lambda k, s, p: (25, 45, 1.20 / s) if k == 0 else None,
    'weekly +3% OTM always':                  lambda k, s, p: (4, 9, 1.03),
    'weekly +5% OTM always':                  lambda k, s, p: (4, 9, 1.05),
    'weekly +8% OTM always':                  lambda k, s, p: (4, 9, 1.08),
    'weekly +5% OTM when up >=3%':            lambda k, s, p: (4, 9, 1.05) if up(s, .03) else None,
    'weekly +3% OTM on red day, up >=3%':     lambda k, s, p: (4, 9, 1.03) if up(s, .03) and red(k, p) else None,
    'weekly +5% OTM on red day, up >=3%':     lambda k, s, p: (4, 9, 1.05) if up(s, .03) and red(k, p) else None,
    '2-day +1% OTM when up >=3% (the MSFT trade)': lambda k, s, p: (1, 4, 1.01) if up(s, .03) else None,
    '2-day +1% OTM on red day, up >=3%':      lambda k, s, p: (1, 4, 1.01) if up(s, .03) and red(k, p) else None,
    'weekly +5% OTM when up >=10%':           lambda k, s, p: (4, 9, 1.05) if up(s, .10) else None,
}
G = T[(T.entry == 'pullback10') & (T.d_in >= sess[0])].copy()
base = {i: overlay(x, lambda k, s, p: None) for i, x in G.iterrows()}
cov = [i for i, v in base.items() if v is not None]
print(f"pullback10 trades 2020-03+: {len(G)}, with chains: {len(cov)}\n")
def tails(r, lbl):
    r = pd.Series(r) * 100; d = G.loc[r.index, 'd_in']
    f = lambda r: f"{len(r):3d} mean {r.mean():5.2f} med {r.median():5.2f} win {(r > 0).mean():4.0%} >=15% {(r >= 15).mean():4.0%} <=-10% {(r <= -10).mean():4.0%} q05 {r.quantile(.05):6.2f} worst {r.min():6.2f}"
    print(f"{lbl:46s} IS {f(r[d < '2024'])} | OOS {f(r[d >= '2024'])}")
tails({i: base[i][-1] - 1 for i in cov}, 'no calls')
x = E['A+3D take 4x, wait'] if 'A+3D take 4x, wait' in E else E[[c for c in E if 'take 4x, wait' in c][0]]
sr = x.dropna().pct_change().fillna(0).reindex(sess).fillna(0)
rows = []
for lbl, pol in POL.items():
    P = {i: overlay(G.loc[i], pol) for i in cov}
    tails({i: v[-1] - 1 for i, v in P.items()}, lbl)
    g = G.copy()
    for i, v in P.items(): g.at[i, 'path'] = ' '.join(f'{a:.5f}' for a in v); g.at[i, 'r'] = v[-1] - 1
    rows.append((lbl, g))
print(f"\n{'stack (A+3D take 4x, wait)':46s} {st(CAP * (1 + sr).cumprod())}")
for w, S in ((.3, 5), (.5, 5)):
    for lbl, g in [('no calls', G)] + rows:
        R, N = sleeve(g, S)
        print(f"{f'+ sleeve w{w:.0%} S{S} {lbl}':66s} {st(CAP * (1 + (1 - w * N) * sr + w * R).cumprod())}")
# ceiling for any overlay on this sleeve: every losing trade flattened to 0 (path held at entry), winners untouched, all 162 trades
g = G.copy(); los = g.r < 0
g.loc[los, 'path'] = [' '.join(['1.00000'] * len(p.split())) for p in g.loc[los, 'path']]; g.loc[los, 'r'] = 0.0
for w, S in ((.3, 5), (.5, 5), (1.0, 5)):
    R, N = sleeve(g, S); print(f"{f'ceiling: losers flattened, w{w:.0%} S{S}':66s} {st(CAP * (1 + (1 - w * N) * sr + w * R).cumprod())}")

# real 1h / 4h momentum slowing (Polygon 5m bars, signal read at the session's last bar, call sold at the close), covered trades
def macd_h(c): m = c.ewm(span=12).mean() - c.ewm(span=26).mean(); return m - m.ewm(span=9).mean()
def rsi(c, n=14): d = c.diff(); return 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / n).mean() / (-d.clip(upper=0)).ewm(alpha=1 / n).mean())
def intraday(x):
    i0 = sess.get_loc(x.d_in); idx = sess[max(0, i0 - 15):i0 + len(x.path.split())]
    b = pd.concat([D.bars_5m(x.t, f'{d:%Y-%m-%d}') for d in idx]).close
    h1 = b.resample('60min', offset='30min').last().dropna(); h4 = b.resample('240min', offset='30min').last().dropna()   # 4h: 9:30-13:30, 13:30-16:00
    m1, m4, r1 = macd_h(h1), macd_h(h4), rsi(h1)
    day = lambda s: s.groupby(s.index.date).last()
    f = pd.DataFrame({'h1_fall': day((m1 > 0) & (m1 < m1.shift()) & (m1.shift() < m1.shift(2))),
                      'h4_fall': day((m4 > 0) & (m4 < m4.shift())),
                      'h1_rsi': day((r1 < 65) & (r1.rolling(7).max() > 70))})
    f.index = pd.to_datetime(f.index); return f.reindex(sess[i0:i0 + len(x.path.split())]).fillna(False).values
SIG = {}
for i in cov:
    try: SIG[i] = intraday(G.loc[i])
    except Exception as e: print('no 5m', G.loc[i, 't'], e)
cur = {}
POL2 = {}
for j, nm in enumerate(('1h MACD fading', '4h MACD fading', '1h RSI off >70')):
    for lbl, rule in (('weekly +5%', (4, 9, 1.05)), ('weekly +3%', (4, 9, 1.03)), ('2-day +1%', (1, 4, 1.01))):
        POL2[f'{lbl} on {nm}, up >=3%'] = (lambda j, rule: lambda k, s, p: rule if up(s, .03) and cur['s'][k, j] else None)(j, rule)
print()
tails({i: base[i][-1] - 1 for i in SIG}, 'no calls (5m covered)')
rows2 = []
for lbl, pol in POL2.items():
    P = {}
    for i in SIG: cur['s'] = SIG[i]; P[i] = overlay(G.loc[i], pol)
    tails({i: v[-1] - 1 for i, v in P.items()}, lbl)
    g = G.copy()
    for i, v in P.items(): g.at[i, 'path'] = ' '.join(f'{a:.5f}' for a in v); g.at[i, 'r'] = v[-1] - 1
    rows2.append((lbl, g))
for w, S in ((.3, 5), (.5, 5)):
    for lbl, g in [('no calls', G)] + rows2:
        R, N = sleeve(g, S); print(f"{f'+ sleeve w{w:.0%} S{S} {lbl}':66s} {st(CAP * (1 + (1 - w * N) * sr + w * R).cumprod())}")
