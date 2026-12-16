"""When does the CPI-day short QQQ straddle (wheel_ideas_batch3 evcal, sell ~7d ATM straddle at the prior close, buy back at
the release-day close, bid/ask) make money? Splits per CPI event by:
  surprise  headline / core CPI MoM minus its prior 3-month mean (no consensus data: a naive "expected"; FRED latest
            vintage, revised, so the number seen on the day differed slightly); release month M = reference month M-1
  move      QQQ close-to-close on the day vs the implied move (straddle mid / spot)
  regime    YoY headline CPI, the 7d ATM IV level, the 7d/21d IV ratio
Input: engine/reports/wheel_event_cal.csv (from evcal), engine/reports/fred_CPIAUCSL.csv / fred_CPILFESL.csv (curl'd).
  deck-stack exec backend -- python -m engine.experiments.cpi_straddle_why"""
import numpy as np
import pandas as pd

R = "engine/reports/"


def cpi(series):
    c = pd.read_csv(R + f"fred_{series}.csv", index_col=0, parse_dates=True).iloc[:, 0]
    m = c.pct_change()
    return pd.DataFrame({"mom": m, "surp": m - m.shift(1).rolling(3).mean(), "yoy": c.pct_change(12)})


def line(name, g):
    x = g.short_x
    t = x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 1 else np.nan
    print(f"  {name:34s} n {len(g):3d} mean {x.mean() * 100:+.3f}% t {t:+.2f} hit {(x > 0).mean() * 100:3.0f}% "
          f"|QQQ move| {g.ret.abs().mean() * 100:.2f}% implied {g.im.mean() * 100:.2f}%")


def main():
    r = pd.read_csv(R + "wheel_event_cal.csv", parse_dates=["ev"])
    c0 = r[r.kind == "CTRL"]
    if len(c0):
        print("Placebo: same one-night short straddle on every non-FOMC/CPI session")
        line("control nights", c0)
        q = pd.qcut(c0.ivn, 3, labels=["low", "mid", "high"])
        for lab in q.cat.categories:
            line(f"control 7d IV {lab}", c0[q == lab])
    r = r[r.kind != "CTRL"].copy()
    r["rich"] = r.ratio > r.ratio.expanding().median().shift(1)        # FOMC + CPI events only, as in evcal
    r = r[r.kind == "CPI"].copy()
    ref = (r.ev.dt.to_period("M") - 1).dt.to_timestamp()
    for s, tag in (("CPIAUCSL", "h"), ("CPILFESL", "c")):
        c = cpi(s).reindex(ref.values)
        for k in c:
            r[f"{tag}_{k}"] = c[k].values
    r["big"] = r.ret.abs() > r.im
    print(f"CPI events {len(r)} ({r.ev.min().date()}..{r.ev.max().date()}), short near straddle at bid/ask, % of spot")
    line("all", r)
    print("By the QQQ move vs the implied move (mechanical):")
    line("move inside implied", r[~r.big]); line("move outside implied", r[r.big])
    line("QQQ up on the day", r[r.ret > 0]); line("QQQ down on the day", r[r.ret <= 0])
    for tag, name in (("h", "headline"), ("c", "core")):
        print(f"By {name} surprise (MoM minus prior 3-month mean), terciles:")
        q = pd.qcut(r[f"{tag}_surp"], 3, labels=["cooler", "inline", "hotter"])
        for lab in q.cat.categories:
            line(f"{name} {lab}", r[q == lab])
        line(f"{name} above prior 3-month mean", r[r[f"{tag}_surp"] > 0]); line(f"{name} at/below it", r[r[f"{tag}_surp"] <= 0])
        print(f"  corr surprise vs P&L {r[f'{tag}_surp'].corr(r.short_x):+.2f}, |surprise| vs P&L {r[f'{tag}_surp'].abs().corr(r.short_x):+.2f}, "
              f"surprise vs QQQ ret {r[f'{tag}_surp'].corr(r.ret):+.2f}")
    print("By regime:")
    line("YoY headline >= 4%", r[r.h_yoy >= 0.04]); line("YoY headline < 4%", r[r.h_yoy < 0.04])
    q = pd.qcut(r.ivn, 3, labels=["low", "mid", "high"])
    for lab in q.cat.categories:
        line(f"7d IV {lab}", r[q == lab])
    line("rich 7d/21d", r[r.rich]); line("not rich 7d/21d", r[~r.rich])
    for y, g in r.groupby(r.ev.dt.year):
        line(str(y), g)
    print("Worst 6 events:")
    for _, x in r.nsmallest(6, "short_x").iterrows():
        print(f"  {x.ev.date()} P&L {x.short_x * 100:+.2f}% QQQ {x.ret * 100:+.2f}% implied {x.im * 100:.2f}% "
              f"headline MoM {x.h_mom * 100:+.2f} surprise {x.h_surp * 100:+.2f} core surprise {x.c_surp * 100:+.2f}")


if __name__ == "__main__":
    main()
