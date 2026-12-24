import datetime as dt, os, time
from engine.theta_rest import ThetaClient  # through the shared Theta Terminal: a direct login kicks its session
c = ThetaClient(api_key=os.environ["THETADATA_API_KEY"])
t = time.time()
try:
    df = c.option_history_open_interest(symbol="AAPL", expiration="*", max_dte=60, start_date=dt.date(2022, 3, 1),
                                        end_date=dt.date(2022, 3, 31))
except Exception as x:
    print("max_dte ERR", str(x)[:200])
    df = c.option_history_open_interest(symbol="AAPL", expiration="*", start_date=dt.date(2022, 3, 1),
                                        end_date=dt.date(2022, 3, 31))
print(df.shape, round(time.time() - t, 1), "s", df["timestamp"].dt.date().n_unique(), "days")
