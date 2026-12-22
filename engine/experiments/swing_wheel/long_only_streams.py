# Sharpe 4 hunt: LONG-ONLY (no shorts, no leverage) daily streams with low corr to the live stack, blended (1-w) stack + w stream.
# Weights are set at the close t (signal on close t) and earn t+1's total return; idle cash earns DTB3 like the stack's cash.
# Total return = split-adjusted close change + cash dividend / prior raw close on the ex-date. 5 bp per side on turnover.
# Per-trade split (median vs mean, top-10 share, by year) is on each asset's holding runs / events. IS 2020-03..2023 | OOS 2024+.
import glob, numpy as np, pandas as pd
import engine.data as D
COST = 5e-4
S = pd.read_csv('engine/.cache/stack_equity.csv', index_col=0, parse_dates=True)['A+3D take 4x, wait']
sr = S.pct_change().dropna(); IDX = sr.index
rf = (D.fred('DTB3').squeeze().shift() / 100 / 252).reindex(pd.bdate_range('2018-01-01', IDX[-1])).ffill().bfill()

def px(tk):  # newest cached bars file starting <= 2019 (no refetch); Polygon via D.bars only if none
    f = sorted([p for p in glob.glob(f'engine/.cache/bars/{tk}_*.parquet') if p.split('_')[-2] <= '2019-01-01'], key=lambda p: p.split('_')[-1])
    return pd.read_parquet(f[-1]) if f else D.bars(tk, '2019-01-01')
def tr(tk):  # daily total return
    b = px(tk); b = b[~b.index.duplicated()]
    try:
        dv = D.dividends(tk); dv = dv.groupby(pd.to_datetime(dv.ex_dividend_date)).cash_amount.sum()
    except Exception: dv = pd.Series(dtype=float)
    return b.adj_close.pct_change() + dv.reindex(b.index).fillna(0) / b.close.shift()

