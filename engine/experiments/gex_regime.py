"""Dealer gamma (GEX) regime on SPY and QQQ: does it predict the next day's move, and does it time short / long vol?
GEX per session = sum over contracts (expiration > session, DTE <= 60) of BS gamma (the close's mid IV) x OI (OCC count at
that session's open) x 100 x S^2 x 1%, calls +, puts - (dealers long calls / short puts, as fetch_option_gex_theta.py),
divided by the 20-day mean dollar volume. Trades at the same session's close: ATM straddle / 0.20d strangle in the
nearest expiration of 1-3 DTE (7 DTE when none), sell at the bid or buy at the ask (MID=1: both at mid; AT=15:50: that NBBO instead of the close's), settled at intrinsic on the expiry
close (TP rows: buy back at 50% of the credit / sell at 2x the cost on the 5-minute quotes up to AT, AT runs only; short also: stop = buy back at the ask when
the combo mid hits 2x the credit, roll at stop = then sell the same strikes in the next week's expiry, roll exp losing = same
roll at AT on the expiry day when the buyback costs more than the credit), P&L in % of spot, non-overlapping within each subset. Columns all | IS <= 2023 | OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/gex_regime.py"""
import dataclasses, os, numpy as np, pandas as pd
from engine import data
from engine.backtest import Backtest, pick
from engine.config import Config

MID = os.environ.get('MID') == '1'
TP_SHORT, TP_LONG = 0.5, 2.0                # take profit: buy back at 50% of the credit / sell at 2x the cost
STOP = 2.0                                  # short stop / defensive roll when the combo mid reaches 2x the credit
AT = os.environ.get('AT')                   # e.g. AT=15:50: fill on that 5-minute NBBO instead of the closing quote


def at(tk, d, r, l):
    """Leg l (picked on the close's surface) with its bid/ask from the AT quote; None when that quote is missing."""
    q = data.chain_5m(tk, d, l.expiration)
    q = q[(q.right == r) & np.isclose(q.strike, l.strike) & (q.timestamp.dt.strftime('%H:%M') == AT) & (q.bid > 0) & (q.ask >= q.bid)]
    if q.empty:
        return None
    l = l.copy(); l['bid'], l['ask'] = q.bid.iloc[0], q.ask.iloc[0]
    return l


def quotes(tk, day, exp, legs):
    """Combo (put + call at legs' strikes, expiration exp) bid / ask summed per 5-minute mark of day, up to AT."""
    q = data.chain_5m(tk, day, exp)
    q = q[q.timestamp.dt.strftime('%H:%M') <= AT]
    q = pd.concat([q[(q.right == r) & np.isclose(q.strike, l.strike)] for r, l in zip('PC', legs)])
    return q[(q.bid > 0) & (q.ask >= q.bid)].groupby('timestamp').filter(lambda g: len(g) == 2).groupby('timestamp')[['bid', 'ask']].sum()


def tp_hit(q, short, level):
    """True when the combo quotes q (mid with MID=1, else ask to buy back / bid to sell) reach level: a resting limit fills there."""
    px = (q.bid + q.ask) / 2 if MID else (q.ask if short else q.bid)
    return bool(((px <= level) if short else (px >= level)).any())


def roll(t, tk, S, sess, ts, legs, rate):
    """Sell the same strikes in the first expiration >= 5 days after legs' at mark ts (mid with MID=1, else bid), held to
    intrinsic at that expiry: its P&L per share, None when the quote or the expiry is outside the data."""
    s = t.surface(ts.normalize(), 'P', rate)
    e = None if s is None else s.expiration[s.expiration >= legs[0].expiration + pd.Timedelta(days=5)].min()
    if e is None or pd.isna(e) or e > sess[-1]:
        return None
    q = quotes(tk, ts.date(), e, legs)
    if ts not in q.index:
        return None
    x = S[sess[np.searchsorted(sess, e, side='right') - 1]]
    return ((q.bid[ts] + q.ask[ts]) / 2 if MID else q.bid[ts]) - max(legs[0].strike - x, 0) - max(x - legs[1].strike, 0)


