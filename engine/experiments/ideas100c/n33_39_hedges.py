"""Ideas 33-39 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: hedges bought as overlay columns of the main strategy
(bh.py + the n_overlay.py helpers: main weights w0 + the hedge column at weight 1, no refit; its premium comes out of the stack).
Every hedge also gets a CONTROL row (same capital out of the stack, zero P&L), and its P&L inside the baseline's top-5 drawdowns.
Options: long legs bought at the ask, short legs sold at the bid, marked at mid daily, closed at the bid / ask, settled on the
unadjusted close at expiry, $0.65 a contract a side; Black-Scholes IV / delta (no dividends) at the quote time's spot.
  33 TLT calls: 60-day QQQ/TLT daily-return correlation < -0.3 (prior day): first session of each month buy the 0.25-delta
     ~45-DTE TLT call for 0.2% of equity, sell at the next month's first session (re-buy if the gate is still on).
     chain_eod (16:15 quotes, TLT close as spot; first look, 15:50 fetch only if it pays).
  34 main equity (baseline, prior day) >= 3 / 4 / 5% under its high: buy a 30-DTE 0.15-delta QQQ put for 0.3% of equity
     (chain_1550); sell at the bid when main equity is back at its high (prior day) or hold to expiry; re-buy if still under.
  35 >= 15 of 20 shares-leg slots open (prior day): 14-DTE 0.25 / 0.10 QQQ put spread; contracts = the leg's trailing 60-day
     QQQ beta x its notional (open slots / 20 x main weight) / spot; held to expiry; re-bought while crowded.
  36 Binance perpetual funding (daily) above its trailing 365-day 90th percentile (prior day): 30-DTE 0.25 / 0.10 IBIT put
     spread (chain_1550, IBIT close as spot: shortcut) on the BTC sleeves' notional (main weights x positions); held to
     expiry; re-bought while hot. IBIT options from 2024-11-19 only.
  37 25-delta put skew (IV of the 0.25-delta put minus the 0.50-delta put, ~30-DTE expiry, chain_eod 16:15) under its trailing
     252-day 10th percentile (prior day): buy a 180-DTE 0.05-delta QQQ put (chain_eod dte450, 16:15; no 15:50 quotes past
     60 DTE) for 0.25% of equity, at most one buy every 21 sessions; sold at the bid at 30 DTE left.
  38 nights when >= 2 of the point-in-time top 5 (top100_pit.json) report (after the close that day, or before the open next
     session; missing 'when' = after the close, shortcut): buy the next-session-expiry 0.10-delta QQQ put at 15:50 for 0.05%
     of equity, settled at the next close.
  39 capitulation sleeve entries since IBIT options (2024-11-19): counted only (kill n < 3)."""
import os, json, glob as _gl
_src = open('engine/experiments/ideas100c/n_overlay.py').read()
exec(_src[:_src.index("# ---------------------------------------------------------------- 1\n")])

FEE = .0065
_rr = lambda d: float(P.TB.asof(d)) * 252 if d >= P.TB.index[0] else 0.


def mkchain(df):
    df = df.copy(); df['date'] = pd.to_datetime(df.date).dt.normalize(); df['expiration'] = pd.to_datetime(df.expiration).dt.normalize()
    for c in ('strike', 'bid', 'ask'): df[c] = pd.to_numeric(df[c], errors='coerce').astype(float)
    df = df[(df.bid >= 0) & (df.ask > 0)].drop_duplicates(['date', 'expiration', 'strike', 'right']).reset_index(drop=True)
    df['mid'] = (df.bid + df.ask) / 2
    return dict(df=df, byd=df.groupby('date').indices, byk=df.groupby(['right', 'expiration', 'strike']).indices)


def ivd(right, mid, S, K, T, r):
    """Black-Scholes IV and delta; calls through put-call parity."""
    p = mid if right == 'P' else mid - S + K * np.exp(-r * T)
    v = P.iv(p, S, K, T, r); dl = P.bsp(S, K, T, v, r)[1]
    return v, (dl if right == 'P' else dl + 1)


