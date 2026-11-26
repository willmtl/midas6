#!/usr/bin/env python3
"""INSURERS FAIR PRICE (user: "lets look into insurance companies"). P/S means nothing for an insurer (premium float,
investment income), so value on book: justified P/B = ROE / cost of equity (no-growth Gordon), fair = book/share x
3y avg ROE / COE. 3y ROE because one year swings with catastrophe losses / reserve releases. Brokers (asset-light,
goodwill-heavy book) get no book-based fair. Plus own-history P/E and P/B fair from fair_value_scan.py's CSV (run it first).
Run: deck-stack exec backend -- python -u insurance_scan.py"""
import os, json
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import pandas as pd
from core.models import FinancialReport

COE = 0.10
snap = json.load(open("/app/.data/fundamentals/all_fundamentals.json"))["tickers"]
kind = {t: v["industry"].replace("Insurance - ", "").replace("Healthcare Plans", "Health") for t, v in snap.items()
        if "Insurance" in (v.get("industry") or "") or v.get("industry") == "Healthcare Plans"}
# not in the snapshot (or no industry there)
kind |= {t: "Health" for t in ["ELV", "CI", "CNC", "HUM", "MOH"]} | {t: "Broker" for t in ["MMC", "AON", "AJG", "BRO", "WTW"]} \
     | {t: "Property & Casualty" for t in ["AFG", "MKL", "ERIE", "KNSL"]} | {t: "Life" for t in ["PFG", "LNC", "EQH", "CRBG"]}
scan = pd.read_csv("/app/.data/fair_value_scan.csv").set_index("ticker")

rows = []
for t, k in kind.items():
    q = pd.DataFrame(FinancialReport.objects.filter(ticker=t).order_by("-period_end").values(
        "net_income", "total_equity", "shares_outstanding")[:12]).astype(float)
    if len(q) < 12 or t not in scan.index or not q.total_equity.iloc[0] > 0:
        continue
    px, bps = scan.px[t], q.total_equity.iloc[0] / q.shares_outstanding.iloc[0]
    roe3 = q.net_income.sum() / 3 / q.total_equity.mean()
    roe1 = q.net_income.iloc[:4].sum() / q.total_equity.iloc[:4].mean()
    jfair = bps * roe3 / COE if k != "Broker" else float("nan")
    rows.append(dict(ticker=t, kind=k, px=px, pb=px / bps, pe=px * q.shares_outstanding.iloc[0] / q.net_income.iloc[:4].sum(),
                     roe1=100 * roe1, roe3=100 * roe3, roe_fair=jfair, roe_up=100 * (jfair / px - 1),
                     hist_fair=scan.fair[t], hist_up=scan.upside[t], z=scan.z[t], rev_g=scan.rev_g[t]))
df = pd.DataFrame(rows).sort_values(["kind", "roe_up"], ascending=[True, False])
pd.set_option("display.width", 200)
fmt = dict(px="{:.2f}".format, pb="{:.2f}".format, pe="{:.1f}".format, roe1="{:.1f}%".format, roe3="{:.1f}%".format,
           roe_fair="{:.2f}".format, roe_up="{:+.0f}%".format, hist_fair="{:.2f}".format, hist_up="{:+.0f}%".format,
           z="{:+.2f}".format, rev_g="{:+.0f}%".format)
print(f"insurers {len(df)}  COE {COE:.0%}  justified P/B = 3y ROE / COE")
print(df.to_string(index=False, formatters=fmt, na_rep="-"))
