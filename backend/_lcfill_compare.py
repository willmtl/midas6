"""A/B: deployed flagship (adaptive) vs conditional large-cap thin-month fill (LC_FILL_BELOW=N).
Reads the FLAGSHIP_TRACE outputs (same data snapshot) and compares NET monthly returns:
full window, both halves, and the recent thin-book period. Saves BacktestResult[flagship_lcfill_ab].
Run: docker exec rotation-backend-1 python -u /app/_lcfill_compare.py 3
"""
import json, sys, os
import numpy as np, pandas as pd

N = sys.argv[1] if len(sys.argv) > 1 else "3"
TAG = f"lcf{N}" if N.isdigit() else N           # e.g. 3 -> lcf3 ; rosteradd -> rosteradd
D = "/app/.data/studies"
base = json.load(open(f"{D}/flagship_history.json"))
alt = json.load(open(f"{D}/flagship_history_{TAG}.json"))
try:
    ADDED = set(json.load(open(os.environ.get("ROSTER_ADD", "/app/.data/roster_add_commodity.json"))))
except Exception:
    ADDED = set()


def series(h):
    s = pd.Series({pd.Timestamp(d): float(r) for d, r in h["monthly_net"]}).sort_index()
    return s


def stats(s):
    if len(s) == 0:
        return {}
    eq = (1 + s).cumprod()
    yrs = len(s) / 12
    pk = eq.cummax().clip(lower=1.0)
    dd = float(((eq - pk) / pk).min() * 100)
    return dict(total=round(float(eq.iloc[-1] - 1) * 100, 1),
                cagr=round(float(eq.iloc[-1] ** (1 / yrs) - 1) * 100, 1) if yrs > 0 else None,
                sharpe=round(float(s.mean() / s.std() * np.sqrt(12)), 2) if s.std() > 0 else None,
                maxdd=round(dd, 1), months=int(len(s)), hit=round(float((s > 0).mean() * 100), 1))


b, a = series(base), series(alt)
idx = b.index.intersection(a.index)
b, a = b[idx], a[idx]
mid = idx[len(idx) // 2]
windows = {
    "FULL": (idx[0], idx[-1]),
    "H1": (idx[0], mid),
    "H2": (mid, idx[-1]),
    "THIN 2025-11..": (pd.Timestamp("2025-10-31"), idx[-1]),
    "last 24m": (idx[-24], idx[-1]),
}
out = {"n": N, "base_computed": base["computed_at"], "alt_computed": alt["computed_at"], "windows": {}}
print(f"A/B deployed vs {TAG}  (NET monthly, same snapshot)  base@{base['computed_at'][:16]} alt@{alt['computed_at'][:16]}")
print(f"{'window':16}{'base total':>13}{'alt total':>13}{'base CAGR':>11}{'alt CAGR':>10}{'base Sh':>9}{'alt Sh':>8}{'base DD':>9}{'alt DD':>8}")
for k, (lo, hi) in windows.items():
    # monthly_net is formation-labelled (label 2025-10-31 = Nov 2025 return), so windows include their
    # start label; only H2 excludes `mid`, which H1 already holds.
    m = (idx > lo) & (idx <= hi) if k == "H2" else (idx >= lo) & (idx <= hi)
    sb, sa = stats(b[m]), stats(a[m])
    out["windows"][k] = {"base": sb, "alt": sa}
    print(f"{k:16}{sb.get('total'):>12}%{sa.get('total'):>12}%{sb.get('cagr'):>10}%{sa.get('cagr'):>9}%"
          f"{sb.get('sharpe'):>9}{sa.get('sharpe'):>8}{sb.get('maxdd'):>8}%{sa.get('maxdd'):>7}%")

# months where the fill actually bit (pick count differs) and their return delta
bm = {m["date"]: m for m in base["months"]}
bit = []
for m in alt["months"]:
    _new = [p["ticker"] for p in m.get("picks", []) if "(lc-fill)" in str(p.get("sector"))
            or (TAG == "rosteradd" and p.get("ticker") in ADDED)]
    if _new:
        d = m["date"]
        fills = _new
        rb = b.get(pd.Timestamp(d))
        ra = a.get(pd.Timestamp(d))
        bit.append({"date": d, "fills": fills,
                    "base_picks": [p["ticker"] for p in bm.get(d, {}).get("picks", [])],
                    "base_ret": None if rb is None else round(rb * 100, 2),
                    "alt_ret": None if ra is None else round(ra * 100, 2)})
out["fill_months"] = bit
wins = sum(1 for x in bit if x["alt_ret"] is not None and x["base_ret"] is not None and x["alt_ret"] > x["base_ret"])
done = sum(1 for x in bit if x["alt_ret"] is not None and x["base_ret"] is not None)
print(f"\nnew-name months: {len(bit)}; variant beat base in {wins}/{done} of those")
for x in bit[-12:]:
    print(f"  {x['date']}  base={x['base_picks']} {x['base_ret']}%  +fill={x['fills']} -> {x['alt_ret']}%")

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django
django.setup()
from core.models import BacktestResult
from django.utils import timezone
BacktestResult.objects.update_or_create(kind=f"flagship_ab_{TAG}",
                                        defaults=dict(payload=json.loads(json.dumps(out, default=str)), computed_at=timezone.now()))
print(f"saved BacktestResult[flagship_ab_{TAG}]")