def st(r):
    f = lambda r: "%6.2f / %5.2f / %6.2f" % (((1 + r).prod() ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5, ((1 + r).cumprod() / (1 + r).cumprod().cummax().clip(lower=1) - 1).min() * 100)
    return f"{f(r)} | {f(r[:'2023'])} | {f(r['2024':])}"
def run(W, R):  # W target weights at close t (cols = assets), R daily returns -> stream daily returns on IDX
    W = W.reindex(R.index).ffill().fillna(0); h = W.shift().fillna(0)
    r = (h * R.fillna(0)).sum(1) + (1 - h.sum(1)).clip(lower=0) * rf.reindex(R.index).fillna(0) - COST * W.diff().abs().sum(1).fillna(0)
    return r.reindex(IDX).fillna(0), W
def runs(W, R):  # per-asset holding runs -> trade returns net of 2x cost
    out = []
    for c in W:
        h = W[c].shift().fillna(0) > 0; g = (h != h.shift()).cumsum()
        for _, x in R[c][h].groupby(g[h]): out.append((x.index[0], (1 + x).prod() - 1 - 2 * COST))
    return pd.DataFrame(out, columns=['d', 'ret']).set_index('d').sort_index()
def report(name, r, T):
    print(f"\n== {name}\n  standalone              {st(r)}\n  corr w/ stack {r.corr(sr):+.2f} (IS {r[:'2023'].corr(sr[:'2023']):+.2f}, OOS {r['2024':].corr(sr['2024':]):+.2f})")
    for w in (.2, .3, .5): print(f"  blend w={w:.1f}            {st((1 - w) * sr + w * r)}")
    if T is not None and len(T):
        T = T['2020-03-02':]; p = T.ret[T.ret > 0].sum()
        top = T.ret.nlargest(10).sum() / T.ret.sum() if T.ret.sum() > 0 else np.nan
        print(f"  trades {len(T)}: median {T.ret.median():+.2%} mean {T.ret.mean():+.2%} win {(T.ret > 0).mean():.0%} | top-10 share of net profit {top:.0%}"
              f" | IS mean {T.ret[:'2023'].mean():+.2%} med {T.ret[:'2023'].median():+.2%} OOS mean {T.ret['2024':].mean():+.2%} med {T.ret['2024':].median():+.2%}")
        print("  by year (sum of trade ret / stream ret): " + "  ".join(f"{y} {T.ret.loc[str(y):str(y)].sum():+.0%}/{((1 + r.loc[str(y):str(y)]).prod() - 1):+.0%}" for y in range(2020, 2027)))
print(f"stack                     {st(sr)}")

# ---- 0. control: cash at DTB3 (the raw Sharpe formula has no rf, so blending in bills lifts Sharpe by itself)
report('T-bills (control)', rf.reindex(IDX).fillna(0), None)
# ---- 1. cross-asset long-only: bonds / gold / commodities / TIPS / credit, monthly
XA = ['TLT', 'IEF', 'GLD', 'DBC', 'LQD', 'TIP', 'SLV']
R = pd.DataFrame({t: tr(t) for t in XA + ['SPY', 'QQQ', 'USMV', 'SPLV', 'XLU', 'XLP', 'XLV']})['2019-01-01':]
me = R.index.to_series().groupby(R.index.to_period('M')).last().values  # month-end closes
tri = (1 + R.fillna(0)).cumprod(); vol = R.rolling(60).std()
ivw = (1 / vol[XA]).div((1 / vol[XA]).sum(1), axis=0)
report('XA risk parity (inv-vol 60d, monthly)', *[(lambda o: (o[0], runs(o[1], R)))(run(ivw.loc[me], R))][0])
up = tri[XA] > tri[XA].rolling(200).mean()
report('XA trend: inv-vol, only > SMA200, rest T-bills', *[(lambda o: (o[0], runs(o[1], R)))(run((ivw * up).loc[me], R))][0])
mom = tri[XA].pct_change(126); best = mom.rank(1, ascending=False) <= 2
report('XA top-2 6m momentum if > 0', *[(lambda o: (o[0], runs(o[1], R)))(run(((best & (mom > 0)) * .5).loc[me], R))][0])
# vol-targeted RP: scale to 8% ann. vol, capped at 100% invested (no leverage)
cv = (ivw.shift() * R[XA]).sum(1).rolling(60).std() * 252 ** .5
report('XA risk parity vol-target 8% (cap 1x)', *[(lambda o: (o[0], runs(o[1], R)))(run(ivw.mul((.08 / cv).clip(upper=1), axis=0).loc[me], R))][0])
# ---- 2. defensive equity, long-only buy & hold (low-vol ETFs = survivorship-free low-vol basket)
for t in ('USMV', 'SPLV', 'XLU', 'XLP', 'XLV', 'GLD', 'TLT'):
    W = pd.DataFrame({t: 1.0}, index=R.index[:1]); report(f'{t} buy & hold', run(W, R[[t]])[0], None)
# ---- 3. calendar: Treasury month-end (long TLT last 5 sessions), FOMC pre-drift (long SPY close t-1 -> FOMC day close)
pos = R.groupby(R.index.to_period('M')).cumcount(ascending=False)  # 0 = last session of the month
pos = pos.where((R.index.to_period('M') != R.index[-1].to_period('M')) | (R.index[-1] == R.index[-1] + pd.offsets.BMonthEnd(0)), 99)  # data ends mid-month: its month-end is not in the data
W = pd.DataFrame({'TLT': (pos <= 4).astype(float).shift(-1)}, index=R.index)  # earn sessions pos 4..0 (calendar, known ahead)
o = run(W, R[['TLT']]); report('TLT month-end (hold last 5 sessions)', o[0], runs(o[1], R))
fo = pd.to_datetime(pd.read_parquet('engine/.cache/fomc_1999.parquet').date)
fo = fo[~fo.isin(pd.to_datetime(['2020-03-03', '2020-03-15']))]  # unscheduled
fd = R.index[R.index.isin(fo)]
W = pd.DataFrame({'SPY': 0.0}, index=R.index); W.loc[R.index[R.index.get_indexer(fd) - 1], 'SPY'] = 1.0
o = run(W, R[['SPY']]); report('FOMC pre-drift (SPY, 1 session)', o[0], runs(o[1], R))
# ---- 4. RSI(2) mean reversion on non-equity ETFs: buy close if RSI2 < 10 and > SMA200, exit close > SMA5; 1/n slots
def rsi2(x):
    d = x.diff(); u = d.clip(lower=0).ewm(alpha=.5).mean(); v = (-d).clip(lower=0).ewm(alpha=.5).mean(); return 100 - 100 / (1 + u / v)
for name, A in (('RSI2 MR on TLT/IEF/GLD/DBC/LQD/TIP/SLV', XA), ('RSI2 MR on SPY/QQQ/XLU/XLP/XLV (equity, ref)', ['SPY', 'QQQ', 'XLU', 'XLP', 'XLV'])):
    W = pd.DataFrame(0.0, index=R.index, columns=A)
    for a in A:
        x = tri[a]; ent = (rsi2(x) < 10) & (x > x.rolling(200).mean()); ex = x > x.rolling(5).mean(); on = False
        for d in R.index:
            on = (on and not ex[d]) or (not on and ent[d]); W.at[d, a] = 1 / len(A) if on else 0
    o = run(W, R[A]); report(name, o[0], runs(o[1], R))
