"""Bull call on swing entries, round 2 (user, 2026-12-24: "do it all"). bull_call_swing.py on every swing name, plus the
3%-day trades (swing_entry3.csv), with:
- structures: expiry nearest 30 / 45 / 60 calendar days (chains stop at 60), long leg ATM or 5% ITM, short leg +5% / +10%
  above spot; exits: held to expiry, the swing's own exit (+20% / 21 sessions), take profit when the spread is worth 50% /
  75% of the max profit (width - debit);
- daily marks: the sleeve is marked every session (f x change in spread value / debit), not booked on the exit day;
- the rule is picked on IS (2020-23) blend Sharpe only, then OOS is read once;
- gates on the picked rule: no earnings before expiry, ATM IV / 20d realized vol <= its IS median, QQQ 5d vol <= 35%;
- benchmark: the same trades in shares (swing_entry path, same f, daily);
- placebo: the picked rule on one random session per trade (same name, same hold, >= 15 sessions from any real signal).
Shortcut: between real quote days, legs are marked Black-Scholes at their entry IV on the bars close, and the take-profit
trigger uses that mark (the exit itself is at real bid/ask); exact daily chains would cost ~10x the fetches.
Usage: QUOTE=15:50 TK=QQQ python -m engine.experiments.bull_call.bull_call_swing2"""
import os
os.environ['NAMES'] = 'all'
import numpy as np
import pandas as pd
from engine import data, vol
from engine.experiments.bull_call.bull_call_swing import T, MAP, base, s, vol5, IS, sh, sess, spot, last_sess, calls

T3 = pd.read_csv('engine/.cache/swing_entry3.csv', parse_dates=['d_in', 'd_out'])
T3 = T3[(T3.entry == 'pullback10') & (T3.d_in >= '2020-01-01') & (T3.d_in <= '2025-11-30')].assign(tk=lambda x: x.t.replace(MAP))
T = pd.concat([T, T3]).sort_values('d_in').reset_index(drop=True)
F, W = .1, .1
b = .7 * np.where((vol5 > .35).shift(1).fillna(False), .5, 1.) * base + .3 * s
bl = lambda x: (1 - W) * b + W * x
yrs = lambda a, z: max((z - a).days, 1) / 365
closes = {}


def close(tk):
    if tk not in closes:
        try:
            closes[tk] = data.bars(tk).close.astype(float)
        except Exception as x:
            print(f"  bars {tk}: {str(x)[:60]}"); closes[tk] = pd.Series(dtype=float)
    return closes[tk]


def earn(tk):
    try:
        return pd.to_datetime(data.earnings(tk).report_date)
    except Exception as x:
        print(f"  earnings {tk}: {str(x)[:60]}"); return pd.Series(dtype='datetime64[ns]')


def leg(q, e, k, col):
    try:
        return q.loc[(e, k), col]
    except KeyError:
        return np.nan


def trade(tk, d, dout, dte, lm, otm, ex, by_delta=False):
    """Daily marks (Series over sessions d..exit, value per 1 debit, starting at 1) or None.
    by_delta: lm / otm are the long / short leg's target call deltas (strike nearest), not % from spot."""
    c = calls(tk, d); c = c[(c.bid > 0) & (c.ask > c.bid)]
    S = spot(tk, d) if len(c) else np.nan
    if not np.isfinite(S):
        return None
    ex_ = c.expiration.unique(); e = ex_[np.argmin(np.abs((ex_ - d).days - dte))]; g = c[c.expiration == e]
    if by_delta:
        dl = vol.bs_delta(S, g.strike.values, yrs(d, e), vol.implied_vol(((g.bid + g.ask) / 2).values, S, g.strike.values, yrs(d, e), 'C'), 'C')
        if np.isnan(dl).all():
            return None
        lo, so = g.iloc[np.nanargmin(np.abs(dl - lm))], g.iloc[np.nanargmin(np.abs(dl - otm))]
    else:
        lo, so = g.iloc[(g.strike - S * (1 + lm)).abs().argmin()], g.iloc[(g.strike - S * (1 + otm)).abs().argmin()]
    debit, width = lo.ask - so.bid, so.strike - lo.strike
    if not (0.01 < debit < width):
        return None
    iv = [float(vol.implied_vol((x.bid + x.ask) / 2, S, x.strike, yrs(d, e), 'C')) for x in (lo, so)]
    if not all(np.isfinite(iv)):
        return None
    xd = last_sess(e); days = sess[(sess >= d) & (sess <= xd)]
    px = close(tk).reindex(days).ffill()
    if px.isna().all():
        return None
    St = S * px / px.iloc[0]
    mk = pd.Series([float(vol.bs_price(St[t], lo.strike, yrs(t, e), iv[0], 'C') - vol.bs_price(St[t], so.strike, yrs(t, e), iv[1], 'C'))
                    for t in days], index=days)
    stop = {'swing': dout, 'expiry': xd}.get(ex)
    if ex.startswith('tp'):
        hit = mk[(mk.index > d) & (mk >= debit + int(ex[2:]) / 100 * (width - debit))]   # % of max profit, not of width
        stop = hit.index[0] if len(hit) else xd
    stop = min(stop, xd)
    if stop < xd:
        q = calls(tk, stop).set_index(['expiration', 'strike'])
        v = leg(q, e, lo.strike, 'bid') - leg(q, e, so.strike, 'ask')
    else:
        v = np.clip(spot(tk, xd) - lo.strike, 0, width)
    if not np.isfinite(v):
        return None
    m = mk[mk.index <= stop] / debit; m.iloc[0] = 1.; m.iloc[-1] = v / debit
    return m


