import datetime as dt
from engine import data
df = data._theta_call(lambda c: data._chain_frame(c.option_history_eod(symbol="XSP", expiration="*", max_dte=60, start_date=dt.date(2020, 3, 2), end_date=dt.date(2020, 3, 6))), "XSP probe")
print(None if df is None else (len(df), list(df.columns), df.head(3).to_string()))
