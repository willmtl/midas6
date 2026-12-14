import json, os, urllib.request, pandas as pd
C = "AAPL MSFT AMZN GOOGL META NVDA TSLA BRK.B AVGO LLY JPM V UNH JNJ XOM WMT MA PG HD ORCL NFLX COST ABBV KO PEP BAC CVX PLTR AMD MRK".split()
def cap(tk, d):
    u = f"https://api.polygon.io/v3/reference/tickers/{tk}?date={d}&apiKey={os.environ['POLYGON_API_KEY']}"
    try: return json.load(urllib.request.urlopen(u, timeout=30))["results"].get("market_cap")
    except Exception: return None
rows = {d: {tk: cap(tk, d) for tk in C} for d in [f"{y}-{m}" for y in range(2020, 2027) for m in ("01-03", "07-01")]}
df = pd.DataFrame(rows)
top = {d: list(df[d].dropna().sort_values(ascending=False).index[:10]) for d in df}
for d, t in top.items(): print(d, " ".join(t))
print("ever top 10:", sorted(set(sum(top.values(), []))))
