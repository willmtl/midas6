# Options-stream screen for OOS Sharpe 3 (user picked "More options streams", 2026-12-22). QQQ/SPY 15:50 chains
# (engine/.cache/chain_1550), natural fills (buy ask, sell bid), held to expiry, settled at intrinsic vs the 15:50 parity spot
# on expiry day. P&L / spot booked on expiry day; each stream scaled to 10% vol on IS, weight k picked on IS on the
# OOS-2.60 mix (stack_new_streams.py), margin-charged. Bar: lift (S2 - 2.6c)^2/(1-c^2) >= 2.24.
import glob
src = open('engine/experiments/swing_wheel/stack_new_streams.py').read()
exec(src[:src.index('yf = ns')])
VX = D_.fred('VIXCLS').reindex(sess, method='ffill').shift(1)
up = (q > q.rolling(200).mean()).reindex(sess, method='ffill').shift(1).fillna(False)

def load(tk):
    O = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(f'engine/.cache/chain_1550/{tk}/*.parquet')))
    O = O.drop_duplicates(['date', 'expiration', 'right', 'strike'], keep='last'); O = O[(O.bid >= 0) & (O.ask > 0) & ((O.expiration - O.date).dt.days <= 45)]
    C = {d: g.set_index(['expiration', 'right', 'strike']).sort_index() for d, g in O.groupby('date')}
    S = {}
    for d, g in C.items():   # parity spot from the nearest expiry: K + C - P at the strike where C ~ P
        e = g.index.get_level_values(0).min(); x = g.loc[e]
        m = ((x.bid + x.ask) / 2).unstack(0).dropna()
        if len(m) and {'C', 'P'} <= set(m.columns):
            k = (m.C - m.P).abs().idxmin(); S[d] = k + m.C[k] - m.P[k]
    return C, pd.Series(S)

def leg(g, e, r, K):   # nearest listed strike
    x = g.loc[(e, r)]; k = x.index[np.abs(x.index - K).argmin()]; return k, x.loc[k]

def run(C, S, legs, dte, entry_ok):
    """legs: list of (qty, right, moneyness K/S); qty > 0 bought at ask, < 0 sold at bid."""
    out = pd.Series(0., sess); days = sorted(C)
    for d in days:
        if d not in S.index or not entry_ok(d): continue
        g = C[d]; ex = sorted(set(g.index.get_level_values(0)))
        e = min(ex, key=lambda e: abs((e - d).days - dte))
        if (e - d).days < 1 or abs((e - d).days - dte) > max(2, dte / 4) or e not in S.index: continue
        try:
            cost = 0.; ks = []
            for qn, r, m in legs:
                k, x = leg(g, e, r, S[d] * m); ks.append((qn, r, k)); cost += qn * (x.ask if qn > 0 else x.bid)
        except KeyError:
            continue
        ST = S[e]; pay = sum(qn * max(0, (ST - k) if r == 'C' else (k - ST)) for qn, r, k in ks)
        if e in out.index: out[e] += (pay - cost) / S[d]
    return out

daily = lambda d: True
calm = lambda d: d in VX.index and VX[d] < 16
calmup = lambda d: calm(d) and bool(up.get(d, False))
weekly = lambda f: (lambda d: d.weekday() == 0 and f(d))
X = {}
for tk in ('QQQ', 'SPY'):
    C, S = load(tk)
    X[f'{tk} 1DTE short strangle 1%'] = run(C, S, [(-1, 'C', 1.01), (-1, 'P', .99)], 1, daily)
    X[f'{tk} 1DTE iron condor 1/2%'] = run(C, S, [(-1, 'C', 1.01), (1, 'C', 1.02), (-1, 'P', .99), (1, 'P', .98)], 1, daily)
    X[f'{tk} 1DTE long butterfly ATM 1%'] = run(C, S, [(1, 'C', .99), (-2, 'C', 1.0), (1, 'C', 1.01)], 1, daily)
    X[f'{tk} 1DTE short call 1% (calm up)'] = run(C, S, [(-1, 'C', 1.01)], 1, calmup)
    X[f'{tk} weekly short call spread 2/4%'] = run(C, S, [(-1, 'C', 1.02), (1, 'C', 1.04)], 7, weekly(daily))
    X[f'{tk} weekly call ratio 1x2 1/3% (calm up)'] = run(C, S, [(1, 'C', 1.01), (-2, 'C', 1.03)], 7, weekly(calmup))
    X[f'{tk} 30DTE long call ATM weekly (calm up)'] = run(C, S, [(1, 'C', 1.0)], 30, weekly(calmup))
    X[f'{tk} 30DTE long call spread 0/5% weekly (calm up)'] = run(C, S, [(1, 'C', 1.0), (-1, 'C', 1.05)], 30, weekly(calmup))
    X[f'{tk} weekly put ratio 1x2 1/4%'] = run(C, S, [(1, 'P', .99), (-2, 'P', .96)], 7, weekly(daily))
    X[f'{tk} weekly long put 5% (tail)'] = run(C, S, [(1, 'P', .95)], 7, weekly(daily))
rows = []; m2 = sh(mix[OOS])
for n, s in X.items():
    s = s.reindex(sess).fillna(0); v = s[IS].std() * 252 ** .5
    if v == 0: continue
    s = s * .10 / v; c = s[OOS].corr(mix[OOS]); S2 = sh(s[OOS]); d_ = S2 - c * m2; need = d_ * abs(d_) / (1 - c * c)
    k = max((0, .1, .25, .5, 1), key=lambda k: sh((mix + k * s)[IS]))
    o = mix + k * s - k * .1 * mr   # margin ~10% of the stream's notional weight
    rows.append((n, round(sh(s[IS]), 2), round(S2, 2), round(c, 2), round(need, 2), k, round(sh(o[P]), 2), round(sh(o[OOS]), 2), round(sh(o[sess.year == 2024]), 2)))
R = pd.DataFrame(rows, columns="stream IS OOS corr_OOS lift(>=2.24) k_IS mix_all mix_OOS mix_2024".split()).sort_values("lift(>=2.24)", ascending=False)
print(f"mix: all {fmt(mix[P])}  OOS {fmt(mix[OOS])}"); print(R.to_string(index=False))