def run(trades, variants):
    """per variant: (per-trade returns frame, daily sleeve return series)"""
    out = {}
    for k, v in variants.items():   # v = (dte, lm, otm, ex[, by_delta])
        R, P = [], pd.Series(0., index=sess)
        for r in trades.itertuples():
            m = trade(r.tk, r.d_in, r.d_out, *v)
            if m is not None:
                P = P.add(F * m.diff().fillna(0), fill_value=0)
                R.append((r.Index, r.d_in, m.iloc[-1] - 1))
        out[k] = (pd.DataFrame(R, columns=['i', 'd_in', 'r']).set_index('i'), P.reindex(sess).fillna(0))
    return out


def row(k, d, P):
    oos = d.d_in >= '2024-01-01'; m = bl(P)
    return (k, len(d), d.r.mean(), d.r.median(), (d.r > 0).mean(), d.r.sort_values()[:-5].mean(), d.r[~oos].mean(),
            d.r[oos].mean(), oos.sum(), sh(m), sh(m[IS]), sh(m[~IS]))


def ivrv(r):
    c = close(r.tk); rv = np.log(c[c.index < r.d_in]).diff().tail(20).std() * 252 ** .5
    g = calls(r.tk, r.d_in); g = g[(g.bid > 0) & (g.ask > g.bid)]; S = spot(r.tk, r.d_in)
    if g.empty or not np.isfinite(S):
        return np.nan
    ex_ = g.expiration.unique(); e = ex_[np.argmin(np.abs((ex_ - r.d_in).days - 30))]; g = g[g.expiration == e]
    x = g.iloc[(g.strike - S).abs().argmin()]
    return float(vol.implied_vol((x.bid + x.ask) / 2, S, x.strike, yrs(r.d_in, e), 'C')) / rv


COLS = ['variant', 'n', 'mean', 'med', 'win', 'trim5', 'IS', 'OOS', 'n_oos', 'blend', 'b_IS', 'b_OOS']
show = lambda rows: print(pd.DataFrame(rows, columns=COLS).round(3).to_string(index=False))
V = {f"{dte}d {'ATM' if lm == 0 else 'ITM5'} +{otm:.0%} {ex}": (dte, lm, otm, ex)
     for dte in (30, 45, 60) for lm in (0, -.05) for otm in (.05, .10) for ex in ('expiry', 'swing', 'tp50', 'tp75')}
V = {k: v for k, v in V.items() if os.environ.get('ONLY', '') in k}   # ONLY=tp: rerun a subset
if __name__ == "__main__":
    res = run(T, V)
    print(f"{len(T)} trades ({(T.rule.str.contains('3%')).sum()} 3%-day) on {T.tk.nunique()} names; "
          f"base {sh(b):.2f} (IS {sh(b[IS]):.2f} OOS {sh(b[~IS]):.2f})")
    rows = sorted((row(k, *res[k]) for k in V), key=lambda x: -x[10])
    show(rows)
    pick = rows[0][0]; d, P = res[pick]
    print(f"\nPicked on IS blend Sharpe: {pick}")

    # shares on the same trades, daily from the swing path (close / entry over the held sessions)
    Psh = pd.Series(0., index=sess)
    for r in T.loc[d.index].itertuples():
        p = np.r_[1., np.array(r.path.split(), float)]; days = sess[sess >= r.d_in][:len(p)]
        Psh = Psh.add(pd.Series(F * np.diff(p, prepend=1.)[:len(days)], index=days), fill_value=0)
    Psh = Psh.reindex(sess).fillna(0)
    show([row('shares, same trades', T.loc[d.index].assign(r=T.r)[['d_in', 'r']], Psh), row(pick, d, P)])

    # gates on the picked rule
    tr = T.loc[d.index]; dte, lm, otm, ex = V[pick]
    E = {tk: earn(tk) for tk in tr.tk.unique()}
    noearn = pd.Series([not ((E[r.tk] > r.d_in) & (E[r.tk] <= r.d_in + pd.Timedelta(days=dte))).any() for r in tr.itertuples()], index=tr.index)
    ir = pd.Series([ivrv(r) for r in tr.itertuples()], index=tr.index)
    cut = ir[tr.d_in < '2024-01-01'].median()
    calm = pd.Series(~(vol5.shift(1).reindex(tr.d_in).fillna(0) > .35).values, index=tr.index)
    G = {'no gate': noearn | True, 'no earnings before expiry': noearn, f'IV/RV <= IS median {cut:.2f}': ir <= cut,
         'QQQ 5d vol <= 35%': calm, 'all three': noearn & (ir <= cut) & calm}
    gr = []
    for k, ok in G.items():
        dd = d[ok.reindex(d.index).fillna(False)]
        gr.append(row(k, dd, run(tr.loc[dd.index], {pick: V[pick]})[pick][1]))
    print(f"\nGates on {pick}:"); show(gr)

    # placebo: same names, random sessions, same hold
    rng = np.random.default_rng(0); sig = T.groupby('tk').d_in.apply(list); pl = []
    for r in tr.itertuples():
        hold = max(len(sess[(sess > r.d_in) & (sess <= r.d_out)]), 1)
        ok = sess[(sess >= r.d_in - pd.Timedelta(days=365)) & (sess <= min(r.d_in + pd.Timedelta(days=365), pd.Timestamp('2025-11-30')))]
        ok = [x for x in ok if all(abs((x - y).days) > 21 for y in sig[r.tk])]
        if ok:
            x = ok[rng.integers(len(ok))]; pl.append((r.tk, x, sess[sess > x][hold - 1], 'placebo'))
    pl = pd.DataFrame(pl, columns=['tk', 'd_in', 'd_out', 'rule'])
    pd_, pP = run(pl, {pick: V[pick]})[pick]
    print("\nPlacebo (random sessions):"); show([row('placebo ' + pick, pd_, pP), row(pick, d, P)])
