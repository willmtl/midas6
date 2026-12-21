#!/usr/bin/env python3
"""TODAY'S S&P 500 VALUE SCREEN (user: "60% of the S&P is in a bear market, there must be good buys on PE and book
value alone"). Top 500 by market cap (S&P 500 proxy) -> latest close, drawdown from 52w high, TTM P/E, P/B, FCF yield, debt/equity.
Uses only reports already available (avail_date <= today). Prints the cheap-AND-beaten-down names.
Run: deck-stack exec backend -- python -u value_screen_now.py
"""
import os, datetime as dt
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import pandas as pd
from core.models import Candle, FinancialReport, Fundamental
import price_basis
SPLITS = price_basis.load_splits()

today = dt.date.today()
# EODHD now returns only SPY's top 10 holdings: proxy the S&P 500 with the top 500 by market cap (filtered below)
tickers = sorted({t for t in FinancialReport.objects.values_list("ticker", flat=True) if "." not in t})  # US only: foreign mcaps are in local currency
# latest P/B per ticker (EODHD, currency-consistent): flags ADRs whose reports are in local currency
fpb = dict(Fundamental.objects.filter(pb_ratio__gt=0).order_by("ticker", "date").values_list("ticker", "pb_ratio"))
rows = []
for t in tickers:
    c = pd.DataFrame(Candle.objects.filter(ticker=t, date__gte=today - dt.timedelta(days=380))
                     .order_by("date").values("date", "close"))
    q = pd.DataFrame(FinancialReport.objects.filter(ticker=t, avail_date__lte=today)
                     .order_by("-period_end").values()[:4])
    if c.empty or len(q) < 4:
        continue
    sm = c.close.rolling(20).mean()  # 20-day SMA: dd = smoothed price vs smoothed 52w high, ignores 1-day spikes
    px, hi, last = c.close.iloc[-1], sm.max(), q.iloc[0]
    if not last.shares_outstanding:
        continue
    mcap = px * last.shares_outstanding * float(price_basis._future_split_factor(SPLITS.get(t), pd.DatetimeIndex([last.period_end])).iloc[0])   # as-filed shares -> today's basis
    ni, fcf, eq = q.net_income.sum(min_count=4), q.free_cash_flow.sum(min_count=4), last.total_equity   # a missing quarter is no TTM
    if eq and eq > 0 and t in fpb and not 1 / 3 < mcap / eq / fpb[t] < 3:  # currency mismatch: ratios meaningless
        continue
    rows.append(dict(ticker=t, px=px, dd=100 * (sm.iloc[-1] / hi - 1), last_bar=c.date.iloc[-1],
                     pe=mcap / ni if ni and ni > 0 else None,
                     pb=mcap / eq if eq and eq > 0 else None,
                     fcf_y=100 * fcf / mcap if pd.notna(fcf) else None,
                     de=(last.total_debt or 0) / eq if eq and eq > 0 else None,
                     mcap_b=mcap / 1e9))

df = pd.DataFrame(rows)
df = df[df.last_bar >= df.last_bar.max() - dt.timedelta(days=7)].nlargest(500, "mcap_b")
print(f"universe {len(tickers)}  with data {len(df)}  newest bar {df.last_bar.max()}")
print(f"down >=20% from 52w high: {(df.dd <= -20).mean():.0%}")
med = df[["pe", "pb", "fcf_y"]].median()
print(f"median P/E {med.pe:.1f}  P/B {med.pb:.2f}  FCF yield {med.fcf_y:.1f}%")
pd.set_option("display.width", 200)
fmt = dict(px="{:.2f}".format, dd="{:.0f}".format, pe="{:.1f}".format, pb="{:.2f}".format,
           fcf_y="{:.1f}".format, de="{:.2f}".format, mcap_b="{:.0f}".format)
cols = ["ticker", "px", "dd", "pe", "pb", "fcf_y", "de", "mcap_b"]
# Graham-style: P/E<15, P/B<1.5 (or P/E*P/B<22.5), plus down >=20%; FCF positive to dodge value traps
g = df[(df.dd <= -20) & (df.pe < 15) & (df.pe * df.pb < 22.5) & (df.fcf_y > 0)].sort_values("pe")
print(f"\n== beaten down >=20% AND Graham cheap (P/E<15, P/E*P/B<22.5, FCF>0): {len(g)}")
print(g[cols].to_string(index=False, formatters=fmt))
print("\n== beaten down >=20%, top 25 by FCF yield (repo's best-ranked value metric)")
print(df[(df.dd <= -20) & (df.fcf_y > 0)].nlargest(25, "fcf_y")[cols].to_string(index=False, formatters=fmt))
