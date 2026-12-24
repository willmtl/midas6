"""Ideas 2, 3, 4, 10, 21, 24 (engine/reports/new_ideas_2026-12-24.md). Lean harness, 15:50 quotes, IS 2020-23, OOS 2024+.
  /tmp/run.sh engine/experiments/ideas25/struct2.py"""
import glob, sys; sys.path.insert(0, 'engine/experiments/ideas25')
from _h import *
from feats import load
s, D, px, adj, f = load()
days = sorted(D); fr = fridays(days)
W = weekly_puts(D, px, fr)
out = []
mid = lambda q: q.mid

# ---------- 2 broken-wing put butterfly vs 2/8% put spread, always-on monthly hedge, +3% re-buy, take profit ----------
def hedge(legs, tp_frac):
    """legs: [(moneyness, qty)]; qty>0 long. Daily P&L per share / entry S. Re-buy when S >= 1.03 entry, TP at tp_frac of max payoff."""
    pnl, pos, i = {}, None, 0
    maxpay = None
    for d in days:
        g = D[d]; S = g.S.iloc[0]
        if pos is not None:
            v = 0.0
            for (k, q), last in zip(pos['legs'], pos['last']):
                if d >= pos['exp']:
                    v += q * settle(px, 'P', k, pos['exp'])
                else:
                    x = quote(g, 'P', pos['exp'], k)
                    v += q * (x.mid if x is not None else last)
            pos['last'] = [quote(g, 'P', pos['exp'], k).mid if d < pos['exp'] and quote(g, 'P', pos['exp'], k) is not None else l
                           for (k, q), l in zip(pos['legs'], pos['last'])]
            pnl[d] = (v - pos['v']) / pos['S']; pos['v'] = v
            done = d >= pos['exp'] or S >= 1.03 * pos['S'] or v >= tp_frac * pos['maxpay']
            if done:
                if d < pos['exp']:   # close: pay slippage on each leg
                    pnl[d] -= sum(abs(q) * (SLIP * (quote(g, 'P', pos['exp'], k).ask - quote(g, 'P', pos['exp'], k).bid)
                                            if quote(g, 'P', pos['exp'], k) is not None else 0) + abs(q) * FEE / 100 for k, q in pos['legs']) / pos['S']
                pos = None
        if pos is None:
            exp = nearest_exp(g[g.right == 'P'], 30)
            if exp is None or abs((exp - d).days - 30) > 7:
                continue
            ls, cost, ok = [], 0.0, True
            for m, q in legs:
                x = pick(g, 'P', exp, strike=S * m)
                if x is None: ok = False; break
                ls.append((x.strike, q)); cost += q * (buy_px(x) if q > 0 else sell_px(x)) + abs(q) * FEE / 100
            if not ok: continue
            v0 = sum(q * quote(g, 'P', exp, k).mid for k, q in ls)
            pnl[d] = pnl.get(d, 0.0) - (cost - v0) / S
            mp = max(sum(q * max(k - z, 0) for k, q in ls) for z in np.linspace(0.5 * S, S, 400))
            pos = dict(exp=exp, legs=ls, S=S, v=v0, last=[quote(g, 'P', exp, k).mid for k, q in ls], maxpay=mp, cost=cost)
    return pd.Series(pnl).sort_index()
out.append('== 2 always-on monthly put hedge, daily P&L per share / S (sum = % of spot); +3% re-buy, TP at frac of max payoff')
win = {'2020-02-19..2020-04-30': ('2020-02-19', '2020-04-30'), '2022': ('2022-01-01', '2022-12-31'), '2025-03-25..2025-05-15': ('2025-03-25', '2025-05-15')}
wk = lambda r: r.groupby(r.index.to_period('W-FRI')).sum()
Wp = W.ret.copy(); Wp.index = pd.PeriodIndex(W.exp, freq='W-FRI')
for lbl, legs, tp in (('2/8% put spread 4x-debit-ish TP', [(0.98, 1), (0.92, -1)], 0.53),
                      ('BWB 2%/2x5%/9%', [(0.98, 1), (0.95, -2), (0.91, 1)], 0.53),
                      ('BWB 2%/2x5%/8%', [(0.98, 1), (0.95, -2), (0.92, 1)], 0.53)):
    h = hedge(legs, tp)
    hw = wk(h)
    j = pd.concat([Wp, hw], axis=1, keys=['w', 'h']).dropna()
    comb = j.w + j.h
    out.append(f'  {lbl:34s} total {h.sum()*100:+6.2f}% | IS {h[h.index <= IS_END].sum()*100:+6.2f}% OOS {h[h.index > IS_END].sum()*100:+6.2f}% | '
               + ' '.join(f'{k} {h[a:b].sum()*100:+.2f}%' for k, (a, b) in win.items())
               + f' | corr w/ weekly put {j.w.corr(j.h):+.2f} | put+hedge worst5 wks {comb.nsmallest(5).sum()*100:+.2f}% (put alone {j.w.nsmallest(5).sum()*100:+.2f}%)'
               + f' Shp put+hedge {comb.mean()/comb.std()*52**.5:.2f} (put {j.w.mean()/j.w.std()*52**.5:.2f})')

