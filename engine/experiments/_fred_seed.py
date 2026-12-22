"""Seed today's data.fred() cache when fred.stlouisfed.org is unreachable (times out from the stack's VPN network, 2026-12-22).
shortcut: DTB3 <- Yahoo ^IRX (13-week bill, discount basis), VIXCLS/VXNCLS/VXVCLS <- ^VIX/^VXN/^VIX3M, DEXCAUS <- CAD=X, CPIAUCSL <- the DB's
MacroSeries copy; delete engine/.cache/fred/ and rerun with FRED reachable to use the real series.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/_fred_seed.py"""
import datetime as dt, os
import pandas as pd
import yfinance as yf
from engine.data import ROOT

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django
django.setup()
from core.models import MacroSeries

out = {k: yf.download(t, start="1990-01-01", auto_adjust=False, progress=False)["Close"].squeeze()
       for k, t in (("DTB3", "^IRX"), ("VIXCLS", "^VIX"), ("VXNCLS", "^VXN"), ("VXVCLS", "^VIX3M"), ("DEXCAUS", "CAD=X"))}
out["CPIAUCSL"] = pd.Series({r.date: r.value for r in MacroSeries.objects.filter(series="CPIAUCSL")})
for k, s in out.items():
    fp = ROOT / "fred" / f"{k}_{dt.date.today():%Y%m%d}.parquet"
    fp.parent.mkdir(parents=True, exist_ok=True)
    s.index = pd.to_datetime(s.index).tz_localize(None)
    _tmp = str(fp) + ".tmp"
    pd.DataFrame({"date": s.index, "value": s.astype(float).values}).to_parquet(_tmp)
    os.replace(_tmp, fp)
    print(k, len(s), s.index.min().date(), s.index.max().date())
