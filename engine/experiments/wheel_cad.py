"""The final wheel (and the held-day bull put 0.10/0.02 x2 candidate) seen from a CAD account: unhedged (USD equity x
USDCAD) vs hedged (USD returns; a rolling FX forward hedge also pays/earns the CA-US rate gap, shown as a flat -1%/yr
sensitivity, roughly the 2023-2025 cost, not modelled day by day). Does USD/CAD cushion QQQ drawdowns?"""
import json
import pandas as pd
exec(open('engine/experiments/wheel_extra_put_wing.py').read().split('\nfor name, legs, k in')[0])
from engine.experiments.wheel_overlay_grid import SIT
from engine.experiments.wheel import stats

FX = pd.DataFrame(json.load(open('engine/.cache/tv/FX_IDC_USDCAD_D.json'))['bars']).set_index('date').close.rename(index=pd.Timestamp)
fx = FX.reindex(sess).ffill()
f = lambda e: (lambda s: f"{s['cagr'] * 100:6.2f} / {s['sharpe']:.2f} / {s['max_dd'] * 100:6.2f}")(stats(e))
cand, _ = path(SIT['held no call'] | SIT['call open'], k=2, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=0.65, slip=0.25)
r = sess.to_series().diff().dt.days.fillna(0) / 365
print(f"USDCAD {fx.iloc[0]:.4f} to {fx.iloc[-1]:.4f}; corr(daily QQQ, USDCAD) {S.pct_change().corr(fx.pct_change()):+.3f}")
for name, e in (('final wheel', E0), ('bull put 0.10/0.02 x2 held days', cand)):
    print(f"  {name:32s} USD (hedged, no carry) {f(e)} | hedged -1%/yr {f(e * (1 - 0.01) ** r.cumsum().values)} | "
          f"CAD unhedged {f(e * fx)}", flush=True)
