# Shared by the hedge tests: benchmark = guarded live stack + pullback10 4%-day swing sleeve (no_short_combo.py's gb:
# 'A+3D take 4x, wait' 70% + sleeve 30%, halved after QQQ 5d vol > 40%), daily returns cached in engine/.cache/hedge_base.csv.
# Option chains: read from the cached year files only (never fetches), 15:50 NBBO where cached, else the EOD NBBO.
import glob, os, numpy as np, pandas as pd
import engine.data as D
from engine.vol import implied_vol, bs_delta
def base():
    f = 'engine/.cache/hedge_base.csv'
    if not os.path.exists(f):
        s = open('engine/experiments/swing_wheel/no_short_combo.py').read(); g = {}
        exec(s[:s.index('src = open')], g)
        g['gb'].rename('gb').to_csv(f)
    return pd.read_csv(f, index_col=0, parse_dates=True).gb
rf = lambda idx: (D.fred('DTB3').squeeze().shift() / 100 / 252).reindex(pd.bdate_range('2018-01-01', idx[-1])).ffill().bfill().reindex(idx)
def chains(tk):
    """Every cached year of the ticker's chain: chain_1550 if present, else chain_eod (newest file per year)."""
    for d in ('chain_1550', 'chain_eod'):
        fs = sorted(glob.glob(f'engine/.cache/{d}/{tk}/20[0-9][0-9]*.parquet'))
        if fs:
            by = {}
            for f in fs: by[os.path.basename(f)[:4]] = f   # sorted: the dated 2026_YYYYMMDD copy wins over 2026.parquet
            c = pd.concat([pd.read_parquet(f)[['date', 'expiration', 'strike', 'right', 'bid', 'ask']] for f in by.values()])
            c['date'] = pd.to_datetime(c.date); c['expiration'] = pd.to_datetime(c.expiration)
            return c[(c.bid >= 0) & (c.ask > 0)], d
def shp(r): r = r.dropna(); return r.mean() / r.std() * 252 ** .5 if r.std() > 0 else np.nan
def st(r, f=None):
    """cagr / Sharpe / max dd | IS 2020-23 Sharpe | OOS 2024+ Sharpe | excess-of-bill Sharpe | worst month."""
    e = (1 + r).cumprod(); dd = (e / e.cummax() - 1).min(); y = len(r) / 252
    x = r - (f if f is not None else 0); m = (1 + r).resample('ME').prod() - 1
    return (f"{(e.iloc[-1] ** (1 / y) - 1) * 100:6.2f} / {shp(r):.2f} / {dd * 100:6.2f} | IS {shp(r[:'2023']):.2f} | OOS {shp(r['2024':]):.2f}"
            f" | xs {shp(x):.2f} | worst mo {m.min() * 100:+.2f}")
def put_spread_book(C, S, sess, want):
    """One put spread at a time, held in units n (shares per unit of equity). want(d, s, held) -> None (keep as is),
    0 (close), or (dte_min, k_long_frac, k_short_frac, n_fn) to open/roll where n_fn(debit, netdelta, s) -> units;
    or ('resize', n). Buys at the ask/sells at the bid, marks at mid, closes on the expiration session at the quotes
    (intrinsic from the close if missing). Returns daily P&L (fraction of equity) and the closed-trade list."""
    P = C[C.right == 'P'].set_index(['date', 'expiration', 'strike'])[['bid', 'ask']].sort_index()
    days = P.index.get_level_values(0).unique()
    exps = C.groupby('date').expiration.unique()
    pnl = pd.Series(0.0, sess); held = None; trades = []
    def q(d, e, k):
        try: r = P.loc[(d, e, k)]; return r.bid, r.ask
        except KeyError: return None
    def mark(d, h):
        a, b = q(d, h['e'], h['kl']), q(d, h['e'], h['ks'])
        if a is None or b is None:
            if d >= h['e']: s = S.asof(d); return max(h['kl'] - s, 0) - max(h['ks'] - s, 0), True
            return None, False
        return (a[0] + a[1]) / 2 - (b[0] + b[1]) / 2, True
    def close_val(d, h):
        a, b = q(d, h['e'], h['kl']), q(d, h['e'], h['ks'])
        if a is None or b is None: s = S.asof(d); return max(h['kl'] - s, 0) - max(h['ks'] - s, 0)
        return a[0] - b[1]
    for d in sess:
        if d not in days and held is None: continue
        s = S.asof(d)
        if held is not None:
            m, ok = mark(d, held)
            if ok: pnl[d] += held['n'] * (m - held['m']); held['m'] = m
        w = want(d, s, held)
        if held is not None and (d >= held['e'] or w == 0 or (isinstance(w, tuple) and w[0] != 'resize')):
            v = close_val(d, held); pnl[d] += held['n'] * (v - held['m'])
            trades.append(dict(d0=held['d0'], d1=d, n=held['n'], cost=held['cost'], pnl=held['n'] * v - held['cost'], prem=held['prem']))
            held = None
            if w is None or (isinstance(w, tuple) and w[0] == 'resize'): w = 0   # reopen next session
        if isinstance(w, tuple) and w[0] == 'resize' and held is not None:
            dn = w[1] - held['n']; a, b = q(d, held['e'], held['kl']), q(d, held['e'], held['ks'])
            if a is not None and b is not None and abs(dn) > 0:
                px = (a[1] - b[0]) if dn > 0 else (a[0] - b[1]); pnl[d] += dn * (held['m'] - px)
                held['cost'] += dn * px; held['n'] = w[1]
            continue
        if isinstance(w, tuple) and held is None and d in days:
            dte, fl, fs, nfn = w
            es = sorted(e for e in exps[d] if (e - d).days >= dte)
            if not es: continue
            e = es[0]
            try: ch = P.loc[(d, e)]
            except KeyError: continue
            ch = ch[ch.ask > 0]
            if len(ch) < 2: continue
            kl = ch.index[np.abs(ch.index - s * fl).argmin()]; cs = ch[(ch.index < kl) & (ch.bid > 0)]
            if not len(cs): continue
            ks = cs.index[np.abs(cs.index - s * fs).argmin()]
            debit = ch.ask[kl] - ch.bid[ks]
            if not debit > 0: continue
            T = (e - d).days / 365
            dl = lambda k: float(bs_delta(s, k, T, implied_vol((ch.bid[k] + ch.ask[k]) / 2, s, k, T, 'P'), 'P'))
            nd = abs(dl(kl) - dl(ks)); n = nfn(debit, nd, s)
            if not n > 0 or not np.isfinite(n): continue
            m = (ch.bid[kl] + ch.ask[kl]) / 2 - (ch.bid[ks] + ch.ask[ks]) / 2
            pnl[d] += n * (m - debit)
            held = dict(d0=d, e=e, kl=kl, ks=ks, n=n, m=m, cost=n * debit, prem=n * debit, nd=nd)
    return pnl, pd.DataFrame(trades)
