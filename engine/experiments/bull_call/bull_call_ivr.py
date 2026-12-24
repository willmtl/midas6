"""Does implied vol at entry decide which instrument wins on the swing entries? (user, 2026-12-24)
Same trades as bull_call_swing2 (all names + 3%-day, pullback10). Per trade: shares (swing path), one ~ATM 45d call and the
round-2 spread (PICK), all exited on the swing's own exit, sleeve f 10% marked daily, blended at w10%.
1. buckets by ATM IV / 20d realized vol at entry (cuts = IS terciles);
2. buckets by true IV rank (30d ATM IV vs its prior 252 sessions) on the names with full-year 15:50 chains;
3. the user's hybrid: shares when IV is high (top bucket), a call otherwise;
4. IV cooling (user: "a few days or weeks, or just a general IV drop, and now below the IV rank, test it all"): low IV rank,
   IV down 20% from its 5/10/20/60-session max, IV rank > 2/3 within 5/10/20/60 sessions and now < 1/2, IV drop plus a
   sideways stock (10/20-session range < 10%); on the stock's own IV (full-chain names) and on QQQ's IV (all trades).
   Per condition: the call and the shares on the trades that meet it, and the hybrid (call if met, shares otherwise).
   Many conditions on few trades: read the IS column first, OOS only for the IS winner.
Shortcut: call marks between real quotes are Black-Scholes at the entry IV on the bars close, as in bull_call_swing2.
Usage: PICK="30d ATM +10% swing" QUOTE=15:50 TK=QQQ python -m engine.experiments.bull_call.bull_call_ivr"""
import os
import numpy as np
import pandas as pd
from engine import data, vol
from engine.experiments.bull_call.bull_call_swing2 import (T, V, F, trade, row, show, ivrv, close, calls, spot, last_sess,
                                                           yrs, sess, leg)

PICK = os.environ.get('PICK', '30d ATM +10% swing')


def call(tk, d, dout, dte=45, delta=None):
    """one call held to the swing exit (~ATM, or the strike nearest delta): daily marks per 1 debit, or None"""
    c = calls(tk, d); c = c[(c.bid > 0) & (c.ask > c.bid)]
    S = spot(tk, d) if len(c) else np.nan
    if not np.isfinite(S):
        return None
    ex_ = c.expiration.unique(); e = ex_[np.argmin(np.abs((ex_ - d).days - dte))]; g = c[c.expiration == e]
    if delta is None:
        lo = g.iloc[(g.strike - S).abs().argmin()]
    else:
        dl = vol.bs_delta(S, g.strike.values, yrs(d, e), vol.implied_vol(((g.bid + g.ask) / 2).values, S, g.strike.values, yrs(d, e), 'C'), 'C')
        if np.isnan(dl).all():
            return None
        lo = g.iloc[np.nanargmin(np.abs(dl - delta))]
    iv = float(vol.implied_vol((lo.bid + lo.ask) / 2, S, lo.strike, yrs(d, e), 'C'))
    xd = last_sess(e); stop = min(dout, xd); days = sess[(sess >= d) & (sess <= stop)]
    px = close(tk).reindex(days).ffill()
    if not np.isfinite(iv) or px.isna().all():
        return None
    mk = pd.Series(vol.bs_price(S * px.values / px.iloc[0], lo.strike, np.array([yrs(t, e) for t in days]), iv, 'C'), index=days)
    v = leg(calls(tk, stop).set_index(['expiration', 'strike']), e, lo.strike, 'bid') if stop < xd else max(spot(tk, xd) - lo.strike, 0)
    if not np.isfinite(v):
        return None
    m = mk / lo.ask; m.iloc[0] = 1.; m.iloc[-1] = v / lo.ask
    return m


def shares(r):
    p = np.r_[1., np.array(r.path.split(), float)]; days = sess[sess >= r.d_in][:len(p)]
    return pd.Series(p[:len(days)], index=days)


