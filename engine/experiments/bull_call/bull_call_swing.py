"""Bull call on the stack's own entry days (user, 2026-12-24): one spread per pullback10 swing trade (swing_entry.csv,
4% rule, 2020-01 .. 2025-11), opened at the 15:50 quote on d_in. Strikes by moneyness (spot from call-put parity at the
nearest-ATM strike): long ~ATM, short +5% or +10%; expiry nearest 14 or 30 calendar days. Exit at the swing's own d_out
(long bid - short ask) or held to expiry (intrinsic, spot from parity on the last session <= expiry). Only the entry, exit
and expiry days are fetched (data.chain_day), not whole years. Sleeve: f 10% of sleeve equity per trade, booked on the
exit day, blended with the Guarded Stack + Shells base (shells 30%, guard vol>35%) as in bull_call_tune.
Usage: [NAMES=all] QUOTE=15:50 TK=QQQ python -m engine.experiments.bull_call.bull_call_swing"""
import os
import numpy as np
import pandas as pd
from engine import data
from engine.experiments import auditor_scan as A
from engine.experiments.bull_call.bull_call_sleeve import base, sess, q

df = pd.read_csv('engine/.cache/shell_shorts.csv', dtype={'filed': str}); clean = df[(df.entry_px >= 5) & df.short_5.notna()]
s = A.book(clean, 2015, fee=0.20)[0].pct_change().reindex(sess).fillna(0)          # shells, as in bull_call_tune
vol5 = q.pct_change().reindex(sess).fillna(0).rolling(5).std() * 252 ** .5
IS = sess < pd.Timestamp('2024-01-01')
sh = lambda x: x.mean() / x.std() * 252 ** .5

MAP = {'GOOG': 'GOOGL', 'FB_old': 'META'}
TKS = set('AAPL AMZN AVGO GOOGL JPM META NFLX TSLA SBUX MS BAC WFC INTU CRM INTC SCHW GS TGT LRCX GE BA ADBE GM SHOP MMM '
          'CSCO CVS PFE'.split())
T = pd.read_csv('engine/.cache/swing_entry.csv', parse_dates=['d_in', 'd_out'])
T = T[(T.entry == 'pullback10') & T.rule.str.contains('4%') & (T.d_in >= '2020-01-01') & (T.d_in <= '2025-11-30')]
T['tk'] = T.t.replace(MAP); T = (T if os.environ.get('NAMES') == 'all' else T[T.tk.isin(TKS)]).sort_values('d_in')
calls = lambda tk, d: (lambda g: g[g.right == 'C'])(data.chain_day(tk, d, max_dte=int(os.environ.get('MAXDTE', 60))))   # MAXDTE=200: long-dated chains (own cache)


def spot(tk, d):
    g = data.chain_day(tk, d); g = g[(g.bid > 0) & (g.ask > 0)]
    g = g[g.expiration == g.expiration.min()].assign(m=lambda x: (x.bid + x.ask) / 2)
    p = g.pivot_table(index='strike', columns='right', values='m').dropna()
    if p.empty:
        return np.nan
    k = (p.C - p.P).abs().idxmin(); return k + p.C[k] - p.P[k]


def last_sess(d):
    return sess[sess <= d][-1]


def trade(r, dte, otm, ex):
    c = calls(r.tk, r.d_in); c = c[(c.bid > 0) & (c.ask > c.bid)]
    if c.empty:
        return None
    S = spot(r.tk, r.d_in)
    if not np.isfinite(S):
        return None
    e = c.expiration.unique()[np.argmin(np.abs((c.expiration.unique() - r.d_in).days - dte))]
    g = c[c.expiration == e]
    lo, so = g.iloc[(g.strike - S).abs().argmin()], g.iloc[(g.strike - S * (1 + otm)).abs().argmin()]
    debit, width = lo.ask - so.bid, so.strike - lo.strike
    if not (0.01 < debit < width):
        return None
    if ex == 'swing' and r.d_out < e:
        q = calls(r.tk, r.d_out).set_index(['expiration', 'strike'])
        try:
            return r.d_out, (q.loc[(e, lo.strike), 'bid'] - q.loc[(e, so.strike), 'ask']) / debit - 1
        except KeyError:
            return None
    xd = last_sess(e)
    return xd, np.clip(spot(r.tk, xd) - lo.strike, 0, width) / debit - 1


if __name__ == "__main__":
    rows, SL = [], {}
    for dte in (14, 30):
        for otm in (.05, .10):
            for ex in ('swing', 'expiry'):
                out = [(r.d_in, *x) for r in T.itertuples() if (x := trade(r, dte, otm, ex)) is not None and np.isfinite(x[1])]
                k = f"{dte}d +{otm:.0%} {ex}"; d = pd.DataFrame(out, columns=['d_in', 'xd', 'r'])
                oos = d.d_in >= '2024-01-01'
                rows.append((k, len(d), d.r.mean(), d.r.median(), (d.r > 0).mean(), d.r.sort_values()[:-5].mean(),
                             d.r[~oos].mean(), d.r[oos].mean(), oos.sum()))
                # shortcut: trade P&L booked on the exit day, no daily marks; mark daily if a row looks live-worthy
                SL[k] = (.1 * d.groupby('xd').r.sum()).reindex(sess).fillna(0)
    print(f"{len(T)} swing trades on {T.tk.nunique()} tickers with chains (stock r mean {T.r.mean():+.3f})")
    print(pd.DataFrame(rows, columns=['variant', 'n', 'mean', 'med', 'win', 'trim5', 'IS', 'OOS', 'n_oos']).round(3).to_string(index=False))
    SL = pd.DataFrame(SL)
    g = np.where((vol5 > .35).shift(1).fillna(False), .5, 1.); b = .7 * g * base + .3 * s
    print(f"base {sh(b):.2f} (IS {sh(b[IS]):.2f} OOS {sh(b[~IS]):.2f})")
    for k in SL:
        for w in (.1, .2):
            m = (1 - w) * b + w * SL[k]
            print(f"  {k:22s} w{w:.0%}: {sh(m):.2f} (IS {sh(m[IS]):.2f} OOS {sh(m[~IS]):.2f})")
