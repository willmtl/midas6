"""Wheel put-sale timing on 1h / 4h overbought / oversold (RESEARCH_LOG TODO 2026-12-21 follow-up): live QQQ wheel (put 0.20 /
7 days / +roll / earnings skip, 0.50 calls on 'down+intra' days, 15:50 NBBO) with RSI(14) of QQQ 1h and 4h bars (built from
the 5-min bars, anchored at 09:30, the fill day's last bar cut at 15:45 = known before the 15:50 fill) gating each put sale
on its fill day: skip it (retried next session) or sell half the cash-secured count. Thresholds 70/30 and neighbours 65/35.
Full metric set, IS 2020-23 vs OOS 2024+, slide, month tails vs the control.
  deck-stack exec backend -- env PYTHONPATH=/app QUOTE=15:50 THETADATA_API_KEY=... python -u -W ignore engine/experiments/wheel_rsi_intraday.py
shortcut: the gate goes through wheel's choose= hook (count 0 = no sale that session), so it also applies to a +roll resale;
1h bars end with a 30-min 15:30-16:00 bar, 4h bars are 09:30-13:30 and 13:30-16:00 (session-anchored, TradingView style)."""
import numpy as np
import pandas as pd
from engine import indicators as ind
from engine.backtest import pick
from engine.experiments._wheel_ideas import setup, run, rows, tails, write, bars_1545, binned

bt, sess, base, calls = setup()
B = bars_1545(pd.DatetimeIndex([d for d in pd.DatetimeIndex(bt.t['QQQ'].close.index) if d >= sess[0] - pd.Timedelta(days=60)]))
RSI = {}
for mins in (60, 240):
    full = {d: binned(b, mins).close.to_numpy() for d, b in B.items()}
    days, hist, r = sorted(B), [], {}
    for d in days:
        cur = binned(B[d], mins, '15:45').close.to_numpy()
        x = np.concatenate(hist[-60:] + [cur])                              # ~60 sessions of prior bars: Wilder RSI settled
        r[d] = ind.rsi(pd.Series(x), 14).iloc[-1] if len(x) > 15 else np.nan
        hist.append(full[d])
    RSI[mins] = pd.Series(r).reindex(sess)
    print(f"RSI {mins}m: quantiles 10/50/90 {RSI[mins].quantile([.1, .5, .9]).round(1).tolist()}", flush=True)
FIRE = {}


def chooser(name, mins, lo, hi, size):
    """Puts: on the fill day f, RSI > hi (or < lo) -> count x size (0 = skip)."""
    def ch(f, right, surf, sh, cash):
        if right != 'P':
            return None
        row = pick(surf, 0.20, 7, (0.10, 0.30), bt.cfg.costs)                # the wheel's own pick
        if row is None:
            return None
        r = RSI[mins].get(f, np.nan)
        hit = bool((hi is not None and r > hi) or (lo is not None and r < lo))
        FIRE.setdefault(name, [0, 0])[hit] += 1
        return row, int((size if hit else 1.0) * cash // (row.strike * 100))
    return ch


e0 = run(bt, sess, base, calls)[0]
out = ["QQQ wheel, put sales gated on 1h / 4h RSI(14) at 15:45 of the fill day; control = live wheel"] + rows('control', e0)
print("\n".join(out), flush=True)
tl = []
for mins in (60, 240):
    for hi, lo in ((70, None), (None, 30), (65, None), (None, 35)):
        for size in (0.0, 0.5):
            name = f"{'1h' if mins == 60 else '4h'} {'>' + str(hi) if hi else '<' + str(lo)} {'skip' if size == 0 else 'half'}"
            e = run(bt, sess, base, calls, choose=chooser(name, mins, lo, hi, size))[0]
            out += rows(name, e); tl += tails(name, e, e0)
            print("\n".join(out[-4:] + tl[-1:]) + f"\n  fired {FIRE.get(name)} (no / yes, put attempts)", flush=True)
out += ["month gap vs control (pp):"] + tl + [f"put attempts [gate off, gate on]: {FIRE}"]
write('wheel_rsi_intraday', out)
