"""Event IV spike, then crush: buy back the held put and roll (any event, found from the IV series alone).
IV = the ~0.50-delta 7-DTE QQQ put's EOD IV (as wheel_iv.py). Spike = yesterday's IV >= s x its prior 20-session median;
crush = today's IV <= (1 - k) x yesterday's. On crush days the open put, if in profit and the new expiry is later, is
bought back and a fresh 0.20-delta 7-DTE put sold at the same close (sig_same) or the next one.
Part 2 (intraday): sessions after a spike close while the base wheel holds a put: that put's mid IV and ask at 5-minute
marks vs the prior close / 15:55, to see when the crush lands.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wheel_ivcrush_roll.py"""
import dataclasses
import numpy as np
import pandas as pd
from engine import data, vol
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.experiments.wheel import wheel, rules, stats, earnings_block

CAP = 208_627
bt = Backtest(dataclasses.replace(Config(), universe=('SPY', 'QQQ')), '2020-03-02')
sess = pd.DatetimeIndex(bt.sessions)
IS, OOS = slice(None, '2023-12-31'), slice('2023-12-29', None)   # from the 2023 year-end close
t = bt.t['QQQ']
skip = pd.Series(earnings_block(bt.sessions), sess)
base = dict(calls=rules(bt, 'QQQ')['down+intra'], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=CAP, puts=~skip)
f = lambda v: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(v))
run = lambda **k: (lambda e: f"{f(e)} | {f(e[IS])} | {f(e[OOS])}")(wheel(bt, 'QQQ', **(base | k))[0].reindex(sess))
iv = pd.Series({d: getattr(pick(t.surface(d, 'P', bt.rate[d]), 0.5, 7, (0.4, 0.6), bt.cfg.costs), 'iv', np.nan) for d in bt.sessions}).ffill()
med = iv.rolling(20).median().shift(1)

print('[all | IS <=2023 | OOS 2024+] cagr / sharpe / max dd')
print(f"  {'final':44s} {run()}")
for s in (1.0, 1.15, 1.3):
    for k in (0.10, 0.15, 0.25):
        sig = (iv.shift(1) >= s * med) & (iv <= (1 - k) * iv.shift(1))
        for same in (True, False):
            lab = f"spike {s:.2f}x, crush {k:.0%}, {'same close' if same else 'next close'}"
            print(f"  {lab:44s} {run(roll_sig=sig, sig_same=same)}   ({int(sig.sum())} days)")

# ---- part 2: intraday on the session after a spike close, held put from the base wheel
eq, log = wheel(bt, 'QQQ', **base)
held = {}
for e in [e for e in log if e[1] == 'sold P']:
    for d in sess[(sess > e[0]) & (sess <= pd.Timestamp(e[4]))]:
        held[d] = e                                                         # later sales overwrite: the open one
spike = (iv >= 1.15 * med)
MK = ['09:35', '09:45', '10:00', '10:30', '11:00', '12:00', '13:00', '14:00', '14:30', '15:00', '15:30', '15:55']
R = []
for i, d in enumerate(sess[1:], 1):
    p = sess[i - 1]
    if not spike.get(p, False) or d not in held or pd.Timestamp(held[d][4]) <= d:
        continue
    _, _, k, _, exp = held[d]
    q0 = t.surface(p, 'P', bt.rate[p]); q0 = q0[(q0.expiration == exp) & np.isclose(q0.strike, k)]
    try:
        q, b = data.chain_5m('QQQ', d.date(), pd.Timestamp(exp).date()), data.bars_5m('QQQ', d.date())
    except Exception as ex:
        print('skip', d.date(), ex); continue
    q = q[(q.right == 'P') & np.isclose(q.strike, k) & (q.bid > 0) & (q.ask >= q.bid)]
    if q.empty or b.empty or q0.empty:
        continue
    q = q.assign(slot=q.timestamp.dt.strftime('%H:%M')).drop_duplicates('slot').set_index('slot')
    px = b.close.copy(); px.index = (px.index + pd.Timedelta(minutes=5)).strftime('%H:%M')
    T = ((pd.Timestamp(exp).tz_localize('America/New_York') + pd.Timedelta(hours=16) - q.timestamp).dt.total_seconds() / vol.YEAR_SECONDS).to_numpy()
    v = pd.Series(vol.implied_vol((q.bid + q.ask) / 2, px.reindex(q.index).to_numpy(), k, T, 'P', bt.rate.get(d, 0)), q.index)
    R.append(dict(d=d, iv=v / q0.iv.iloc[0], ask=q.ask / q.ask.get('15:55', np.nan), crush=iv[d] <= 0.85 * iv[p]))
print(f'\nSessions after a spike close (IV >= 1.15x 20d median) with a put held: {len(R)}, {sum(r["crush"] for r in R)} end in a 15%+ crush')
print('mark    held put IV / prior close IV (median: all, crush days)   held put ask / 15:55 ask (median: all, crush days)')
for m in MK:
    a = [r['iv'].get(m, np.nan) for r in R]; c = [r['iv'].get(m, np.nan) for r in R if r['crush']]
    x = [r['ask'].get(m, np.nan) for r in R]; y = [r['ask'].get(m, np.nan) for r in R if r['crush']]
    print(f'{m}   {np.nanmedian(a):.3f}  {np.nanmedian(c):.3f}                                        {np.nanmedian(x):.3f}  {np.nanmedian(y):.3f}')
