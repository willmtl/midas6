import urllib.request, sys
for u in ["https://gamma-api.polymarket.com/markets?closed=true&limit=1",
          "https://clob.polymarket.com/time",
          "https://api.elections.kalshi.com/trade-api/v2/series/KXCPI",
          "https://history.deribit.com/api/v2/public/get_time",
          "https://www.binance.com/bapi/composite/v1/public/cms/article/catalog/list/query?catalogId=48&pageNo=1&pageSize=5"]:
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20)
        print(r.status, u, r.read(200))
    except Exception as e:
        print("ERR", u, e)
