"""Which EODHD endpoints does EODHD_API_KEY reach, and how far back does intraday go? One call each; prints rows/first timestamp or the HTTP error."""
import os, datetime as dt, requests

K = os.environ["EODHD_API_KEY"]
ts = lambda s: int(dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp())
for name, url, p in [
    ("intraday 1m SPY 2021-06", "intraday/SPY.US", dict(interval="1m", **{"from": ts("2021-06-01"), "to": ts("2021-06-03")})),
    ("intraday 5m SPY 2018-06", "intraday/SPY.US", dict(interval="5m", **{"from": ts("2018-06-01"), "to": ts("2018-06-08")})),
    ("intraday 1h AAPL 2020-03", "intraday/AAPL.US", dict(interval="1h", **{"from": ts("2020-03-02"), "to": ts("2020-03-31")})),
    ("US options EOD (marketplace)", "mp/unicornbay/options/eod", {"filter[underlying_symbol]": "AAPL", "page[limit]": 5}),
    ("short interest", "short-interest/AAPL.US", {}),
    ("news sentiment", "sentiments", dict(s="AAPL.US", **{"from": "2022-01-01", "to": "2022-01-31"})),
    ("insider transactions", "insider-transactions", dict(code="AAPL.US", limit=5)),
]:
    r = requests.get(f"https://eodhd.com/api/{url}", params=dict(api_token=K, fmt="json", **p), timeout=60)
    if r.ok:
        j = r.json()
        rows = j.get("data", j) if isinstance(j, dict) else j
        first = rows[0] if isinstance(rows, list) and rows else rows
        print(f"{name:30} OK {len(rows) if hasattr(rows, '__len__') else '?'} rows, first {str(first)[:110]}", flush=True)
    else:
        print(f"{name:30} HTTP {r.status_code} {r.text[:100]}", flush=True)