def gpick(C, d0, delta, right, S0, x=None, dte=None, win=7):
    if d0 not in C['byd']:
        return None
    g = C['df'].iloc[C['byd'][d0]]; g = g[g.right == right]; g = g.assign(dte=(g.expiration - d0).dt.days)
    if x is not None:
        g = g[g.expiration == x]
    else:
        g = g[(g.dte >= dte - win) & (g.dte <= dte + win)]
        if len(g):
            g = g[g.dte == g.dte.iloc[(g.dte - dte).abs().argmin()]]
    otm = (g.strike < S0) if right == 'P' else (g.strike > S0)
    g = g[(g.mid > .01) & (g.bid > 0) & otm & (g.strike > .5 * S0) & (g.strike < 1.5 * S0) & (g.dte > 0)]
    if not len(g):
        return None
    v, dl = ivd(right, g.mid.values, S0, g.strike.values, g.dte.values / 365, np.full(len(g), _rr(d0)))
    ok = (v > .02) & (v < 3.9)
    if not ok.any():
        return None
    g = g[ok].assign(delta=dl[ok])
    return g.loc[(g.delta.abs() - delta).abs().idxmin()].copy().rename(None).to_dict() | {'S0': S0}


def gbook(C, CLx, trades):
    """trades: (d0, d_exit or None, legs [(row, sign)], u = net debit share of equity). Same contracts on every leg.
    Returns (P&L per $1 of equity, activity = u while open, per-trade frame)."""
    pnl, act, R = pd.Series(0., ix), pd.Series(0., ix), []
    for d0, dx, legs, u in trades:
        debit = sum((x['ask'] + FEE) if s > 0 else -(x['bid'] - FEE) for x, s in legs)
        if debit <= 0 or u <= 0:
            continue
        n = u / debit
        exp = min(x['expiration'] for x, _ in legs)
        end = min(dx, exp) if dx is not None else exp
        days = ix[(ix >= d0) & (ix <= end)]
        if not len(days):
            continue
        tot = pd.Series(0., days); v0 = 0.
        for x, s in legs:
            idx = C['byk'].get((x['right'], x['expiration'], x['strike']))
            q = C['df'].iloc[idx].set_index('date').sort_index() if idx is not None else pd.DataFrame(columns=['bid', 'ask', 'mid'])
            mk = q.mid.reindex(days).ffill().fillna(x['mid'])
            last = days[-1]
            if last >= x['expiration']:
                S = float(CLx.asof(last)); fin = max(x['strike'] - S, 0) if x['right'] == 'P' else max(S - x['strike'], 0)
            else:
                qb = q.reindex([last])
                fin = (float(qb.bid.iloc[0]) - FEE if s > 0 else float(qb.ask.iloc[0]) + FEE) if len(qb.dropna()) else float(mk.iloc[-1])
            mk.iloc[-1] = fin
            tot += s * mk.values; v0 += s * ((x['ask'] + FEE) if s > 0 else (x['bid'] - FEE))
        dv = tot.diff(); dv.iloc[0] = tot.iloc[0] - v0
        pnl[days] += n * dv.to_numpy(float); act[days] += u
        R.append((d0, days[-1], legs[0][0]['strike'], legs[0][0]['S0'], legs[0][0]['delta'], debit, n * (tot.iloc[-1] - v0), u))
    return pnl, act, pd.DataFrame(R, columns=['d0', 'd1', 'K', 'S0', 'delta', 'debit', 'pnl', 'u'])


def loop(gate, make, step=None):
    """one position at a time: on the first gate day after the last one ended, make(d) -> (trade or None, d_exit or None)."""
    TR, d = [], ix[0]
    while True:
        on = ix[(ix >= d) & gate.reindex(ix).fillna(False).to_numpy()]
        if not len(on):
            break
        d0 = on[0]; tr = make(d0)
        if tr is None:
            nx = ix[ix > d0]
            if not len(nx): break
            d = nx[0]; continue
        TR.append(tr); end = tr[1] if tr[1] is not None else min(x['expiration'] for x, _ in tr[2])
        end = min(end, min(x['expiration'] for x, _ in tr[2]))
        nx = ix[ix > (end if step is None else max(end, ix[min(ix.get_loc(d0) + step, len(ix) - 1)]))]
        if not len(nx): break
        d = nx[0]
    return TR


DDS = dd_episodes(EB)


