"""Final QQQ wheel P&L split into overnight (prior close -> 09:35) and intraday (09:35 -> close) per session, by the
position held over the night: covered call open, put open, shares with no call. Positions come from the final wheel's
log (a short is held from its fill close until its expiry session's close or the session after a +roll signal). Per
100-share unit, in bp of the prior close: shares leg = QQQ move (09:35 = open of the 09:35 5-minute bar), option leg =
minus the option's mid move. Closing marks = EOD chain mid (intrinsic on the expiry session); the 09:35 mark = the
cached 5-minute NBBO mid (ThetaData chain5m, no fetches) where cached ("quoted"), else Black-Scholes at the 09:35 price
with the prior close's IV ("model": overnight IV changes land in the intraday half). Also: share of the overnight share
rally the open calls gave back, and the model's error on the quoted sessions.
  deck-stack exec backend -- python -m engine.experiments.wheel_overnight_split"""
import dataclasses
import numpy as np
import pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine import vol
from engine.data import ROOT
from engine.experiments.wheel import wheel, rules, earnings_block, quote

bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
e, log = wheel(bt, 'QQQ', rules(bt, 'QQQ')['down+intra'], True, 0.20, dte=7, exp_same=True, cd=0.5, cap=208_627,
               puts=~pd.Series(earnings_block(bt.sessions), sess))[:2]
nxt = lambda d: sess[min(sess.searchsorted(d, 'right'), len(sess) - 1)]
rolls = sorted(pd.Timestamp(l[0]) for l in log if l[1] == 'rolled')
pos = []                                             # (right, strike, expiration, fill session, last session)
for l in log:
    if l[1] in ('sold P', 'sold C'):
        f, x = pd.Timestamp(l[0]), pd.Timestamp(l[4])
        end = sess[min(max(sess.searchsorted(x, 'right') - 1, sess.searchsorted(f) + 1), len(sess) - 1)]
        r = [d for d in rolls if f <= d < end] if l[1] == 'sold P' else []
        pos.append((l[1][-1], l[2], x, f, nxt(r[0]) if r else end))
held = pd.Series(False, sess)
for l in log:
    if l[1] == 'assigned':
        held[pd.Timestamp(l[0]) + pd.Timedelta(days=1):] = True
    elif l[1] == 'called away':
        held[pd.Timestamp(l[0]) + pd.Timedelta(days=1):] = False


def open_px(d):
    f = ROOT / f"bars5m/QQQ/{d:%Y-%m-%d}.parquet"
    o = pd.read_parquet(f).open if f.exists() else pd.Series(dtype=float)
    o = o[o.index.strftime('%H:%M') == '09:35'] if len(o) else o
    return o.iloc[0] if len(o) else np.nan


def open_mid(d, x, k, right):
    f = ROOT / f"chain5m/QQQ/{d:%Y%m%d}_{x:%Y%m%d}.parquet"
    if not f.exists():
        return np.nan
    c = pd.read_parquet(f)
    c = c[(c.strike == k) & (c.right == right) & (c.timestamp.dt.strftime('%H:%M') == '09:35')]
    return ((c.bid + c.ask) / 2).iloc[0] if len(c) else np.nan


t, S = bt.t['QQQ'], bt.t['QQQ'].close
O = {d: open_px(d) for d in sess}
intr = lambda s, k, right: max(k - s, 0) if right == 'P' else max(s - k, 0)


def close_mark(d, x, k, right):
    """(mid, iv) at d's close; intrinsic on/after the expiry session or when no two-sided quote."""
    q = quote(t, bt, d, dict(strike=k, expiration=x, right=right)) if d < x else None
    return (q.bid + q.ask) / 2 if q is not None else intr(S[d], k, right), q.iv if q is not None else np.nan


rows = []
for right, k, x, f, last in pos:
    span = sess[(sess > f) & (sess <= last)]
    for p, d in zip(sess[sess.searchsorted(span[0]) - 1:], span):
        (mp, iv), (md, _), o = close_mark(p, x, k, right), close_mark(d, x, k, right), O[d]
        if np.isnan(o):
            continue
        T = vol.year_frac(pd.Timestamp(d).tz_localize('America/New_York') + pd.Timedelta(hours=9, minutes=35), x)
        model = float(vol.bs_price(o, k, T, iv, right, bt.rate.get(p, 0))) if np.isfinite(iv) and T > 0 else intr(o, k, right)
        mo = open_mid(d, x, k, right)
        src = 'model' if np.isnan(mo) else 'quoted'
        mo = model if np.isnan(mo) else mo
        sh = right == 'C'
        rows.append(dict(d=d, src=src, state='call open' if sh else 'put open', sh_on=(o / S[p] - 1) * sh,
                         sh_in=(S[d] - o) / S[p] * sh, op_on=-(mo - mp) / S[p], op_in=-(md - mo) / S[p],
                         err=(model - mo) / S[p] if src == 'quoted' else np.nan))
busy = {d for *_, f, last in pos for d in sess[(sess > f) & (sess <= last)]}
for p, d in zip(sess[:-1], sess[1:]):
    if held[d] and held[p] and d not in busy and np.isfinite(O[d]):
        rows.append(dict(d=d, src='-', state='shares no call', sh_on=O[d] / S[p] - 1, sh_in=(S[d] - O[d]) / S[p], op_on=0.0, op_in=0.0))
r = pd.DataFrame(rows)
r['net_on'], r['net_in'] = r.sh_on + r.op_on, r.sh_in + r.op_in
tstat = lambda s: s.mean() / s.std() * len(s) ** .5


def table(r):
    out = {}
    for st, g in r.groupby('state'):
        out[st] = {'n': len(g), 'quoted': (g.src == 'quoted').sum()} | {f"{c}": g[c].mean() * 1e4 for c in ('sh_on', 'sh_in', 'op_on', 'op_in', 'net_on', 'net_in')} | {
            't sh_on': tstat(g.sh_on), 't op_on': tstat(g.op_on), 't op_in': tstat(g.op_in), 't net_on': tstat(g.net_on), 't net_in': tstat(g.net_in)}
    return pd.DataFrame(out).T.round(2).to_string()


print('bp per session, all (09:35 mark quoted or modelled):\n' + table(r))
print('\nquoted 09:35 marks only:\n' + table(r[r.src != 'model']))
print(f"\nmodel minus quoted 09:35 mark: mean {r.err.mean() * 1e4:.1f} bp, mean |err| {r.err.abs().mean() * 1e4:.1f} bp (n {r.err.notna().sum()})")
c = r[r.state == 'call open']
up = c[c.sh_on > 0]
print(f"call open: calls gave back {-c.op_on.sum() / c.sh_on.sum():.0%} of the overnight share move (all nights), "
      f"{-up.op_on.sum() / up.sh_on.sum():.0%} on up nights (n {len(up)}); intraday {-c.op_in.sum() / c.sh_in.sum():.0%}")
for h, (a, b) in {'2020-22': ('2020', '2022-12-31'), '2023+': ('2023', '2026-12-31')}.items():
    g = c[(c.d >= a) & (c.d <= b)]
    print(h, f"n {len(g)} sh_on {g.sh_on.mean() * 1e4:.1f} sh_in {g.sh_in.mean() * 1e4:.1f} net_on {g.net_on.mean() * 1e4:.1f} "
          f"net_in {g.net_in.mean() * 1e4:.1f} bp")
