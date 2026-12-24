# #91 follow-up: the open-interest-reset BTC sleeve as an IBIT call spread sleeve, stress-tested.
# (1) exit fill sensitivity, (2) parameter grid, (3) pre-IBIT proxy (BTC spot, Black-Scholes spreads at Deribit DVOL, no skew,
# IBIT-calibrated bid/ask), (4) tails: per-episode, without top 10% / top 3, IS (proxy 2021-03..2024-10) vs OOS (real IBIT
# 2024-11..), worst, max drawdown. Run from .data/l12. Usage: oi_deep.py [fills|grid|proxy|tails|all]
import os, sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from opts import chains, pick, quote, spread_value, on_or_after, bs
RF, BASE = .045, dict(dte=45, k1=1.0, w=.10, prem=.10)
Y = pd.read_parquet('yf.parquet'); btc = Y['BTC-USD'].Close.dropna()
D = pd.read_parquet('bybit_btc_oi.parquet'); D = D[~D.index.duplicated()]; D.index = pd.to_datetime(D.index).tz_localize(None).normalize()
dvol = pd.read_parquet('dvol_BTC.parquet').dvol; dvol.index = pd.to_datetime(dvol.index).tz_localize(None).normalize()

def oi_signal(thr=.10, lb=30, rng=.05, win=7, hold=20):
    """signals.py rule with the drop threshold / lookback as parameters: OI <= OI lb days ago and >= thr under its lb-day max,
    then within lb days a win-day window inside rng; hold `hold` days from the next day."""
    oi = D.oi.values; mx = D.oi.rolling(lb).max().values; pr = np.zeros(len(D) + hold + 1); armed = -1
    for t in range(lb, len(D)):
        if oi[t] <= oi[t - lb] and oi[t] <= (1 - thr) * mx[t]: armed = t
        w = oi[t - win + 1:t + 1]
        if armed >= 0 and t - armed <= lb and w.max() / w.min() - 1 <= rng and pr[t] == 0:
            pr[t + 1:t + 1 + hold] = 1; armed = -1
    return pd.Series(pr[:len(D)], D.index).reindex(btc.index).fillna(0)

def episodes(pos):
    s = pos.diff().fillna(pos.iloc[0]); st, en = pos.index[s > 0], pos.index[s < 0]
    en = list(en) + [pos.index[-1]] * (len(st) - len(en)); return list(zip(st, en))

def exit_value(val, t, x, ks, S, mode):
    intr = max(0, min(S - ks[0], ks[1] - ks[0])) * 100
    if t >= x: return intr
    q, m = val(t, x, ks, 'sell'), val(t, x, ks, 'mid')
    if q is None: return None
    if mode == 'floor': return max(q, intr)            # base: exercise the long rather than sell below intrinsic
    if mode == 'bid': return max(q, 0)                 # quoted bid, never pay to close
    if mode == 'worst': return q                       # quoted bid even when crossed below zero
    if mode == 'mid': return m
    if mode == 'exlong':                               # exercise the long, buy back the short at its ask (IBIT only)
        a = quote(C, t, 'C', x, ks[1]); return q if a is None else max(q, (S - ks[0] - a[1]) * 100)
    if mode.startswith('intr-'): return max(q, intr - float(mode[5:]) * S * 100, 0)   # exercise floor minus a cost in % of spot
    if mode.startswith('mid-'): return max(m - float(mode[4:]) * S * 100, 0)          # mid minus a cost in % of spot
    raise ValueError(mode)

def leg(pk, val, S, days, d0, d1, dte, k1, w, prem, mode='floor', roll_left=7):
    """sleeve with `prem` of capital in call spreads (k1, k1+w) x spot, ~dte days, roll at 7 days left; rest in bills.
    Returns (return, daily marks at mid) or None."""
    cap, d, marks = 1.0, d0, {}
    while d < d1:
        p = pk(d, S[d], dte, (k1, k1 + w))
        if p is None: return None
        x, ks = p
        if ks[0] >= ks[1]: return None
        cost = val(d, x, ks, 'buy')
        if not cost or cost <= 0: return None
        roll = x - pd.Timedelta(days=roll_left)
        out = on_or_after(days, min(d1, days[days.searchsorted(roll) - 1] if roll_left and roll > d else x)) or days[-1]
        n, cash = prem * cap / cost, (1 - prem) * cap
        lastm = cost
        for t in days[(days > d) & (days < out)]:
            m = val(t, x, ks, 'mid'); lastm = lastm if m is None else m
            marks[t] = cash * (1 + RF * (t - d).days / 365) + n * lastm
        v = exit_value(val, out, x, ks, S[out], mode); j = days.searchsorted(out)
        while v is None and j > days.searchsorted(d) + 1:   # missing quote: step back a session
            j -= 1; out = days[j]; v = exit_value(val, out, x, ks, S[out], mode)
        if v is None: return None
        cap = cash * (1 + RF * (out - d).days / 365) + n * v; marks[out] = cap
        if out <= d: break
        d = out
    return cap - 1, marks