def report(lbl, nm, pnl, act, R):
    if not len(R):
        print(f"  {lbl}: no trades"); return None
    print(f"  {lbl}: {len(R)} trades, P&L per trade median {R.pnl.median() * 1e4:+.1f} bp of equity, hit {(R.pnl > 0).mean():.0%}, sum "
          f"{R.pnl.sum() * 100:+.2f}% (IS {R[R.d0.dt.year <= 2023].pnl.sum() * 100:+.2f}, OOS {R[R.d0.dt.year >= 2024].pnl.sum() * 100:+.2f}), "
          f"best {R.pnl.max() * 1e4:+.1f} bp, premium spent {R.u.sum() * 100:.2f}% of equity")
    print("    by year (bp): " + ", ".join(f"{y} {g.pnl.sum() * 1e4:+.1f} ({len(g)})" for y, g in R.groupby(R.d0.dt.year)))
    print("    top-5 baseline drawdowns: " + "; ".join(f"{a:%Y-%m-%d}->{b:%Y-%m-%d} {c:+.1%} hedge {pnl[a:b].sum() * 1e4:+.1f} bp" for a, b, c in DDS))
    e = col_ctl(lbl, nm, pnl, act)
    print(f"    worst 5 weeks: base {' '.join(f'{v:+.1%}' for v in wk_worst(EB))} | with {' '.join(f'{v:+.1%}' for v in wk_worst(e))}")
    return e


QP = mkchain(CH.assign(right='P'))                                   # QQQ puts 15:50 (from n_overlay)

# ---------------------------------------------------------------- 33
print("\n=== 33: TLT calls while 60-day QQQ/TLT correlation < -0.3 ===")
TC = mkchain(P.load('TLT', 'chain_eod')); TCL = P.px('TLT', 'close'); TCL.index = pd.to_datetime(TCL.index)
tr_ = P.px('TLT').pct_change(); tr_.index = pd.to_datetime(tr_.index)
cor = qq.rolling(60).corr(tr_.reindex(ix)).shift(1)
g33 = (cor < -.3)
print(f"  gate on {g33.mean():.0%} of days (IS {g33[IS].mean():.0%}, OOS {g33[~IS].mean():.0%})")
mfirst = pd.Series(ix.to_period('M') != ix.shift(1, freq='D').to_period('M') if False else
                   np.r_[True, ix.month[1:] != ix.month[:-1]], ix)
TR = []
for d0 in ix[mfirst.to_numpy() & g33.fillna(False).to_numpy()]:
    x = gpick(TC, d0, .25, 'C', float(TCL.asof(d0)), dte=45, win=10)
    if x is None: continue
    nxt = ix[(ix > d0) & mfirst.to_numpy()]
    TR.append((d0, nxt[0] if len(nxt) else None, [(x, 1)], .002))
pn, ac, R = gbook(TC, TCL, TR)
report("33 TLT calls, corr < -0.3", 'tlt calls', pn, ac, R)

# ---------------------------------------------------------------- 34
print("\n=== 34: drawdown-triggered 30-DTE 0.15-delta QQQ put (0.3% of equity) ===")
q34 = (1 + EB + bill).cumprod(); ddm = (q34 / q34.cummax() - 1).shift(1).fillna(0)
athx = (ddm >= -1e-9)
for th in (.03, .04, .05):
    def mk34(d0):
        x = gpick(QP, d0, .15, 'P', s1550(d0), dte=30)
        if x is None: return None
        hi = ix[(ix > d0) & athx.to_numpy()]
        return (d0, hi[0] if len(hi) else None, [(x, 1)], .003)
    TR = loop(ddm <= -th, mk34)
    pn, ac, R = gbook(QP, CL, TR)
    report(f"34 drawdown put, {th:.0%} under high", 'dd put', pn, ac, R)

