"""Which ThetaData endpoints does THETADATA_API_KEY reach? One call each; prints OK/rows or the error code."""
import os, re, datetime as dt
from engine.theta_rest import ThetaClient  # through the shared Theta Terminal: a direct login kicks its session

c = ThetaClient(api_key=os.environ["THETADATA_API_KEY"])
d = dt.date(2024, 6, 3)
for name, f in [("option_flat_file_eod (bulk options)", lambda: c.option_flat_file_eod(d)),
                ("stock_flat_file_eod (bulk stocks)", lambda: c.stock_flat_file_eod(d)),
                ("stock_history_ohlc 1m (intraday stock bars)", lambda: c.stock_history_ohlc("SPY", interval="1m", date=d)),
                ("option_history_quote (intraday option quotes)", lambda: c.option_history_quote(symbol="SPY", expiration=dt.date(2024, 6, 21), strike="530", right="call", start_date=d, end_date=d)),
                ("option_history_greeks_eod (current tier)", lambda: c.option_history_greeks_eod(symbol="SPY", expiration="*", start_date=d, end_date=d, max_dte=10, strike_range=2))]:
    try:
        print(f"{name:48} OK {len(f().to_pandas())} rows", flush=True)
    except Exception as x:
        print(f"{name:48} FAIL", *(re.findall(r"StatusCode\.\w+|details = \"[^\"]{0,80}", str(x)) or [str(x)[:90]]), flush=True)
