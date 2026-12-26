"""OVX premium selling: sell a ~0.25-delta, ~30-DTE put on USO (and XLE) only when oil implied vol is rich vs realized.
Rule fixed before the run: each week's last session at 15:50, sell the put whose Black-Scholes delta (IV from mid) is closest to the
target, expiration 21-45 calendar days out (closest to 30); fill at the bid, $0.65 fee, hold to expiry, settle on the unadjusted
close. Return per trade = (bid - fee - intrinsic at expiry) / strike (cash-secured). Gate on prior-close OVX (FRED OVXCLS) and
USO 21-session realized vol (prior close): richness = OVX / realized. Compared with always-sell and OVX level alone.
USO from 2020-06-01 (after the 1:8 reverse split), XLE 15:50 chains 2020-2025. IS = entries <= 2023, OOS = 2024+.
Usage: deck-stack exec backend -- env PYTHONPATH=. timeout 1800 python -W ignore engine/experiments/oil/ovx_puts.py > engine/reports/oil_ovx_puts.txt"""
import numpy as np
import pandas as pd
from engine.experiments.oil._lib import FEE, chains, closes, spot, put_delta, split_factor, stats

ovx = pd.read_csv('engine/.cache/fred/OVXCLS.csv', parse_dates=['observation_date']).set_index('observation_date').OVXCLS
ovx = pd.to_numeric(ovx, errors='coerce').dropna()
uso = closes('USO')
rv = (np.log(uso).diff().rolling(21).std() * 252 ** .5 * 100)


def prior(s, ix):
    """value known at the prior session's close, aligned to ix"""
    return s.shift(1).reindex(s.index.union(ix)).ffill().reindex(ix)


def trades(tk, start, target):
    ch, px = chains(tk), closes(tk)
    days = pd.DatetimeIndex(sorted(d for d in ch if d >= pd.Timestamp(start)))
    wk = pd.Series(days, index=days).groupby(days.to_period('W')).max().values   # each week's last session
    out = []
    for d in pd.DatetimeIndex(wk):
        c = ch[d]; S = spot(c)
        if not S > 0:
            continue
        p = c[(c.right == 'P') & ((c.expiration - d).dt.days.between(21, 45)) & (c.strike < S) & (c.strike > .6 * S) & (c.bid > 0)]
        if not len(p):
            continue
        exp = p.expiration.iloc[((p.expiration - d).dt.days - 30).abs().argmin()]
        p = p[p.expiration == exp]
        T = (exp - d).days / 365
        dl = np.array([put_delta((b + a) / 2, S, k, T) for b, a, k in zip(p.bid, p.ask, p.strike)])
        if np.all(np.isnan(dl)):
            continue
        i = np.nanargmin(np.abs(np.abs(dl) - target)); k, bid = p.strike.iloc[i], p.bid.iloc[i]
        se = px[:exp]
        if exp > px.index[-1] or not len(se):
            continue   # not expired yet
        out.append((d, exp, k, S, bid, (bid - FEE - max(k - se.iloc[-1] * split_factor(tk, d, exp), 0)) / k))
    t = pd.DataFrame(out, columns=['d', 'exp', 'k', 'S', 'bid', 'r']).set_index('d')
    t['ovx'] = prior(ovx, t.index).values
    t['rv'] = prior(rv, t.index).values
    t['rich'] = t.ovx / t.rv
    return t


def block(t, lbl):
    is_ = t.index.year <= 2023
    print(f"\n-- {lbl}: OVX median {t.ovx.median():.1f}, OVX / realized median {t.rich.median():.2f}")
    G = {'always sell': np.ones(len(t), bool),
         'OVX / realized > 1.0': t.rich > 1.0, 'OVX / realized > 1.2': t.rich > 1.2, 'OVX / realized > 1.5': t.rich > 1.5,
         'OVX / realized <= 1.0 (control)': t.rich <= 1.0,
         'OVX > 35': t.ovx > 35, 'OVX > 45': t.ovx > 45, 'OVX <= 35 (control)': t.ovx <= 35,
         'OVX > 35 and OVX / realized > 1.2': (t.ovx > 35) & (t.rich > 1.2)}
    for g, m in G.items():
        m = np.asarray(m, bool)
        for w, mm in (('all', m), ('IS', m & is_), ('OOS', m & ~is_)):
            print(stats(t.r[mm], f"{g} [{w}]", 44))


for tk, start in (('USO', '2020-06-01'), ('XLE', '2020-01-01')):
    for target in (.25, .20, .30):
        t = trades(tk, start, target)
        if target == .25:
            block(t, f"{tk} 0.25-delta 30-DTE put, {t.index[0]:%Y-%m}..{t.index[-1]:%Y-%m}")
            print(f"  worst 5 trades: " + ", ".join(f"{d:%Y-%m-%d} {r:+.1%} (OVX {o:.0f}, rich {q:.2f})" for d, r, o, q in
                                                   t.nsmallest(5, 'r')[['r', 'ovx', 'rich']].itertuples()))
            print("  by year (median, sum): " + ", ".join(f"{y} {g.median():+.2%} {g.sum():+.0%}" for y, g in t.r.groupby(t.index.year)))
        else:
            is_ = t.index.year <= 2023
            print(f"\n-- {tk} {target:.2f}-delta robustness (always sell / OVX / realized > 1.2):")
            for g, m in (('always sell', np.ones(len(t), bool)), ('OVX / realized > 1.2', (t.rich > 1.2).values)):
                for w, mm in (('IS', m & is_), ('OOS', m & ~is_)):
                    print(stats(t.r[mm], f"{g} [{w}]", 44))
