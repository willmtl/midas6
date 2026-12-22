# Sharpe 4 hunt, part 2 (helpers from long_only_streams.py): blends judged against the T-bill control at the same w,
# since the raw Sharpe formula (no rf) rewards any idle cash. (a) Connors RSI(2) pullback on a broad ETF list,
# (b) post-earnings drift on EPS surprise on the ~320 names with cached EODHD earnings (SURVIVORSHIP: today's names),
# with an all-events control book of the same names, (c) one pre-chosen mix of the long-only streams.
import glob
src = open('engine/experiments/swing_wheel/long_only_streams.py').read()
exec(src[:src.index('# ---- 0.')])
B = {w: (1 - w) * sr + w * rf.reindex(IDX).fillna(0) for w in (.2, .3, .5)}
shp = lambda x: x.mean() / x.std() * 252 ** .5
def rep(name, r, T):
    report(name, r, T); e = r - rf.reindex(IDX).fillna(0)
    print(f"  excess-of-bills Sharpe {shp(e):.2f} (IS {shp(e[:'2023']):.2f}, OOS {shp(e['2024':]):.2f}) | blend Sharpe minus bills-blend: "
          + "  ".join(f"w{w}: {shp((1 - w) * sr + w * r) - shp(B[w]):+.2f} (IS {shp(((1 - w) * sr + w * r)[:'2023']) - shp(B[w][:'2023']):+.2f}, OOS {shp(((1 - w) * sr + w * r)['2024':]) - shp(B[w]['2024':]):+.2f})" for w in B))

# ---- (a) RSI(2) < 10 above SMA200, exit close > SMA5, 1/n per name; broad = 9 sectors + index ETFs + intl
def rsi2(x):
    d = x.diff(); u = d.clip(lower=0).ewm(alpha=.5).mean(); v = (-d).clip(lower=0).ewm(alpha=.5).mean(); return 100 - 100 / (1 + u / v)
def mr(A, R, slot=None):
    tri = (1 + R.fillna(0)).cumprod(); W = pd.DataFrame(0.0, index=R.index, columns=A)
    for a in A:
        x = tri[a].where(R[a].notna()); ent = (rsi2(x) < 10) & (x > x.rolling(200).mean()); ex = x > x.rolling(5).mean(); on = False
        for d in R.index:
            on = (on and not ex[d]) or (not on and ent[d]); W.at[d, a] = float(on)
    W = W.astype(float)
    if slot:  # fixed slot size, scaled down when more than 1/slot names fire at once (never > 100%)
        W = W * slot; W = W.div(W.sum(1).clip(lower=1), axis=0)
    else: W = W / len(A)
    o = run(W, R[A]); return o[0], runs(o[1], R[A])
EQ5 = ['SPY', 'QQQ', 'XLU', 'XLP', 'XLV']
BRD = EQ5 + ['IWM', 'DIA', 'XLK', 'XLF', 'XLI', 'XLB', 'XLY', 'XLE', 'EFA', 'EEM']
R = pd.DataFrame({t: tr(t) for t in BRD})['2019-01-01':]
mr5 = mr(EQ5, R)
rep('RSI2 MR, 5 ETFs, 1/5 each (from part 1)', *mr5)
rep('RSI2 MR, 15 ETFs, 1/15 each', *mr(BRD, R))
rep('RSI2 MR, 15 ETFs, 20% slots (cap 100%)', *mr(BRD, R, .2))
rep('RSI2 MR, 5 ETFs, 33% slots (cap 100%)', *mr(EQ5, R, 1 / 3))

# ---- (b) PEAD on EPS surprise: reaction day = report day (BeforeMarket) else next session; buy that close, hold H sessions
E = []
for f in glob.glob('engine/.cache/earnings/*_eps_202612.parquet'):
    e = pd.read_parquet(f); e['tk'] = f.split('/')[-1].replace('_eps_202612.parquet', ''); E.append(e)
