"""TradingView bars, fetched by the Node `tv` service (tv/tv_fetch.js, @mathieuc/tradingview with the paid session
from the root .env: TV_SESSION, TV_SIGNATURE) into engine/.cache/tv. Fetch first, from the repo root:
  deck-stack exec tv -- /repo/tv/tv_fetch.js NASDAQ:AAPL W 500        (symbol, timeframe D/W/60/5..., bars)
then read here: tv.bars("NASDAQ:AAPL", "W")."""
import json
import re
import pandas as pd
from pathlib import Path

DIR = Path(__file__).parent / ".cache" / "tv"                         # TV_OUT in docker-compose.yml


def bars(symbol, timeframe="D"):
    f = DIR / f"{re.sub('[^A-Za-z0-9]', '_', symbol)}_{timeframe}.json"
    if not f.exists():
        raise FileNotFoundError(f"{f}: run  deck-stack exec tv -- /repo/tv/tv_fetch.js {symbol} {timeframe} <bars>")
    df = pd.DataFrame(json.loads(f.read_text())["bars"])
    return df.assign(time=pd.to_datetime(df.time, unit="s")).set_index("time").drop(columns="date")
