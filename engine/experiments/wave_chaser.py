"""SPY wave chaser (video zzLYYoVRQ-Y, same channel as volume_reverter: 2004-2025, ~10 trades/yr, +0.41%/trade, PF 1.55,
62% win, max DD 13.3%, 17 of 21 years up, worst 2015 -1.9%, '20.7% exposure-adjusted return'). Rule: close above the close
15 bars ago and below the close 10 bars ago, buy next open; target entry + 2.5 x ATR(14), stop entry - 5 x ATR(14),
else out at the open after 5 bars. Simulator and stats from volume_reverter (split-adjusted, no costs, cash 0).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/wave_chaser.py"""
import pandas as pd
from engine import data
from engine.experiments.volume_reverter import run, summary

if __name__ == "__main__":
    lines = [__doc__.split("\n")[0], ""]
    for tk in ("SPY", "QQQ", "IWM", "DIA"):
        b = data.bars(tk, "2004-01-01")
        b = b[b.index <= "2026-11-30"].copy()
        f = b.adj_close / b.close
        b[["open", "high", "low", "close"]] = b[["open", "high", "low", "close"]].mul(f, axis=0)
        c = b.close
        sig = ((c > c.shift(15)) & (c < c.shift(10))).values
        for stop in (5, None):
            t = run(b, sig=sig, stop=stop)
            lines.append(summary(t, b, f"{tk} stop {stop or 'none'}"))
            if tk == "SPY" and stop:
                spy = t
            for era, lo, hi in (("2004-14", "2004", "2015"), ("2015-26", "2015", "2027")):
                lines.append(summary(t[(t.date >= lo) & (t.date < hi)], b[(b.index >= lo) & (b.index < hi)], f"   {era}"))
    yr = spy.groupby(spy.date.dt.year).ret.apply(lambda r: (1 + r).prod() - 1) * 100
    lines += ["", "SPY stop 5, by year (%) and trades", pd.DataFrame({"ret": yr.round(1), "n": spy.groupby(spy.date.dt.year).size()}).to_string()]
    txt = "\n".join(lines)
    print(txt)
    open("engine/reports/wave_chaser.txt", "w").write(txt + "\n")