# ---------- 3 / 4 wheel with assignment: shares + covered call delta grid; deep-ITM call financing ----------
def wheel(cd):
    """Weekly: cash -> sell 0.20-delta put; assigned -> hold shares, sell cd-delta 7-DTE call each Friday until called away.
    Weekly return on the reference notional (strike at the put / share basis). Returns (weekly ret, episodes)."""
    rows, eps, sh, ep = [], [], None, None
    for d in fr:
        g = D.get(d)
        if g is None: continue
        if sh is None:
            exp = nearest_exp(g[g.right == 'P'], 7)
            if exp is None or abs((exp - d).days - 7) > 3: continue
            q = pick(g, 'P', exp, delta=0.20)
            cr = sell_px(q) - FEE / 100; e = px.get(exp, px[:exp].iloc[-1])
            rows.append((d, (cr - max(q.strike - e, 0)) / q.strike))
            if e < q.strike:
                sh = q.strike; ep = dict(start=exp, basis=q.strike, pnl=cr - (q.strike - e), weeks=0, ref=q.strike)
        else:
            exp = nearest_exp(g[g.right == 'C'], 7)
            if exp is None or abs((exp - d).days - 7) > 3: continue
            q = pick(g, 'C', exp, delta=cd); s0 = px.get(d, np.nan); e = px.get(exp, px[:exp].iloc[-1])
            cr = sell_px(q) - FEE / 100
            p = (e - s0) + cr - max(e - q.strike, 0)
            rows.append((d, p / ep['ref'])); ep['pnl'] += p; ep['weeks'] += 1
            if e > q.strike:
                ep['end'] = exp; eps.append(ep); sh = None
    return pd.Series(dict(rows)).sort_index(), pd.DataFrame(eps)
out.append('\n== 4 covered-call delta after assignment (wheel sim: 0.20 put, shares, 7-DTE calls), weekly returns on notional')
for cd in (0.30, 0.50, 0.70):
    r, e = wheel(cd)
    ep = e.pnl / e.ref
    out.append(stats(r, label=f'call delta {cd:.2f}') + f'\n      episodes {len(e)} weeks-in-shares mean {e.weeks.mean():.1f} max {e.weeks.max()} | episode P&L mean {ep.mean()*100:+.2f}% '
               f'med {ep.median()*100:+.2f}% worst3 {", ".join(f"{x*100:+.2f}%" for x in ep.nsmallest(3))} | share of weeks in shares {e.weeks.sum()/len(r):.0%}')

out.append('\n== 3 deep-ITM call (0.85-0.90 delta, ~45 DTE, held 28 days) vs shares, per entry Friday; freed cash at T-bill rate')
rt = rate()
x = []
for d in fr:
    g = D.get(d)
    if g is None: continue
    exp = nearest_exp(g[g.right == 'C'], 45)
    if exp is None or abs((exp - d).days - 45) > 10: continue
    q = pick(g, 'C', exp, delta=0.875)
    d1 = [y for y in days if y >= d + pd.Timedelta(days=28)]
    if not d1: continue
    d1 = d1[0]; q1 = quote(D[d1], 'C', exp, q.strike)
    if q1 is None: continue
    S0, S1 = q.S, D[d1].S.iloc[0]
    cash = (S0 - buy_px(q)) * rt.asof(d) * (d1 - d).days / 365
    callp = sell_px(q1) - buy_px(q) - 2 * FEE / 100 + cash
    # shares: unadjusted S change plus dividends approx from adj/unadj ratio
    div = (adj.asof(d1) / adj.asof(d)) * px.asof(d) - px.asof(d1)
    shp = (S1 - S0) + div
    x.append(dict(d=d, extr=(buy_px(q) - max(S0 - q.strike, 0)) / S0, diff=(callp - shp) / S0, delta=q.delta, ret=(S1 - S0) / S0))