# ---------------------------------------------------------------- 35
print("\n=== 35: shares-leg crowding put spread (>= 15 of 20 slots open) ===")
rs = (O0['shares'] / A0['shares'].where(A0['shares'] > 0))
bt = (rs.rolling(60, min_periods=20).cov(qq) / qq.rolling(60, min_periods=20).var()).shift(1).ffill().fillna(1.)
g35 = (nopen.shift(1) >= 15)
print(f"  crowded on {g35.mean():.1%} of days, {int((g35 & ~g35.shift(1, fill_value=False)).sum())} episodes; leg beta median {bt.median():.2f}")
def mk35(d0):
    a = gpick(QP, d0, .25, 'P', s1550(d0), dte=14)
    if a is None: return None
    b = gpick(QP, d0, .10, 'P', a['S0'], x=a['expiration'])
    if b is None or b['strike'] >= a['strike']: return None
    notional = bt.asof(d0) * nopen.shift(1).asof(d0) / 20 * w0[list(O0.columns).index('shares')]
    n = notional / a['S0']; debit = a['ask'] - b['bid'] + 2 * FEE
    return (d0, None, [(a, 1), (b, -1)], n * debit)
TR = loop(g35, mk35)
pn, ac, R = gbook(QP, CL, TR)
report("35 crowding put spread", 'crowd spread', pn, ac, R)

# ---------------------------------------------------------------- 36
print("\n=== 36: IBIT 30-DTE 0.25 / 0.10 put spread at funding extremes ===")
fu = pd.read_parquet('engine/.cache/onchain_btc/bn_funding.parquet').funding; fu.index = pd.to_datetime(fu.index).normalize()
fu = fu.groupby(level=0).mean()
hot = (fu > fu.rolling(365, min_periods=200).quantile(.9)).reindex(ix.union(fu.index)).ffill().reindex(ix).shift(1).fillna(False).astype(bool)
IP = mkchain(P.load('IBIT', 'chain_1550'))
g36 = hot & (ix >= '2024-11-19')
print(f"  funding hot (prior day) on {hot.mean():.0%} of days; since 2024-11-19: {g36.sum()} days, "
      f"{int((g36 & ~g36.shift(1, fill_value=False)).sum())} episodes")
bcols = ['btc sleeve gated', 'btc sleeve', 'btc capitulation']
BX = sum(A0[c] * w0[list(O0.columns).index(c)] for c in bcols).shift(1).fillna(0)
def mk36(d0):
    if BX.asof(d0) <= 0: return None
    S0 = float(ICL.asof(d0)); a = gpick(IP, d0, .25, 'P', S0, dte=30)
    if a is None: return None
    b = gpick(IP, d0, .10, 'P', S0, x=a['expiration'])
    if b is None or b['strike'] >= a['strike']: return None
    n = BX.asof(d0) / S0
    return (d0, None, [(a, 1), (b, -1)], n * (a['ask'] - b['bid'] + 2 * FEE))
TR = loop(g36, mk36)
pn, ac, R = gbook(IP, ICL, TR)
print(f"  BTC sleeves' notional (main weights) when hot: median {BX[g36 & (BX > 0)].median():.0%}; hedged episodes {len(TR)}")
report("36 IBIT put spread, funding hot", 'ibit spread', pn, ac, R)

# ---------------------------------------------------------------- 37
print("\n=== 37: 180-DTE 0.05-delta QQQ put when 25-delta skew is flattest ===")
_fs = [sorted(f for f in _gl.glob(f'engine/.cache/chain_eod/QQQ/{y}*.parquet') if 'dte' not in f)[-1] for y in range(2020, 2027)]
_fl = sorted(_gl.glob('engine/.cache/chain_eod/QQQ/*_dte450.parquet'))
QE = pd.concat([pd.read_parquet(f) for f in _fs + _fl]); QE = QE[QE.right == 'P']
QEc = mkchain(QE)
CLq = CL
sk = {}
for d0, ii in QEc['byd'].items():
    if d0 < ix[0] - pd.Timedelta(days=400): continue
    g = QEc['df'].iloc[ii]; g = g.assign(dte=(g.expiration - d0).dt.days); g = g[(g.dte >= 20) & (g.dte <= 45)]
    if not len(g): continue
    g = g[g.dte == g.dte.iloc[(g.dte - 30).abs().argmin()]]
    S0 = float(CLq.asof(d0)); g = g[(g.strike > .8 * S0) & (g.strike < 1.05 * S0) & (g.mid > .02)]
    if len(g) < 5: continue
    v, dl = ivd('P', g.mid.values, S0, g.strike.values, g.dte.values / 365, np.full(len(g), _rr(d0)))
    ok = (v > .03) & (v < 2)
    if ok.sum() < 5: continue
    v, dl = v[ok], dl[ok]
    sk[d0] = float(np.interp(-.25, dl, v) - np.interp(-.50, dl, v)) if (np.diff(dl) > 0).all() else \
        float(v[np.abs(dl + .25).argmin()] - v[np.abs(dl + .5).argmin()])