def gamma(S, K, T, iv):
    d1 = (np.log(S / K) + 0.5 * iv ** 2 * T) / (iv * np.sqrt(T))
    return np.exp(-0.5 * d1 ** 2) / np.sqrt(2 * np.pi) / (S * iv * np.sqrt(T))


def stats(x):
    x = pd.Series(x, dtype=float)
    return f"{len(x):4d} {x.mean():+.3f} t {x.mean() / x.std() * np.sqrt(len(x)) if len(x) > 1 else 0:+.1f} win {(x > 0).mean() * 100:3.0f}%"


def gex_series(bt, tk):
    """GEX / 20d $vol per session (see the docstring), known at that session's close."""
    t = bt.t[tk]; S = t.close; sess = [d for d in bt.sessions if d in S.index]
    oi = pd.concat([data.open_interest(tk, y) for y in range(2020, 2027)], ignore_index=True)
    oi = {d: g for d, g in oi[(oi.expiration > oi.date) & (oi.expiration <= oi.date + pd.Timedelta(days=60))].groupby('date')}
    dvol = (S * t.bars.volume).rolling(20).mean()
    gex = {}
    for d in sess:
        if d not in oi:
            continue
        parts = []
        for r in 'PC':
            s = t.surface(d, r, bt.rate[d])
            if s is None:
                continue
            m = s[s.dte <= 60].merge(oi[d][oi[d].right == r], on=['expiration', 'strike'])
            parts.append((1 if r == 'C' else -1) * (gamma(S[d], m.strike, m['T'], m.iv) * m.open_interest).sum())
        if len(parts) == 2:
            gex[d] = sum(parts) * 100 * S[d] ** 2 * 0.01 / dvol[d]
    g = pd.Series(gex)
    return g


