"""Seed today's data.fred() cache when fred.stlouisfed.org is unreachable (times out from the stack's VPN network, 2026-12-22).
shortcut: DTB3 <- Yahoo ^IRX (13-week bill, discount basis), VIXCLS/VXNCLS/VXVCLS <- ^VIX/^VXN/^VIX3M, DEXCAUS <- CAD=X, CPIAUCSL <- the DB's
MacroSeries copy; NASDAQCOM <- ^IXIC (same index, Nasdaq close) only when no real FRED CSV is present.
shortcut: every other series with a real FRED CSV curl'd on 2026-12-16 in engine/.cache/fred/<S>.csv (BAA10Y, T10Y3M, NFCI, UNRATE, ...;
copied from a sibling worktree, data ends 2026-12-11/14) is seeded from that CSV: real FRED values, just a week stale.
No Yahoo equivalent for BAA10Y (Moody's spread) or the macro releases, so nothing else is proxied.
Delete engine/.cache/fred/*_YYYYMMDD.parquet and rerun with FRED reachable to use the live series.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/_fred_seed.py"""
import datetime as dt, os
import pandas as pd
import yfinance as yf
from engine.data import ROOT

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django
django.setup()
from core.models import MacroSeries

YAHOO = (("DTB3", "^IRX"), ("VIXCLS", "^VIX"), ("VXNCLS", "^VXN"), ("VXVCLS", "^VIX3M"), ("DEXCAUS", "CAD=X"))
out = {k: yf.download(t, start="1990-01-01", auto_adjust=False, progress=False)["Close"].squeeze() for k, t in YAHOO}
out["CPIAUCSL"] = pd.Series({r.date: r.value for r in MacroSeries.objects.filter(series="CPIAUCSL")})
for fp in sorted((ROOT / "fred").glob("*.csv")):   # real FRED downloads
    if fp.stem not in out:
        out[fp.stem] = pd.read_csv(fp, index_col=0, parse_dates=True, na_values=".").iloc[:, 0].pipe(pd.to_numeric, errors="coerce")
if "NASDAQCOM" not in out:
    out["NASDAQCOM"] = yf.download("^IXIC", start="1971-01-01", auto_adjust=False, progress=False)["Close"].squeeze()
for k, s in out.items():
    fp = ROOT / "fred" / f"{k}_{dt.date.today():%Y%m%d}.parquet"
    fp.parent.mkdir(parents=True, exist_ok=True)
    s.index = pd.to_datetime(s.index).tz_localize(None)
    _tmp = str(fp) + ".tmp"
    pd.DataFrame({"date": s.index, "value": s.astype(float).values}).to_parquet(_tmp)
    os.replace(_tmp, fp)
    print(k, len(s), s.index.min().date(), s.index.max().date())