sk = pd.Series(sk).sort_index()
flat = (sk < sk.rolling(252, min_periods=120).quantile(.1)).reindex(ix.union(sk.index)).ffill().reindex(ix).shift(1).fillna(False).astype(bool)
print(f"  skew days {len(sk)}, median {sk.median():.3f}; flattest-decile gate on {flat.mean():.0%} of days, "
      f"{int((flat & ~flat.shift(1, fill_value=False)).sum())} episodes")
TR, last = [], None
for d0 in ix[flat.to_numpy()]:
    if last is not None and ix.get_loc(d0) - ix.get_loc(last) < 21: continue
    x = gpick(QEc, d0, .05, 'P', float(CLq.asof(d0)), dte=180, win=30)
    if x is None: continue
    sell = x['expiration'] - pd.Timedelta(days=30)
    TR.append((d0, ix[ix >= sell][0] if (ix >= sell).any() else None, [(x, 1)], .0025)); last = d0
pn, ac, R = gbook(QEc, CLq, TR)
report("37 180-DTE tail put, flat skew", 'tail put', pn, ac, R)

# ---------------------------------------------------------------- 38
print("\n=== 38: 1-DTE 0.10-delta QQQ put on nights >= 2 of the top 5 report ===")
TOP = json.load(open('engine/.cache/top100_pit.json')); tk_ = pd.Series({pd.Timestamp(k): v[:5] for k, v in TOP.items()}).sort_index()
ER = {}
for t in sorted({t for v in tk_ for t in v}):
    f_ = f'engine/.cache/earnings/{t}.parquet'
    if os.path.exists(f_):
        z = pd.read_parquet(f_); ER[t] = list(zip(pd.to_datetime(z.report_date), z.when.fillna('AfterMarket')))
nights = {}
for i, d in enumerate(ix[:-1]):
    j = tk_.index.searchsorted(d, side='right') - 1
    top = tk_.iloc[j] if j >= 0 else []
    nx = ix[i + 1]; c = 0
    for t in top:
        for rd, w in ER.get(t, []):
            if (rd == d and 'After' in w) or (rd == nx and 'After' not in w): c += 1; break
    if c >= 2: nights[d] = c
print(f"  {len(nights)} nights with >= 2 of the top 5 reporting; missing earnings files: {sorted(set(t for v in tk_ for t in v) - set(ER))}")
TR, miss = [], 0
for d in nights:
    nx = ix[ix > d][0]; x = gpick(QP, d, .10, 'P', s1550(d), x=nx)
    if x is None: miss += 1; continue
    TR.append((d, None, [(x, 1)], .0005))
print(f"  bought {len(TR)}, no next-session expiry / quote on {miss}")
pn, ac, R = gbook(QP, CL, TR)
if len(R):
    R['ret'] = R.pnl / R.u
    print(f"  per night: QQQ next-day move median {np.median([float(CL.asof(r.d1)) / r.S0 - 1 for r in R.itertuples()]):+.2%}; put return median "
          f"{R.ret.median():+.0%}, paid off on {(R.pnl > 0).sum()}; net cost a month {R.pnl.sum() / (len(ix) / 21) * 1e4:+.2f} bp (kill < -1 bp)")
report("38 earnings-night put", 'earn put', pn, ac, R)

# ---------------------------------------------------------------- 39
print("\n=== 39: capitulation sleeve entries since IBIT options (2024-11-19) ===")
pc = B['pos btc capitulation'] > 0; st = pc & ~pc.shift(1, fill_value=False)
print(f"  capitulation entries total {int(st.sum())}: {', '.join(f'{d:%Y-%m-%d}' for d in st[st].index)}; since 2024-11-19: "
      f"{int(st[st.index >= '2024-11-19'].sum())} (kill n < 3 -> blocked)")