x = pd.DataFrame(x).set_index('d')
for per, m in (('all', x.index == x.index), ('IS', x.index <= IS_END), ('OOS', x.index > IS_END)):
    y = x[m]
    out.append(f'  {per:3s} n {len(y):3d} extrinsic paid {y.extr.mean()*1e4:5.1f}bp | call-minus-shares per 28d mean {y['diff'].mean()*1e4:+6.1f}bp med {y['diff'].median()*1e4:+6.1f} '
               f'| QQQ down >5%: {y["diff"][y.ret < -0.05].mean()*1e4:+.1f}bp (n {(y.ret < -0.05).sum()}) | up >5%: {y["diff"][y.ret > 0.05].mean()*1e4:+.1f}bp')

# ---------- 10 sticky strike vs sticky delta on down days ----------
out.append('\n== 10 sticky-strike vs sticky-delta: ~30 DTE expiry, day-over-day at 15:50')
rows = []
for a, b in zip(days[:-1], days[1:]):
    ga, gb = D[a], D[b]
    Sa, Sb = ga.S.iloc[0], gb.S.iloc[0]
    ex = nearest_exp(ga[ga.right == 'P'], 30)
    if ex is None or ex <= b: continue
    A = ga[(ga.right == 'P') & (ga.expiration == ex)].set_index('strike').iv
    B = gb[(gb.right == 'P') & (gb.expiration == ex)].set_index('strike').iv
    if len(A) < 5 or len(B) < 5: continue
    ka = A.index[np.abs(A.index - Sa).argmin()]; kb = B.index[np.abs(B.index - Sb).argmin()]
    if kb not in A.index or ka not in B.index: continue
    rows.append(dict(d=b, r=Sb / Sa - 1, dK=B[ka] - A[ka], dATM=B[kb] - A[ka], ss=A[kb] - A[ka]))
v = pd.DataFrame(rows).set_index('d')
for lbl, m in (('down <= -2%', v.r <= -0.02), ('down -2..-1%', (v.r > -0.02) & (v.r <= -0.01)), ('flat |r|<0.5%', v.r.abs() < 0.005), ('up >= +1%', v.r >= 0.01)):
    for per, mm in (('IS', v.index <= IS_END), ('OOS', v.index > IS_END)):
        y = v[m & mm]
        beta = (y.dATM * y.ss).sum() / (y.ss ** 2).sum()
        out.append(f'  {lbl:14s} {per:3s} n {len(y):3d} | fixed-strike IV chg mean {y.dK.mean()*100:+.2f}vol med {y.dK.median()*100:+.2f} | ATM IV chg {y.dATM.mean()*100:+.2f} '
                   f'| sticky-strike predicts ATM {y.ss.mean()*100:+.2f} | beta ATM/sticky-strike {beta:.2f} (1 = sticky strike, 0 = sticky delta)')

# ---------- 21 leveraged-ETF close flow proxy: day move to 15:30 vs 15:30->16:00 and 15:50->16:00 ----------
out.append('\n== 21 close flow: QQQ 5m bars; day move prev close->15:30 vs 15:30->close and 15:50->close (flow direction = sign of day move)')
bb = []
for fp in sorted(glob.glob(f'{C}/bars5m/QQQ/*.parquet')):
    b = pd.read_parquet(fp)
    if not isinstance(b.index, pd.DatetimeIndex):
        continue                       # empty or malformed day file
    t = b.index.strftime('%H:%M')
    try:
        bb.append(dict(d=pd.Timestamp(fp[-18:-8]), p1530=b.close[t == '15:25'].iloc[0], p1550=b.close[t == '15:45'].iloc[0], c=b.close[t == '15:55'].iloc[0]))
    except IndexError:
        pass
