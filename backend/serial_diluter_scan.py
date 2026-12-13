#!/usr/bin/env python3
"""Serial share issuers: companies whose share count keeps climbing (FCEL, RDW...).
Run: python -u serial_diluter_scan.py   (needs Django DB: core_financialreport + core_candle)"""
import os

DROP = 0.65      # a quarter-over-quarter share count below 65% = reverse split or bad data, not a buyback
JUMP = 3.0       # above 3x in one quarter = forward split, ADS-ratio change or bad data, not issuance


def adj_growth(shares):
    """Compounded share growth over the series with split-like jumps neutralised (that quarter counts as 0%).
    shortcut: CorporateAction has no split rows, so a real >3x issuance quarter is dropped too; use split data once loaded."""
    g = 1.0
    for a, b in zip(shares, shares[1:]):
        r = b / a
        g *= 1.0 if r < DROP or r > JUMP else r
    return g - 1


def scan(min_3y=0.75, min_1y=0.15, min_mcap=1e8):
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
    import django; django.setup()
    import pandas as pd
    from django.db import connection
    from core.models import FinancialReport
    df = pd.DataFrame.from_records(
        FinancialReport.objects.filter(period_end__gte="2023-06-01").exclude(shares_outstanding=None)
        .values_list("ticker", "period_end", "shares_outstanding", "net_income", "revenue"),
        columns=["t", "pe", "sh", "ni", "rev"])
    df = df[df.sh > 0].sort_values(["t", "pe"]).drop_duplicates(["t", "pe"])
    c = connection.cursor()
    c.execute("select distinct on (ticker) ticker, close from core_candle where interval='1d' "
              "and date >= current_date - 30 order by ticker, date desc")
    px = dict(c.fetchall())
    out = []
    for t, g in df.groupby("t"):
        if len(g) < 13 or str(g.pe.iloc[-1]) < str(pd.Timestamp.today() - pd.Timedelta(days=200))[:10] or t not in px:
            continue
        q = list(g.sh.values[-13:])
        g3, g1 = adj_growth(q), adj_growth(q[-5:])
        mc = px[t] * q[-1]
        if g3 >= min_3y and g1 >= min_1y and mc >= min_mcap:
            out.append((t, mc / 1e6, g1, g3, g.ni.iloc[-4:].sum() / 1e6, g.rev.iloc[-4:].sum() / 1e6))
    return sorted(out, key=lambda r: -r[3])


if __name__ == "__main__":
    rows = scan()
    print(f"{len(rows)} serial issuers: share count +75%+ over 3y (split-like jumps ignored), +15%+ last year, mktcap >$100M")
    print("ticker  mcap$M    1y      3y   TTM NI$M  TTM rev$M")
    for r in rows:
        print(f"{r[0]:6} {r[1]:7.0f} {r[2]:+6.0%} {r[3]:+7.0%} {r[4]:9.0f} {r[5]:9.0f}")
    print("loss-making:", f"{sum(r[4] < 0 for r in rows) / max(len(rows), 1):.0%}")
