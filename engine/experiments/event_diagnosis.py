"""User 2026-12-19: events must move markets, so why does the theme sheet show no forward edge? Per event type, S&P 1985+:
where the influence goes. Event day = day 0 (entry for the sheet = close of day -1).
  |day0| x : mean absolute day-0 move vs all days (influence on the day)
  vol x    : 20d realised vol after (days 1-20) vs before (days -60..-21) (influence on risk)
  pre20 %  : return days -20..-1, excess vs all 20d windows (priced in before)
  day0 %   : mean day-0 return
  post10/40: return from day-0 close, excess vs base (what the sheet can still catch)
  cont10/40: post return after a day-0 rise minus after a day-0 drop (> 0 continuation, < 0 reversal)
  deck-stack exec backend -- env PYTHONPATH=.pylib python -W ignore -m engine.experiments.event_diagnosis"""
import numpy as np
import pandas as pd
from engine.regimes import frame

df, ev, p = frame()
r = p.pct_change()
fwd = {h: (p.shift(-h) / p - 1).mean() * 100 for h in (10, 40)}
base20, base_abs = (p / p.shift(20) - 1).mean() * 100, r.abs().mean()
rows = {}
for lab, days in ((k, v) for k, v in ev.items() if v is not None):  # "any day" = None
    pos = p.index.searchsorted(pd.DatetimeIndex(days), "left")
    pos = pos[(pos >= 61) & (pos + 40 < len(p))]
    if len(pos) < 5:
        continue
    d0 = r.values[pos]
    post = {h: p.values[pos + h] / p.values[pos] - 1 for h in (10, 40)}
    pre = p.values[pos - 1] / p.values[pos - 21] - 1
    vol = np.array([r.values[i + 1:i + 21].std() / r.values[i - 60:i - 20].std() for i in pos])
    def apart(h):   # events are >= 30 calendar days apart, so h-session windows can still overlap: t on events >= h sessions apart
        keep, last = [], -h
        for i in np.argsort(pos, kind="stable"):
            if (q := pos[i]) - last >= h:
                keep.append(i); last = q
        return np.array(keep)
    t = lambda x, b, h: f"{x.mean() * 100 - b:+.1f} ({(x[apart(h)].mean() * 100 - b) / (x[apart(h)].std() * 100 / np.sqrt(len(apart(h)))):+.1f})"
    rows[lab] = {"n": len(pos), "|day0| x": np.abs(d0).mean() / base_abs, "vol x": np.median(vol),
                 "pre20 % (t)": t(pre, base20, 20), "day0 %": d0.mean() * 100,
                 "post10 % (t)": t(post[10], fwd[10], 10), "post40 % (t)": t(post[40], fwd[40], 40),
                 **{f"cont{h}": (post[h][d0 < 0].mean() - post[h][d0 > 0].mean()) * -100 for h in (10, 40)}}
pd.set_option("display.width", 250)
print("## Where event influence goes (S&P, 1985+; t in brackets; base |day0| 1.0x, vol x 1.0 means no change)\n",
      pd.DataFrame(rows).T.round(2).to_string())
