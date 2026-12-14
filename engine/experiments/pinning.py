"""Expiry pinning / max pain: does the expiry close land near the max-pain or max-OI strike, and does a butterfly there pay?
Weekly (last session of the week) and monthly (3rd-Friday week) expirations, entered at the Monday or Wednesday close of
expiry week. OI = OCC count at that session's open (known by the close), strikes within +/-10% of spot. Max pain = the
listed strike minimising the option holders' payoff; max OI = strike with the most call + put OI.
(a) Pin test: paired |S_exp - K| / S_entry for K vs the mirror K' = 2 S_entry - K (same distance, other side), in % of
spot; positive diff = the close lands nearer K. (b) Long call butterfly K-h / K / K+h, h ~ 1% and 2% of spot (nearest
listed symmetric wings), bought at the close (ask the wings, bid the body) and at mid, settled at intrinsic, P&L in % of
spot; control = the same fly centred at the mirror strike. Splits inside a trade are skipped. Cached files only
(no ThetaData). Columns all | IS <= 2023 | OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/pinning.py"""
import numpy as np, pandas as pd
from engine import data
from engine.data import ROOT

TICKERS = ('SPY', 'QQQ', 'IWM', 'AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA', 'AVGO', 'AMD')


def cached(kind, tk):
    """Every cached year of chain_eod / open_interest, read from disk (data.* would re-fetch the running year)."""
    out = []
    for y in range(2020, 2027):
        fs = sorted((ROOT / kind / tk).glob(f"{y}_*.parquet")) or sorted((ROOT / kind / tk).glob(f"{y}.parquet"))
        if fs:
            out.append(pd.read_parquet(fs[-1]))
    df = pd.concat(out, ignore_index=True)
    return df.astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]", "strike": float})


def stats(x):
    x = pd.Series(x, dtype=float).dropna()
    if len(x) < 2:
        return f"{len(x):5d}"
    return f"{len(x):5d} {x.mean():+.3f} t {x.mean() / x.std() * np.sqrt(len(x)):+.1f} win {(x > 0).mean() * 100:3.0f}%"


def fly(g, K, h_target, S_exp):
    """Call fly centred at listed strike K with the listed symmetric wing nearest h_target: (quotes P&L, mid P&L) or None."""
    ks = set(g.strike)
    if K not in ks:
        return None
    hs = [abs(k - K) for k in ks if k != K and (2 * K - k) in ks]
    if not hs:
        return None
    h = min(hs, key=lambda x: abs(x - h_target))
    if abs(h - h_target) > 0.5 * h_target:
        return None
    q = g.set_index('strike')
    lo, mid_, hi = q.loc[K - h], q.loc[K], q.loc[K + h]
    pay = max(S_exp - K + h, 0) - 2 * max(S_exp - K, 0) + max(S_exp - K - h, 0)
    m = lambda r: (r.bid + r.ask) / 2
    return pay - (lo.ask + hi.ask - 2 * mid_.bid), pay - (m(lo) + m(hi) - 2 * m(mid_))


rows = []
for tk in TICKERS:
    try:
        oi, ch = cached('open_interest', tk), cached('chain_eod', tk)
    except ValueError:
        print(tk, 'no cache'); continue
    S = data.bars(tk)['close']
    sp = data.splits(tk); splits = pd.to_datetime(sp['execution_date']) if len(sp) else pd.Series([], dtype='datetime64[ns]')
    sess = S.index
    wk = pd.Series(sess, index=sess).groupby(sess.to_period('W')).max()       # last session of each week
    exps = set(wk.values)
    ch = ch[ch.expiration.isin(exps) & ch.date.dt.weekday.isin([0, 2]) & (ch.ask > 0) & (ch.ask >= ch.bid)]
    oi = oi[oi.expiration.isin(exps) & oi.date.dt.weekday.isin([0, 2])]
    chg = {k: g for k, g in ch[ch.right == 'C'].groupby(['date', 'expiration'])}
    for (d, E), g in oi.groupby(['date', 'expiration']):
        if d not in S.index or E not in S.index or (E - d).days > 5 or E <= d:
            continue
        if ((splits > d) & (splits <= E)).any():
            continue
        s0, sE = S[d], S[E]
        g = g[(g.strike - s0).abs() <= 0.10 * s0]
        c = g[g.right == 'C'].groupby('strike').open_interest.sum()
        p = g[g.right == 'P'].groupby('strike').open_interest.sum()
        ks = np.array(sorted(set(c.index) | set(p.index)))
        if len(ks) < 5 or c.sum() + p.sum() <= 0:
            continue
        c, p = c.reindex(ks, fill_value=0).values, p.reindex(ks, fill_value=0).values
        pain = [(c * np.maximum(K - ks, 0)).sum() + (p * np.maximum(ks - K, 0)).sum() for K in ks]
        kmp, koi = ks[int(np.argmin(pain))], ks[int(np.argmax(c + p))]
        monthly = 15 <= E.day <= 21 and E.weekday() in (3, 4)
        r = dict(tk=tk, d=d, E=E, entry='Mon' if d.weekday() == 0 else 'Wed', monthly=monthly,
                 idx=tk in ('SPY', 'QQQ', 'IWM'), oos=d.year >= 2024, away_oi=abs(koi - s0) / s0 * 100)
        for name, K in (('mp', kmp), ('oi', koi)):
            r[f'pin_{name}'] = (abs(sE - (2 * s0 - K)) - abs(sE - K)) / s0 * 100
        q = chg.get((d, E))
        if q is not None:
            mirror = q.strike.iloc[(q.strike - (2 * s0 - koi)).abs().argmin()]
            for w in (1, 2):
                for name, K in (('oi', koi), ('mirror', mirror)):
                    f = fly(q, K, w / 100 * s0, sE)
                    if f:
                        r[f'fly{w}_{name}_q'], r[f'fly{w}_{name}_m'] = f[0] / s0 * 100, f[1] / s0 * 100
        rows.append(r)
    print(tk, sum(1 for x in rows if x['tk'] == tk), 'expiry-entries', flush=True)

r = pd.DataFrame(rows)
r.to_csv('/tmp/pinning.csv', index=False)
near = r.away_oi.between(0.25, 2)                     # max-OI strike off spot but reachable: the case pinning should matter
cols = ['pin_mp', 'pin_oi', 'fly1_oi_q', 'fly1_oi_m', 'fly1_mirror_m', 'fly2_oi_q', 'fly2_oi_m', 'fly2_mirror_m']
for label, m in (('index all', r.idx), ('index monthly', r.idx & r.monthly), ('single all', ~r.idx),
                 ('single monthly', ~r.idx & r.monthly), ('single monthly near', ~r.idx & r.monthly & near),
                 ('single Wed near', ~r.idx & (r.entry == 'Wed') & near), ('index Wed near', r.idx & (r.entry == 'Wed') & near)):
    print(f'\n== {label}')
    for col in cols:
        if col in r:
            s = r[m]
            print(f'  {col:15s} all {stats(s[col])} | IS {stats(s[~s.oos][col])} | OOS {stats(s[s.oos][col])}')
