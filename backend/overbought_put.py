#!/usr/bin/env python3
"""Test the idea: on a HIGH-VOLATILITY stock, sell a cash-secured put when it's OVERBOUGHT (RSI10>70)
— e.g. after wheel shares got called away and you want paid to wait for a re-entry. Candles-only,
full history, synthetic OTM put priced BS off realized vol (fat when vol high). Key questions:
 (a) after overbought on a high-vol name, does the stock mean-revert DOWN (hurts the short put by
     assigning below strike) or keep running UP (put expires worthless, you miss the upside)?
 (b) is the short put actually profitable, and vs just holding the stock / cash?
Run:  MSYS_NO_PATHCONV=1 docker exec rotation-backend-1 python -u /app/overbought_put.py [--limit N]
"""
import os, sys, json
sys.path.insert(0, "/app")
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import numpy as np, pandas as pd
from pathlib import Path
from seq_fundamental_study import load_candles
from core.models import OptionSnapshot
from bluechip_dip_stock import _bs_put

HS = (21, 63)
MS = (0.05, 0.10)          # OTM put moneyness (strike = spot*(1-M))
VOL_FLOOR = 0.50           # "high volatility" = trailing 63d realized vol >= 50% annualized (median)
RSI_OB = 70


def rsi(close, n=10):
    d = close.diff(); up = d.clip(lower=0); dn = -d.clip(upper=0)
    ru = up.ewm(alpha=1 / n, adjust=False).mean(); rd = dn.ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + ru / rd.replace(0, np.nan))


def run(limit=None):
    names = sorted(OptionSnapshot.objects.values_list("ticker", flat=True).distinct())
    if limit:
        names = names[:limit]
    cds = load_candles(names)
    rows = []
    hi_vol_names = 0
    for tk in names:
        s = cds.get(tk)
        if s is None or s.empty or len(s) < 220:
            continue
        c = s["Close"]; arr = c.values; n = len(arr)
        rv = (c.pct_change().rolling(63, min_periods=30).std() * np.sqrt(252))
        # HIGH-VOL gate point-in-time: median of trailing 63d vol over history UP TO the entry bar (no full-sample look-ahead)
        rvmed = rv.expanding(min_periods=63).median().values
        rsiv = rsi(c, 10).values; rvv = rv.values
        _hit = False
        ob = np.where((rsiv > RSI_OB))[0]
        # de-cluster: only the FIRST bar of each overbought run (RSI crosses above 70)
        ob = [i for i in ob if i > 0 and rsiv[i - 1] <= RSI_OB]
        for i in ob:
            if not np.isfinite(rvv[i]) or arr[i] <= 0 or not (rvmed[i] >= VOL_FLOOR):
                continue
            _hit = True
            spot = arr[i]; vol = rvv[i]
            for H in HS:
                je = i + H
                if je >= n:
                    continue
                underK = arr[je]
                stock_ret = underK / spot - 1.0
                for M in MS:
                    K = spot * (1 - M)
                    prem = _bs_put(spot, K, H / 252.0, vol)
                    put_ror = (prem - max(0.0, K - underK)) / K        # cash-secured, held to expiry
                    rows.append(dict(tk=tk, H=H, M=M, stock=stock_ret, put=put_ror,
                                     assigned=underK < K, vol=vol))
        hi_vol_names += int(_hit)
    df = pd.DataFrame(rows)
    if df.empty:
        print("no data"); return
    print(f"high-vol names: {hi_vol_names} | overbought-entry trades: {len(df)} "
          f"| median entry vol {df['vol'].median()*100:.0f}%", flush=True)
    out = {}
    print("\n=== sell OTM put on OVERBOUGHT high-vol stock (synthetic, held H days) ===", flush=True)
    print(f"  {'seg':14}{'n':>7}{'stockFwd%':>10}{'putROR%':>9}{'putWin%':>9}{'put-cash':>9}{'put-stock':>10}{'assign%':>8}", flush=True)
    for H in HS:
        for M in MS:
            sub = df[(df["H"] == H) & (df["M"] == M)]
            if len(sub) < 30:
                continue
            st = float(sub["stock"].mean()); pu = float(sub["put"].mean())
            b = dict(n=int(len(sub)), stock_fwd=round(st * 100, 2), put_ror=round(pu * 100, 2),
                     put_win=round(float((sub["put"] > 0).mean()) * 100, 1),
                     put_minus_cash=round(pu * 100, 2), put_minus_stock=round((pu - st) * 100, 2),
                     assign=round(float(sub["assigned"].mean()) * 100, 1))
            out[f"H{H}_M{int(M*100)}"] = b
            print(f"  H{H}_M{int(M*100):<4}{'':>3}{b['n']:>7}{b['stock_fwd']:>10.2f}{b['put_ror']:>9.2f}"
                  f"{b['put_win']:>9.1f}{b['put_minus_cash']:>9.2f}{b['put_minus_stock']:>10.2f}{b['assign']:>8.1f}", flush=True)
    payload = dict(computed_at=pd.Timestamp.now("UTC").isoformat(), n_trades=int(len(df)),
                   n_names=int(hi_vol_names), vol_floor=VOL_FLOOR, rsi_ob=RSI_OB, by_cell=out,
                   note="Sell OTM put when RSI10>70 on high-vol (realized>=50%) names. Synthetic BS put "
                        "off realized vol. put ROR on collateral; stockFwd=forward return; put-stock = "
                        "put ROR minus buying the stock. Overbought de-clustered (first cross >70).")
    _dst = Path("/app/.data/studies/overbought_put.json")
    _tmp = _dst.with_name(_dst.name + ".tmp")
    _tmp.write_text(json.dumps(payload, default=str))
    os.replace(_tmp, _dst)
    try:
        from core.models import BacktestResult
        from django.utils import timezone
        BacktestResult.objects.update_or_create(kind="overbought_put",
            defaults=dict(computed_at=timezone.now(), payload=json.loads(json.dumps(payload, default=str))))
        print("\nsaved BacktestResult[overbought_put]", flush=True)
    except Exception as e:
        print("DB save failed:", e, flush=True)


if __name__ == "__main__":
    lim = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    run(limit=lim)
