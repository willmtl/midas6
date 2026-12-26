"""One SEC request: company_tickers_exchange.json (current ticker -> exchange) -> engine/.cache/sec_xbrl/company_tickers_exchange.parquet.
Used as the Nasdaq-listed filter of the Nasdaq-100 proxy (current listing only: survivorship / exchange-switch bias)."""
import time, requests, pandas as pd
r = requests.get('https://www.sec.gov/files/company_tickers_exchange.json',
                 headers={'User-Agent': 'rotation research william2@webisoft.com'}, timeout=60); time.sleep(0.35)
j = r.json(); df = pd.DataFrame(j['data'], columns=j['fields'])
df.to_parquet('engine/.cache/sec_xbrl/company_tickers_exchange.parquet', index=False)
print(df.shape, df.exchange.value_counts().to_dict())