def book(M, idx):
    """(per-trade frame, daily sleeve) for the trades idx that have marks in M"""
    idx = [i for i in idx if M.get(i) is not None]; P = pd.Series(0., index=sess)
    for i in idx:
        P = P.add(F * M[i].diff().fillna(0), fill_value=0)
    return pd.DataFrame({'d_in': T.d_in[idx], 'r': [M[i].iloc[-1] - 1 for i in idx]}, index=idx), P.reindex(sess).fillna(0)


def conds(s, px):
    """IV-cooling flags per session from a 30d ATM IV series s and the closes px"""
    lo, hi = s.shift(1).rolling(252, 120).min(), s.shift(1).rolling(252, 120).max(); R = ((s - lo) / (hi - lo)).clip(0, 1)
    C = {'IV rank < 1/3': R < 1 / 3}
    for n in (5, 10, 20, 60):
        C[f'IV down 20% from {n}d max'] = s <= .8 * s.rolling(n).max()
        C[f'IV rank was > 2/3 in {n}d, now < 1/2'] = (R.shift(1).rolling(n).max() > 2 / 3) & (R < .5)
    for n in (10, 20):
        rng = (px.rolling(n).max() / px.rolling(n).min() - 1).reindex(s.index, method='ffill')
        C[f'IV down 20% from 20d max + {n}d range < 10%'] = (s <= .8 * s.rolling(20).max()) & (rng < .1)
    return pd.DataFrame(C)[R.notna()]


def atm_iv(tk):
    """30d ATM IV per session from the full-year 15:50 chains (spot from call-put parity at the nearest-ATM strike)"""
    g = pd.concat([data.chain_at(tk, y) for y in range(2020, 2026)])
    g = g[(g.bid > 0) & (g.ask > g.bid)].assign(m=lambda x: (x.bid + x.ask) / 2)
    g = g[(g.expiration - g.date).dt.days.between(20, 45)]
    p = g.pivot_table(index=['date', 'expiration', 'strike'], columns='right', values='m').dropna().reset_index()
    p = p.assign(e30=((p.expiration - p.date).dt.days - 30).abs(), gap=(p.C - p.P).abs())
    p = p.sort_values(['date', 'e30', 'gap']).groupby('date').head(1)
    iv = vol.implied_vol(p.C.values, (p.strike + p.C - p.P).values, p.strike.values, ((p.expiration - p.date).dt.days / 365).values, 'C')
    return pd.Series(iv, index=p.date.values).dropna()


