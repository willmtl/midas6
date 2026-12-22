"""QQQ implied-vol smile from the 2020+ close surfaces, for the synthetic crash test (wheel_synth_crash_gated): median of
IV(right, delta) / IV(0.50-delta put) on the expiry nearest each DTE, every 5th session. Written to engine/live/state/smile.json."""
import os
import json
import numpy as np
from engine.experiments.wheel_overlay_grid import bt, sess, t

out = {}
for dte in (3, 7, 14, 21, 30):
    acc = {}
    for d in sess[::5]:
        s = {r: t.surface(d, r, bt.rate.get(d, 0)) for r in 'PC'}
        if any(x is None or not len(x) for x in s.values()):
            continue
        e = s['P'].dte.iloc[(s['P'].dte - dte).abs().argmin()]
        p, c = s['P'][s['P'].dte == e], s['C'][s['C'].dte == e]
        atm = p.iv.iloc[(p.delta.abs() - 0.50).abs().argmin()] if len(p) else np.nan
        for r, q in (('P', p), ('C', c)):
            for de in np.round(np.arange(0.05, 0.51, 0.05), 2):
                j = (q.delta.abs() - de).abs()
                if len(q) and j.min() < 0.025 and atm > 0:
                    acc.setdefault(f"{r}{de:.2f}_{dte}", []).append(q.iv.iloc[j.argmin()] / atm)
    out.update({k: float(np.median(v)) for k, v in acc.items()})
    print(dte, {k: round(v, 2) for k, v in out.items() if k.endswith(f"_{dte}")}, flush=True)
if out:   # an empty run (no surfaces) must not wipe the saved ratios
    _tmp = str("engine/live/state/smile.json") + ".tmp"
    json.dump(out, open(_tmp, "w"), indent=0)
    os.replace(_tmp, "engine/live/state/smile.json")