# real IBIT market
C = chains('IBIT'); idays = C.index.get_level_values(0).unique().sort_values(); IS_ = Y['IBIT'].Close.reindex(idays)
real = dict(days=idays, S=IS_, pk=lambda d, s, dte, mny: pick(C, d, 'C', s, dte, mny),
            val=lambda t, x, ks, side: spread_value(C, t, 'C', x, ks, (1, -1), IS_[t], side))

def calib():
    """median relative half-spread (ask - mid) / mid of the base 45 DTE 100/110 IBIT call spread, sampled weekly."""
    r = []
    for d in idays[::5]:
        p = real['pk'](d, IS_[d], 45, (1.0, 1.1))
        if p is None or p[1][0] >= p[1][1]: continue
        a, m = real['val'](d, *p, 'buy'), real['val'](d, *p, 'mid')
        if a and m and m > 0: r.append(a / m - 1)
    return float(np.median(r))

# proxy: BTC spot, continuous strikes, Black-Scholes at DVOL (ATM 30d vol, no skew), bid/ask = mid x (1 -/+ HS)
pdays = btc.index[(btc.index >= dvol.index[0]) & (btc.index <= dvol.index[-1])]; PS = btc.reindex(pdays); V = dvol.reindex(pdays).ffill() / 100
HS = None
def pval(t, x, ks, side):
    T = (x - t).days / 365
    if T <= 0: return max(0, min(PS[t] - ks[0], ks[1] - ks[0])) * 100
    m = (bs(PS[t], ks[0], T, V[t], 'C') - bs(PS[t], ks[1], T, V[t], 'C')) * 100
    return m * (1 + HS) if side == 'buy' else m * (1 - HS) if side == 'sell' else m
proxy = dict(days=pdays, S=PS, pk=lambda d, s, dte, mny: (d + pd.Timedelta(days=dte), [s * k for k in mny]), val=pval)

def run(mk, pos, mode='floor', **kw):
    p = {**BASE, **kw}; days, S = mk['days'], mk['S']; rows = []
    for s, e in episodes(pos[(pos.index >= days[0]) & (pos.index <= days[-1])]):
        d0, d1 = on_or_after(days, s), on_or_after(days, e)
        if d0 is None or d1 is None or d1 <= d0: continue
        r = leg(mk['pk'], mk['val'], S, days, d0, d1, p['dte'], p['k1'], p['w'], p['prem'], mode, p.get('roll_left', 7))
        if r is None: continue
        sh = S.loc[d0:d1] / S[d0]
        rows.append(dict(entry=d0, exit=d1, shares=S[d1] / S[d0] - 1, spread=r[0], marks=r[1], sh_path=sh))
    return pd.DataFrame(rows)

def tails(x):
    s = x.sort_values(); k = max(1, int(round(len(s) * .1)))
    return dict(n=len(s), sum=s.sum(), median=s.median(), worst=s.iloc[0], best=s.iloc[-1], wo_top10=s.iloc[:-k].sum(),
                wo_top3=s.iloc[:-3].sum(), win=(s > 0).mean())

def mdd(R, col):
    """max drawdown of the chained equity: episodes compounded back to back, marked daily inside episodes (flat between)."""
    eq, peak, dd = 1.0, 1.0, 0.0
    for _, r in R.iterrows():
        path = pd.Series(r.marks) if col == 'spread' else r.sh_path
        for v in path.values:
            peak = max(peak, eq * v); dd = min(dd, eq * v / peak - 1)
        eq *= 1 + r[col]; peak = max(peak, eq)
    return dd

def fmt(d): return ' | '.join(f"{k} {v:+.3f}" if isinstance(v, float) else f"{k} {v}" for k, v in d.items())

pos0 = oi_signal()
what = sys.argv[1] if len(sys.argv) > 1 else 'all'
GM = sys.argv[2] if len(sys.argv) > 2 else 'floor'   # exit mode for grid / premium / tails
HS = calib(); print(f"IBIT 45 DTE 100/110 call spread: median (ask - mid) / mid = {HS:.3f} (used as the proxy half-spread)\n")

if what in ('fills', 'all'):
    print("== (1) exit fill sensitivity, real IBIT, base rule ==")
    for mode in ('floor', 'exlong', 'mid', 'intr-0.0025', 'intr-0.005', 'intr-0.0075', 'bid', 'worst', 'intr-0.01', 'intr-0.02', 'intr-0.05', 'mid-0.0025', 'mid-0.005', 'mid-0.01', 'mid-0.015', 'mid-0.02', 'mid-0.03', 'mid-0.05'):
        R = run(real, pos0, mode); t = tails(R.spread)
        print(f"{mode:11s} spread {fmt(t)} | shares sum {R.shares.sum():+.3f} | beats shares {t['sum'] > R.shares.sum()}")
    print()

