#!/usr/bin/env python3
"""BUYBACK SCAN (user: "find stocks that are buying back their stock or announced a buyback not completed").
Source: SEC XBRL frames (all filers, one request per tag/period):
  remaining = StockRepurchaseProgramRemainingAuthorizedRepurchaseAmount1, latest quarter-end instant per company
              (announced program, not completed: $ still authorized)
  bought    = PaymentsForRepurchaseOfCommonStock, CY2025 full year + latest reported 3-month quarter
Market cap = dei shares outstanding x EODHD last close (bulk). Ranks by remaining / market cap.
shortcut: only ~500 filers tag the remaining amount in XBRL; programs announced only in an 8-K/press release are missed.
Run: deck-stack exec backend -- python -u buyback_scan.py   (writes buyback_scan.csv)"""
import os, json, time, urllib.request
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django; django.setup()
import pandas as pd
from api.tasks import _eodhd_get

UA = {"User-Agent": "rotation-research william2@webisoft.com"}
QI = ["CY2026Q3I", "CY2026Q2I", "CY2026Q1I", "CY2025Q4I"]


def get(url):
    time.sleep(0.15)  # SEC fair access < 10 req/s
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.load(r)


def frame(tag, unit, per, ns="us-gaap"):
    try:
        d = pd.DataFrame(get(f"https://data.sec.gov/api/xbrl/frames/{ns}/{tag}/{unit}/{per}.json")["data"])
    except Exception:
        return pd.DataFrame(columns=["cik", "entityName", "end", "val"])
    return d[["cik", "entityName", "end", "val"]]


def latest(tag, unit, pers, ns="us-gaap"):
    d = pd.concat([frame(tag, unit, p, ns) for p in pers])  # newest period first, keep first per company
    return d.drop_duplicates("cik").set_index("cik")


rem = latest("StockRepurchaseProgramRemainingAuthorizedRepurchaseAmount1", "USD", QI)
rem = rem[(rem.val > 0) & (rem.end >= "2026-01-01")]
q = latest("PaymentsForRepurchaseOfCommonStock", "USD", ["CY2026Q3", "CY2026Q2", "CY2026Q1"])
y = frame("PaymentsForRepurchaseOfCommonStock", "USD", "CY2025").set_index("cik")
sh = latest("EntityCommonStockSharesOutstanding", "shares", QI, ns="dei")

tk = pd.DataFrame(get("https://www.sec.gov/files/company_tickers.json").values()).drop_duplicates("cik_str").set_index("cik_str")
px = {r["code"]: r["close"] for r in (_eodhd_get("eod-bulk-last-day/US") or [])}

d = pd.DataFrame({"name": rem.entityName, "as_of": rem.end, "remaining": rem.val})
d["ticker"] = tk.ticker.reindex(d.index)
d["bought_2025"] = y.val.reindex(d.index)
d["bought_last_q"], d["q_end"] = q.val.reindex(d.index), q.end.reindex(d.index)
d["mcap"] = sh.val.reindex(d.index) * d.ticker.map(px)
d["remaining_pct_mcap"] = 100 * d.remaining / d.mcap
d["bought_2025_pct_mcap"] = 100 * d.bought_2025 / d.mcap
d = d.dropna(subset=["ticker"]).sort_values("remaining_pct_mcap", ascending=False)
_dst = os.path.join(os.path.dirname(os.path.abspath(__file__)), "buyback_scan.csv")
_tmp = str(_dst) + ".tmp"
d.to_csv(_tmp, index_label="cik")
os.replace(_tmp, _dst)

pd.set_option("display.width", 220)
show = d[(d.mcap > 1e9) & (d.bought_2025 > 0)].copy()  # real companies still buying
for c in ["remaining", "bought_2025", "bought_last_q", "mcap"]:
    show[c] = (show[c] / 1e6).round(0)
print(f"{len(d)} companies with open authorization, {len(show)} with mcap > $1B and 2025 buybacks ($M):")
print(show[["ticker", "name", "as_of", "remaining", "bought_2025", "bought_last_q", "mcap", "remaining_pct_mcap",
            "bought_2025_pct_mcap"]].head(40).round(1).to_string())