if __name__ == "__main__":
    tr = T.copy(); tr['ir'] = [ivrv(r) for r in tr.itertuples()]
    MS = {r.Index: trade(r.tk, r.d_in, r.d_out, *V[PICK]) for r in tr.itertuples()}
    MC = {r.Index: call(r.tk, r.d_in, r.d_out) for r in tr.itertuples()}
    MH = {r.Index: shares(r) for r in tr.itertuples()}

    def table(title, key):
        print(f"\n{title}")
        rows = []
        for b in ('low', 'mid', 'high'):
            idx = tr.index[key == b]
            rows += [row(f"{b} shares", *book(MH, idx)), row(f"{b} call", *book(MC, idx)), row(f"{b} spread", *book(MS, idx))]
        show(rows)

    isd = tr.d_in < '2024-01-01'; q1, q2 = tr.ir[isd].quantile([1 / 3, 2 / 3])
    tr['b_ir'] = pd.Series(np.select([tr.ir <= q1, tr.ir <= q2], ['low', 'mid'], 'high'), index=tr.index).where(tr.ir.notna())
    table(f"1. by IV / realized vol at entry (IS cuts {q1:.2f} / {q2:.2f}; spread = {PICK})", tr.b_ir)

    full = [t for t in tr.tk.unique() if all(os.path.exists(f'engine/.cache/chain_1550/{t}/{y}.parquet') for y in range(2020, 2026))]   # no full-year fetches
    IVR = {}
    for t in full:
        s = atm_iv(t); lo, hi = s.shift(1).rolling(252, 120).min(), s.shift(1).rolling(252, 120).max()
        IVR[t] = ((s - lo) / (hi - lo)).clip(0, 1)
    tr['ivr'] = [IVR[r.tk].asof(r.d_in) if r.tk in IVR else np.nan for r in tr.itertuples()]
    tr['b_ivr'] = pd.cut(tr.ivr, [-.01, 1 / 3, 2 / 3, 1.01], labels=['low', 'mid', 'high']).astype(object)
    print(f"\nIV rank names with full chains: {full}; trades with IV rank: {tr.ivr.notna().sum()}")
    table("2. by IV rank (fixed thirds)", tr.b_ivr)

    hyb = {i: (MH if tr.b_ir[i] == 'high' or MC[i] is None else MC)[i] for i in tr.index[tr.b_ir.notna()]}
    print("\n3. hybrid: shares when IV / realized vol is in the top IS tercile, a 45d ATM call otherwise")
    show([row('hybrid', *book(hyb, list(hyb))), row('all shares', *book(MH, list(hyb))), row('all calls', *book(MC, list(hyb))),
          row(f'all spread {PICK}', *book(MS, list(hyb)))])

    def cooling(title, C, idx):
        """C: ticker -> flags frame; idx: trades to test"""
        print(f"\n{title}"); rows = []
        fl = pd.DataFrame({i: C[tr.tk[i]][C[tr.tk[i]].index <= tr.d_in[i]].iloc[-1] for i in idx
                           if (C[tr.tk[i]].index <= tr.d_in[i]).any()}).T.astype(bool)
        for k in fl:
            m = fl.index[fl[k]]
            hyb = {i: (MC if fl[k][i] and MC[i] is not None else MH)[i] for i in fl.index}
            rows += [row(f"{k}: call", *book(MC, m)), row(f"{k}: shares", *book(MH, m)), row(f"{k}: hybrid", *book(hyb, fl.index))]
        rows += [row('all shares', *book(MH, fl.index)), row('all calls', *book(MC, fl.index))]
        show(rows)

    # 5. same risk: at f 10% a call carries ~5-10x the stock exposure, so scale each call trade by k = IS daily vol of the
    # all-shares sleeve / IS daily vol of the all-calls sleeve (k fixed on IS), then redo 1 and 3
    ix = list(tr.index[tr.b_ir.notna()]); isx = sess < pd.Timestamp('2024-01-01')
    k = book(MH, ix)[1][isx].std() / book(MC, ix)[1][isx].std()
    MCk = {i: None if m is None else 1 + k * (m - 1) for i, m in MC.items()}
    MC, MC0 = MCk, MC
    table(f"5a. as 1, calls scaled to the shares' risk (k = {k:.2f})", tr.b_ir)
    hyb = {i: (MH if tr.b_ir[i] == 'high' or MC[i] is None else MC)[i] for i in ix}
    print("\n5b. hybrid at the same risk"); show([row('hybrid', *book(hyb, ix)), row('all shares', *book(MH, ix)), row('all calls', *book(MC, ix))])
    MC = MC0
    if os.environ.get('ONLY5'):
        raise SystemExit
    CS = {t: conds(atm_iv(t), close(t)) for t in full}
    cooling("4a. IV cooling on the stock's own IV (full-chain names)", CS, tr.index[tr.tk.isin(full)])
    CQ = conds(atm_iv('QQQ'), close('QQQ'))
    cooling("4b. IV cooling on QQQ's IV (all trades)", {t: CQ for t in tr.tk.unique()}, tr.index)
    tr[['tk', 'd_in', 'd_out', 'r', 'ir', 'ivr', 'b_ir', 'b_ivr']].to_csv('engine/.cache/bull_call_ivr_trades.csv')