if what in ('grid', 'all'):
    print(f"== (2) grid, real IBIT 2024-11.. (exit {GM}) and proxy 2021-03..2024-10: spread sum vs shares sum ==")
    G = []
    for thr, lb in itertools.product((.05, .10, .15), (20, 30, 45)):
        pos = oi_signal(thr, lb)
        for dte, k1, w in itertools.product((30, 60, 90), (1.0, 1.05, 1.10), (.05, .10, .20)):
            for name, mk, lim in (('real', real, None), ('proxy', proxy, pd.Timestamp('2024-11-01'))):
                R = run(mk, pos[pos.index < lim] if lim is not None else pos, GM, dte=dte, k1=k1, w=w)
                if not len(R): continue
                ts, tp = tails(R.shares), tails(R.spread)
                G.append(dict(market=name, thr=thr, lb=lb, dte=dte, k1=k1, w=w, n=len(R), shares=ts['sum'], spread=tp['sum'],
                              sh_wo3=ts['wo_top3'], sp_wo3=tp['wo_top3'], sh_worst=ts['worst'], sp_worst=tp['worst']))
    G = pd.DataFrame(G); G.to_csv(f'oi_grid_{GM}.csv', index=False)
    for name, g in G.groupby('market'):
        b, b3 = (g.spread > g.shares), (g.sp_wo3 > g.sh_wo3)
        print(f"{name}: cells {len(g)} | spread beats shares {b.mean():.2f} | beats without top 3 each {b3.mean():.2f} | "
              f"spread worst better {(g.sp_worst > g.sh_worst).mean():.2f} | median cell spread - shares {(g.spread - g.shares).median():+.3f}")
        for c in ('thr', 'lb', 'dte', 'k1', 'w'):
            print(f"   by {c}: " + ', '.join(f"{v}: {x.mean():.2f}" for v, x in b.groupby(g[c])))
    pd.set_option('display.width', 250); pd.set_option('display.max_rows', 500)
    print(G.round(3).to_string(index=False)); print()

if what in ('expiry', 'all'):
    print('== expiry matched to the 20-day hold: hold to expiry (intrinsic), no roll; real IBIT ==')
    for dte in (20, 25, 30):
        for mode in ('mid', 'bid'):
            R = run(real, pos0, mode, dte=dte, roll_left=0); t = tails(R.spread)
            print(f'dte {dte} exit {mode}: spread {fmt(t)} | shares sum {R.shares.sum():+.3f} (n {len(R)}) | max dd {mdd(R, "spread"):+.3f} vs {mdd(R, "shares"):+.3f}')
    print()

if what in ('premium', 'all'):
    print("== premium share of capital (base strikes / DTE), real and proxy ==")
    for prem in (.05, .10, .15, .20, .30):
        a, b = run(real, pos0, GM, prem=prem), run(proxy, pos0[pos0.index < '2024-11-01'], GM, prem=prem)
        print(f"prem {prem:.2f}: real spread {a.spread.sum():+.3f} (worst {a.spread.min():+.3f}) vs shares {a.shares.sum():+.3f} | "
              f"proxy spread {b.spread.sum():+.3f} (worst {b.spread.min():+.3f}) vs BTC {b.shares.sum():+.3f}")
    print()

if what in ('proxy', 'tails', 'all'):
    print("== (3)+(4) base rule: proxy check on the IBIT era, then IS (proxy pre-IBIT) vs OOS (real IBIT) ==")
    A, P = run(real, pos0, GM), run(proxy, pos0, GM)
    m = A.merge(P, on='entry', suffixes=('_real', '_proxy'))
    print(f"same entries {len(m)}: real spread sum {m.spread_real.sum():+.3f} vs proxy {m.spread_proxy.sum():+.3f}; corr {m.spread_real.corr(m.spread_proxy):.2f}")
    for name, R in (('IS proxy 2021-03..2024-10', P[P.entry < '2024-11-01']), ('OOS real IBIT 2024-11..', A),
                    ('proxy 2021-03..2022-12', P[P.entry < '2023-01-01']), ('proxy 2023-01..2024-10', P[(P.entry >= '2023-01-01') & (P.entry < '2024-11-01')])):
        print(f"{name}: episodes {len(R)}")
        print(f"   shares {fmt(tails(R.shares))} | max dd {mdd(R, 'shares'):+.3f}")
        print(f"   spread {fmt(tails(R.spread))} | max dd {mdd(R, 'spread'):+.3f}")
    print("\nper episode (proxy before 2024-11, real after):")
    E = pd.concat([P[P.entry < '2024-11-01'].assign(src='proxy'), A.assign(src='real')])
    print(E[['src', 'entry', 'exit', 'shares', 'spread']].assign(entry=E.entry.dt.date, exit=E.exit.dt.date).round(3).to_string(index=False))
