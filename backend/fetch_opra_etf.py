#!/usr/bin/env python3
"""Phase-2: backfill SPY/QQQ/IWM option data into the wheel OPRA cache (these ETFs are NOT in
OptionSnapshot). After this runs, score them with:
  MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/wheel_scanner.py --etf
Run:  MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/fetch_opra_etf.py
"""
import os, sys, datetime as dt
sys.path.insert(0, "/app")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
from wheel_data import build_cache

ETFS = ["SPY", "QQQ", "IWM"]

if __name__ == "__main__":
    print(f"backfilling OPRA cache for {ETFS}", flush=True)
    build_cache(ETFS, dt.date(2022, 10, 1), dt.date(2026, 1, 1))   # OPRA aggs 403 before ~2022-10
    print("done — now run: wheel_scanner.py --etf", flush=True)