bb = pd.DataFrame(bb).set_index('d')
bb['pc'] = bb.c.shift(1)
bb = bb[bb.index.to_series().diff().dt.days <= 4].dropna()
bb['rd'] = bb.p1530 / bb.pc - 1
bb['e30'] = np.sign(bb.rd) * (bb.c / bb.p1530 - 1); bb['e50'] = np.sign(bb.rd) * (bb.c / bb.p1550 - 1)
for lo, hi in ((0, .005), (.005, .01), (.01, .02), (.02, 1)):
    for per, mm in (('IS', bb.index <= IS_END), ('OOS', bb.index > IS_END)):
        y = bb[(bb.rd.abs() >= lo) & (bb.rd.abs() < hi) & mm]
        out.append(f'  |move to 15:30| {lo*100:.1f}-{min(hi,9)*100:.1f}% {per:3s} n {len(y):4d} | 15:30->close in flow dir mean {y.e30.mean()*1e4:+5.1f}bp med {y.e30.median()*1e4:+5.1f} hit {(y.e30 > 0).mean():.0%} '
                   f'| 15:50->close mean {y.e50.mean()*1e4:+5.1f}bp med {y.e50.median()*1e4:+5.1f} hit {(y.e50 > 0).mean():.0%}')
out.append(f'  sample {bb.index.min():%Y-%m-%d}..{bb.index.max():%Y-%m-%d}; IS here = through 2023 (2017-2023)')

# ---------- 24 meta-labeling: walk-forward logistic regression skip/take on the weekly put ----------
out.append('\n== 24 meta-labeling: logistic regression on entry features, expanding fit each January (from 2021), skip top-20% loss probability')
tr = (adj / adj.rolling(50).mean() - 1).shift(1)
cols = ['iv7', 'ivp20', 'atm30', 'skew', 'vrp', 'rv20', 'garch', 'iv_garch', 'hmm_hi', 'semi', 'turb_pct', 'ar_shift', 'volvol']
X = f.reindex(W.index)[cols].assign(trend=tr.reindex(W.index).values)
y = (W.ret < 0).astype(float)
def logit(A, t, l2=1.0, it=500):
    w = np.zeros(A.shape[1])
    for _ in range(it):
        p = 1 / (1 + np.exp(-A @ w)); gr = A.T @ (p - t) / len(t) + l2 * np.r_[0, w[1:]] / len(t)
        w -= 0.5 * gr
    return w
pp = pd.Series(np.nan, W.index); thr = pd.Series(np.nan, W.index)
for yr in range(2021, W.index.max().year + 1):
    trn = (W.index.year < yr) & X.notna().all(1).values
    tst = (W.index.year == yr) & X.notna().all(1).values
    mu, sd = X[trn].mean(), X[trn].std()
    A = np.c_[np.ones(trn.sum()), ((X[trn] - mu) / sd).values]
    w = logit(A, y[trn].values)
    ptr = 1 / (1 + np.exp(-A @ w))
    At = np.c_[np.ones(tst.sum()), ((X[tst] - mu) / sd).values]
    pp[tst] = 1 / (1 + np.exp(-At @ w)); thr[tst] = np.quantile(ptr, 0.8)
skip = pp > thr
for per, mm in (('2021-23 (pseudo-OOS)', (W.index.year >= 2021) & (W.index <= IS_END)), ('OOS 2024+', W.index > IS_END)):
    m = mm & pp.notna()
    r = W.ret[m]; sk = skip[m]
    out.append(f'  {per:20s} n {m.sum()} skipped {sk.sum()} | skipped losers {(r[sk] < 0).sum()} winners {(r[sk] >= 0).sum()} (base loss rate {(r < 0).mean():.0%}, in skips {(r[sk] < 0).mean():.0%}) '
               f'| P&L skipped {r[sk].sum()*100:+.2f}% of {r.sum()*100:+.2f}% | worst5 kept {r[~sk].nsmallest(5).sum()*100:+.2f}% vs all {r.nsmallest(5).sum()*100:+.2f}%')
    out.append('    ' + stats(r[~sk].reindex(r.index).fillna(0), label='gated (skip = flat week)') + '\n    ' + stats(r, label='ungated'))
report('struct2', out)