E = pd.concat(E); E['report_date'] = pd.to_datetime(E.report_date); E = E[(E.report_date >= '2019-06-01') & E.surprise_pct.notna()]
P = {}
for tk in E.tk.unique():
    try:
        b = px(tk); b = b[~b.index.duplicated()]
        if len(b) > 300: P[tk] = b.adj_close
    except Exception: pass
P = pd.DataFrame(P)['2019-01-01':]; RP = P.pct_change(fill_method=None); s = P.index
ev = []
for x in E[E.tk.isin(P.columns)].itertuples():
    i = s.searchsorted(x.report_date) + (0 if x.when == 'BeforeMarket' else 1)
    if 1 <= i < len(s) and P[x.tk].iloc[i - 1] > 5: ev.append((x.tk, i, x.surprise_pct, P[x.tk].iloc[i] / P[x.tk].iloc[i - 1] - 1))
ev = pd.DataFrame(ev, columns=['tk', 'i', 'sur', 'gap'])
print(f"\nPEAD: {len(ev)} reactions on {ev.tk.nunique()} names")
spy = tr('SPY').reindex(s).fillna(0)
def pead(m, H, slot=.05):
    W = pd.DataFrame(0.0, index=s, columns=P.columns); out = []
    for x in ev[m].sort_values('i').itertuples():
        a, b = x.i, min(x.i + H, len(s) - 1)
        if W.iloc[a].sum() + slot > 1.0001: continue  # book full: skip
        W.iloc[a:b, W.columns.get_loc(x.tk)] += slot
        rr = RP[x.tk].iloc[a + 1:b + 1]; out.append((s[a], (1 + rr.fillna(0)).prod() - 1 - 2 * COST, (1 + rr.fillna(0)).prod() - (1 + spy.iloc[a + 1:b + 1]).prod()))
    o = run(W, RP); T = pd.DataFrame(out, columns=['d', 'ret', 'ex']).set_index('d')
    print(f"  per-trade excess vs SPY: mean {T.ex.mean():+.2%} median {T.ex.median():+.2%} (IS {T.ex[:'2023'].mean():+.2%}, OOS {T.ex['2024':].mean():+.2%})")
    return o[0], T
for H in (20, 40):
    rep(f'PEAD control: ALL reactions, hold {H}, 5% slots (survivorship baseline)', *pead(ev.sur.notna(), H))
    rep(f'PEAD: surprise >= 5% and reaction up, hold {H}', *pead((ev.sur >= 5) & (ev.gap > 0), H))
    rep(f'PEAD: surprise >= 5% and reaction >= +4%, hold {H}', *pead((ev.sur >= 5) & (ev.gap >= .04), H))
    rep(f'PEAD placebo: surprise <= -5% and reaction down, hold {H}', *pead((ev.sur <= -5) & (ev.gap < 0), H))

# ---- (c) pre-chosen mix of the non-equity / calendar streams + the RSI2 5-ETF stream, equal thirds (daily rebalance)
pos = R.groupby(R.index.to_period('M')).cumcount(ascending=False); pos = pos.where((R.index.to_period('M') != R.index[-1].to_period('M')) | (R.index[-1] == R.index[-1] + pd.offsets.BMonthEnd(0)), 99); RT = pd.DataFrame({'TLT': tr('TLT')}).reindex(R.index)
tlt = run(pd.DataFrame({'TLT': (pos <= 4).astype(float).shift(-1)}, index=R.index), RT)[0]
XA = ['TLT', 'IEF', 'GLD', 'DBC', 'LQD', 'TIP', 'SLV']; RX = pd.DataFrame({t: tr(t) for t in XA})['2019-01-01':]
me = RX.index.to_series().groupby(RX.index.to_period('M')).last().values; tri = (1 + RX.fillna(0)).cumprod()
ivw = (1 / RX.rolling(60).std()).pipe(lambda v: v.div(v.sum(1), axis=0))
xat = run((ivw * (tri > tri.rolling(200).mean())).loc[me], RX)[0]
rep('MIX 1/3 RSI2-5ETF + 1/3 XA trend + 1/3 TLT month-end', (mr5[0] + xat + tlt) / 3, None)
