"""4h floor pivots as the QQQ wheel's put strike / timing (RESEARCH_LOG TODO 2026-12-21 follow-up, pivots): live wheel (put
0.20 / 7 days / +roll / earnings skip, 0.50 calls on 'down+intra' days, 15:50 NBBO). At 15:45 of the fill day the last
complete 4h bar is that session's 09:30-13:30 bar (5-min bars, raw): P = (H+L+C)/3, S1 = 2P - H, S2 = P - (H - L).
  strike S1 / S2     put on the expiry pick() chose (0.20, 7d), listed strike nearest the level, never above the 15:45 spot
  time <= S1         sell the 0.20 put only when the 15:45 price is at or below S1 (dip into support), else retry next session
  time skip < S2     no put while the 15:45 price is below S2 (breakdown)
Full metric set, IS 2020-23 vs OOS 2024+, slide, month tails vs the control, strike OTM % / delta picked.
  deck-stack exec backend -- env PYTHONPATH=/app QUOTE=15:50 THETADATA_API_KEY=... python -u -W ignore engine/experiments/wheel_pivot_4h.py
shortcut: through wheel's choose= hook, so it also applies to a +roll resale; a session without 5-min bars falls back to
the plain 0.20 put."""
import numpy as np
import pandas as pd
from engine.backtest import pick
from engine.experiments._wheel_ideas import setup, run, rows, tails, write, bars_1545, binned

bt, sess, base, calls = setup()
B = bars_1545(sess)
L = {}
for d, b in B.items():
    h = binned(b, 240).iloc[0]; P = (h.high + h.low + h.close) / 3
    L[d] = dict(S1=2 * P - h.high, S2=P - (h.high - h.low), px=binned(b, 5, '15:45').close.iloc[-1])
L = pd.DataFrame(L).T.reindex(sess)
print(f"4h pivots: S1 below the 15:45 price {100 * (L.S1 < L.px).mean():.0f}% of sessions, at/below S1 {100 * (L.px <= L.S1).mean():.0f}%, below S2 {100 * (L.px < L.S2).mean():.0f}%", flush=True)
HIT, FIRE = [], {}


def chooser(name, mode):
    def ch(f, right, surf, sh, cash):
        if right != 'P' or f not in L.index or not np.isfinite(L.at[f, 'S1']):
            return None
        row = pick(surf, 0.20, 7, (0.10, 0.30), bt.cfg.costs)                # the wheel's own pick
        if row is None:
            return None
        if mode in ('S1', 'S2'):
            g = surf[(surf.expiration == row.expiration) & (surf.bid > 0) & (surf.strike <= surf.spot)
                     & (surf.ask - surf.bid <= bt.cfg.costs.max_spread_pct * (surf.ask + surf.bid) / 2 + 0.05)]
            if not len(g):
                return None
            row = g.loc[(g.strike - L.at[f, mode]).abs().idxmin()]
            HIT.append((name, f, 1 - row.strike / row.spot, abs(row.delta)))
            return row, int(cash // (row.strike * 100))
        ok = L.at[f, 'px'] <= L.at[f, 'S1'] if mode == 'dip' else not L.at[f, 'px'] < L.at[f, 'S2']
        FIRE.setdefault(name, [0, 0])[bool(ok)] += 1
        return row, int(cash // (row.strike * 100)) if ok else 0
    return ch


e0 = run(bt, sess, base, calls)[0]
out = ["QQQ wheel, put strike / timing from the fill day's 09:30-13:30 4h floor pivots; control = live wheel"] + rows('control', e0)
print("\n".join(out), flush=True)
tl = []
for name, mode in (('strike S1', 'S1'), ('strike S2', 'S2'), ('time <= S1', 'dip'), ('time skip < S2', 'brk')):
    e = run(bt, sess, base, calls, choose=chooser(name, mode))[0]
    out += rows(name, e); tl += tails(name, e, e0)
    print("\n".join(out[-4:] + tl[-1:]) + (f"\n  [no sale, sale] attempts {FIRE[name]}" if name in FIRE else ""), flush=True)
h = pd.DataFrame(HIT, columns=['rule', 'd', 'otm', 'delta'])
out += ["month gap vs control (pp):"] + tl + [f"timing gate [blocked, sold] put attempts: {FIRE}", "put strike picked (OTM % / |delta| quantiles 10/50/90):"]
for k, g in h.groupby('rule'):
    out.append(f"  {k}: n {len(g)} otm {(100 * g.otm.quantile([.1, .5, .9])).round(2).tolist()} delta {g.delta.quantile([.1, .5, .9]).round(2).tolist()}")
write('wheel_pivot_4h', out)