if __name__ == '__main__':
  bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
  for tk in ('SPY', 'QQQ'):
    t = bt.t[tk]; S = t.close; sess = [d for d in bt.sessions if d in S.index]
    g = gex = gex_series(bt, tk)
    ret = np.log(S).diff()
    nxt = pd.DataFrame({'gex': g, 'absret': ret.shift(-1).abs().reindex(g.index) * 100,
                        'rv5': ret.rolling(5).std().shift(-5).reindex(g.index) * np.sqrt(252) * 100})
    print(f"\n=== {tk}: {len(g)} sessions, GEX > 0 on {(g > 0).mean() * 100:.0f}% (GEX / 20d $vol, median {g.median():+.3f})")
    nxt['q'] = pd.qcut(nxt.gex, 5, labels=False) + 1
    print("(a) next-day |ret| % and next-5d RV % by GEX quintile (1 = most negative) and sign:")
    print(nxt.groupby('q')[['absret', 'rv5']].mean().round(2).T.to_string())
    print(nxt.groupby(nxt.gex > 0)[['absret', 'rv5']].mean().round(2).rename(index={True: 'GEX>0', False: 'GEX<0'}).T.to_string())

    rows = []
    for i, d in enumerate(sess):
        if d not in gex or d in t.splits:
            continue
        for delta, name in ((0.50, 'straddle'), (0.20, 'strangle')):
            legs = []
            for r in 'PC':
                s = t.surface(d, r, bt.rate[d])
                short = None if s is None else s[(s.dte >= 1) & (s.dte <= 3)]
                row = pick(short, delta, 1, (delta - 0.1, delta + 0.1), bt.cfg.costs) if short is not None and len(short) else None
                legs.append(row if row is not None else pick(s, delta, 7, (delta - 0.1, delta + 0.1), bt.cfg.costs))
            if any(l is None for l in legs) or legs[0].expiration != legs[1].expiration:
                continue
            if AT:
                legs = [at(tk, d, r, l) for r, l in zip('PC', legs)]
                if any(l is None for l in legs):
                    continue
            k = np.searchsorted(sess, legs[0].expiration, side='right') - 1
            if k <= i or legs[0].expiration > sess[-1]:   # expiry past the data end: no settlement close
                continue
            x = S[sess[k]]; intr = max(legs[0].strike - x, 0) + max(x - legs[1].strike, 0)
            credit = sum((l.bid + l.ask) / 2 if MID else l.bid for l in legs)
            cost = sum((l.bid + l.ask) / 2 if MID else l.ask for l in legs)
            # take profit (AT only): buy back at TP_SHORT x credit / sell at TP_LONG x cost, else held to expiry
            days = [x.date() for x in sess[i + 1:k + 1]]
            q = pd.concat([quotes(tk, x, legs[0].expiration, legs) for x in days]) if AT else pd.DataFrame(columns=['bid', 'ask'], index=pd.DatetimeIndex([]))
            s_tp = credit * (1 - TP_SHORT) if tp_hit(q, True, credit * TP_SHORT) else credit - intr
            l_tp = cost * (TP_LONG - 1) if tp_hit(q, False, cost * TP_LONG) else intr - cost
            # stop / roll when tested: first mark with the combo mid >= STOP x credit, buy back at the ask (stop), then
            # sell the same strikes in the next week's expiry (roll). Roll at expiry: losing at AT on the expiry day.
            # shortcut: rolled trades run past k but the next entry is not delayed, so rolled rows slightly overlap
            hit = q[(q.bid + q.ask) / 2 >= STOP * credit]
            stp = rol = credit - intr
            if len(hit):
                stp = rol = credit - hit.ask.iloc[0]
                rr = roll(t, tk, S, sess, hit.index[0], legs, bt.rate[d])
                rol += rr if rr is not None else 0
            rex = credit - intr
            last = q[q.index.normalize() == sess[k]]
            if len(last) and last.ask.iloc[-1] > credit:
                rr = roll(t, tk, S, sess, last.index[-1], legs, bt.rate[d])
                rex = credit - last.ask.iloc[-1] + rr if rr is not None else rex
            rows.append(dict(kind=name, d=d, k=k, i=i, gex=gex[d], short=(credit - intr) / S[d] * 100,
                             short_tp=s_tp / S[d] * 100, long_tp=l_tp / S[d] * 100,
                             short_stop=stp / S[d] * 100, short_roll2x=rol / S[d] * 100, short_rollexp=rex / S[d] * 100,
                             long=(intr - cost) / S[d] * 100, prem=(credit - intr) / credit * 100))
    r = pd.DataFrame(rows)
    print("(b) per trade, % of spot: n mean t win | IS | OOS ; short P&L in % of the credit; trades/yr x mean = %/yr at 1x notional")
    for kind in ('straddle', 'strangle'):
        for lab, sel, side in (('sell, every day', None, 'short'), ('sell, GEX>0', True, 'short'), ('sell, GEX<0', False, 'short'),
                               ('buy, GEX<0', False, 'long'), ('buy, every day', None, 'long')):
            q = r[r.kind == kind]
            if sel is not None:
                q = q[(q.gex > 0) == sel]
            keep, last = [], -1
            for j, row in q.iterrows():          # non-overlapping: next entry on or after the last expiry
                if row.i >= last:
                    keep.append(j); last = row.k
            q = q.loc[keep]
            yrs = (q.d.max() - q.d.min()).days / 365.25
            exits = ((side, 'hold'), (side + '_tp', 'TP')) + (((side + '_stop', 'stop'), (side + '_roll2x', 'roll at stop'), (side + '_rollexp', 'roll exp losing')) if side == 'short' else ())
            for c, ex in exits:   # same entries; TP / stop exit early, not re-entered sooner
                print(f"  {kind:8s} {lab:16s} {ex:15s} {stats(q[c])} | {stats(q[q.d.dt.year <= 2023][c])} | "
                      f"{stats(q[q.d.dt.year >= 2024][c])} | prem {q.prem.mean():+.1f}% | {len(q) / yrs * q[c].mean():+.1f}%/yr")
  print("\nT-bill:", f"{bt.rate[bt.sessions[0]:].mean() * 100:.2f}%/yr mean over the window")
