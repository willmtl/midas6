"""Shares leg as short puts (user 2026-12-26: "we could also sell put on those instead"). Same trades as the main strategy's
shares leg (pullback10, cap 20 open, mix_unlevered.py). Instead of buying shares, sell a cash-secured put on the entry day:
0.50 or 0.30 delta (Black-Scholes from the mid, r = 0), first expiry 21-45 days out. Sold at the bid, bought back at the ask.
Exits: 'swing' = buy back on the shares' exit day (+20% or 21 sessions); 'expiry' = hold to expiry (intrinsic).
Return per $1 of collateral (strike), vs the shares' return on the same trades. Shortcut: EOD quotes on d_in (shares buy at the
open), no 15:50 snapshot for single names; names without a chain in engine/.cache/chain_eod are dropped (coverage printed).
Usage: python -W ignore engine/experiments/swing_wheel/shares_put.py > engine/reports/shares_put.txt"""
src = open('engine/experiments/swing_wheel/mix_unlevered.py').read()
exec(src[:src.index('print(f"\\nrow')])
s2 = open('engine/experiments/swing_wheel/swing_options_l12.py').read()
exec(s2[:s2.index('def trades')])
from math import log, sqrt


def bs_put(S, K, T, v):
    d1 = (log(S / K) + v * v * T / 2) / (v * sqrt(T))
    return K * norm.cdf(-d1 + v * sqrt(T)) - S * norm.cdf(-d1), norm.cdf(d1) - 1


def sell(t, d, S, dl):                                              # put nearest |delta| dl, first expiry 21-45 days
    x = q(t, d)
    if x is None: return None
    x = x[(x.right == 'P') & (x.bid > 0) & ((x.expiration - d).dt.days.between(21, 45))]
    if not len(x): return None
    x = x[x.expiration == x.expiration.min()].copy(); T = (x.expiration.iloc[0] - d).days / 365
    dd = []
    for _, r in x.iterrows():
        m = (r.bid + r.ask) / 2
        try: v = brentq(lambda v: bs_put(S, r.strike, T, v)[0] - m, .01, 5); dd.append(abs(bs_put(S, r.strike, T, v)[1]))
        except Exception: dd.append(np.nan)
    x['dl'] = dd; x = x.dropna(subset=['dl'])
    return None if not len(x) else x.iloc[(x.dl - dl).abs().argsort().iloc[0]]


TK = TT[k].reset_index(drop=True); rows = []
for _, x in TK.iterrows():
    b = bars(x.t)
    if b is None or x.d_in not in b.index or x.d_out not in b.index: continue
    S0, S1 = float(b.close[x.d_in]), float(b.close[x.d_out]); out = {'t': x.t, 'd_in': x.d_in, 'shares': x.r}
    for dl in (.5, .3):
        p = sell(x.t, x.d_in, S0, dl)
        if p is None: continue
        Se = b.close[b.index <= p.expiration].iloc[-1] if p.expiration <= b.index[-1] else np.nan
        out[f'{dl} swing'] = (p.bid - value(x.t, x.d_out, p, 'ask', S1) - 1.3 / 100) / p.strike
        out[f'{dl} expiry'] = (p.bid - max(0, p.strike - Se) - .65 / 100) / p.strike
        out[f'{dl} days'] = (p.expiration - x.d_in).days
    rows.append(out)
R_ = pd.DataFrame(rows)
print(f"shares-leg trades {len(TK)}; with bars {len(R_)}; with a 0.50-delta put {R_['0.5 swing'].notna().sum()}, 0.30 {R_['0.3 swing'].notna().sum()}")
print("\nper trade, same trades (rows with every column): n | mean | median | p10 | p90 | worst | win | sum without best 10 | IS median / OOS median")
Z = R_.dropna(subset=['0.5 swing', '0.3 swing', '0.5 expiry', '0.3 expiry'])
for c in ('shares', '0.5 swing', '0.5 expiry', '0.3 swing', '0.3 expiry'):
    r = Z[c]; i = Z.d_in < '2024'
    print(f"  {c:11s} {len(r)} | {r.mean():+.2%} | {r.median():+.2%} | {r.quantile(.1):+.2%} | {r.quantile(.9):+.2%} | {r.min():+.1%} | {(r > 0).mean():.0%}"
          f" | {r.drop(r.nlargest(10).index).sum():+.1f} of {r.sum():+.1f} | {r[i].median():+.2%} / {r[~i].median():+.2%}")
print(f"\ncalendar days held: shares median {(TK.d_out - TK.d_in).dt.days.median():.0f}; put to expiry median {Z['0.5 days'].median():.0f}")
print("\nby shares outcome (tails split): median of each column")
Z = Z.assign(bucket=pd.qcut(Z.shares, [0, .1, .5, .9, 1], labels=['worst 10%', '10-50%', '50-90%', 'best 10%']))
print(Z.groupby('bucket', observed=True)[['shares', '0.5 swing', '0.5 expiry', '0.3 swing', '0.3 expiry']].median().map(lambda v: f"{v:+.2%}").to_string())
print("\nby year: sum of per-trade returns")
print(Z.groupby(Z.d_in.dt.year)[['shares', '0.5 swing', '0.5 expiry', '0.3 swing', '0.3 expiry']].sum().map(lambda v: f"{v:+.2f}").to_string())
