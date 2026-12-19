"""Within the same drawdown episode, is it better to buy at -X% or to wait for an up candle / signal?
Episode: a close >= X% below the 252d high close; next episode only after a new 252d high.
Every entry rule on an episode exits at the same close (episode start + EXIT days), so only the entry price differs.
Signals must fire within WIN days of the start; a missed signal counts as cash (0%).
Run: deck-stack exec backend -- python dd_entry_timing.py
"""
import pandas as pd
import numpy as np
import yfinance as yf
from ha_crash_rebound_universe import TICKERS

WIN, EXIT = 63, 126
px = yf.download(TICKERS, start="1989-01-01", auto_adjust=True, progress=False, group_by="ticker")

rows = []
for t in TICKERS:
    d = px[t].dropna()
    if len(d) < 400:
        continue
    o, c = d.Open.values, d.Close.values
    hi = d.Close.rolling(252, min_periods=1).max().values
    dd = c / hi - 1
    chg = np.r_[0, c[1:] / c[:-1] - 1]
    ma20, ma50 = d.Close.rolling(20).mean().values, d.Close.rolling(50).mean().values
    dc = d.Close.diff()
    rsi = (100 - 100 / (1 + dc.clip(lower=0).ewm(alpha=1 / 14).mean() / (-dc.clip(upper=0)).ewm(alpha=1 / 14).mean())).values
    hc = (o + d.High.values + d.Low.values + c) / 4
    ho = np.empty(len(d)); ho[0] = (o[0] + c[0]) / 2
    for i in range(1, len(d)):
        ho[i] = (ho[i - 1] + hc[i - 1]) / 2
    g = hc > ho
    for X in (.15, .25):
        armed = True
        for s in range(260, len(d) - EXIT - 1):
            if dd[s] == 0:
                armed = True
            if not (armed and dd[s] <= -X):
                continue
            armed = False
            ex, w = c[s + EXIT], range(s, s + WIN)
            first = lambda cond: next((i for i in w if cond(i)), None)
            rules = {
                f"-X now": s,
                "-X then up day >=2%": first(lambda i: chg[i] >= .02),
                "-X then RSI<30 then up day >=2%": first(lambda i: chg[i] >= .02 and rsi[max(s, i - 5):i + 1].min() < 30),
                "-X then 2nd HA green": first(lambda i: i >= s + 1 and g[i] and g[i - 1] and not g[i - 2]),
                "-X then close > 20d MA": first(lambda i: c[i] > ma20[i]),
                "-X then close > 50d MA": first(lambda i: c[i] > ma50[i]),
                "-X-10 deeper": first(lambda i: dd[i] <= -X - .10),
            }
            base = o[s + 1]
            for name, i in rules.items():
                r = ex / o[i + 1] - 1 if i is not None else None
                rows.append((X, name, t, d.index[s].year, r, None if i is None else o[i + 1] / base - 1, s))
            # limit order 10pp deeper; if it never fills within WIN, buy anyway at the end of the window
            i = rules["-X-10 deeper"]
            i = s + WIN if i is None else i
            rows.append((X, "-X-10 deeper, else buy at day 63", t, d.index[s].year, ex / o[i + 1] - 1, o[i + 1] / base - 1, s))
            # thirds at -X, -X-10, -X-20; unfilled thirds stay cash
            parts = [s, rules["-X-10 deeper"], first(lambda i: dd[i] <= -X - .20)]
            rows.append((X, "thirds -X/-X-10/-X-20", t, d.index[s].year,
                         sum(ex / o[i + 1] - 1 for i in parts if i is not None) / 3, None, s))

r = pd.DataFrame(rows, columns=["X", "rule", "t", "yr", "ret", "px_vs_now", "s"])
order = list(dict.fromkeys(r.rule))
for X in (.15, .25):
    for lab, sub in [("1990+", r), ("1990-2009", r[r.yr < 2010]), ("2010+", r[r.yr >= 2010])]:
        sub = sub[sub.X == X]
        print(f"\n-X = -{X*100:.0f}%, {lab}: {sub[sub.rule == '-X now'].shape[0]} episodes, exit = start + {EXIT}d close")
        print(f"{'rule':<34}{'fired%':>7}{'mean%':>7}{'med%':>7}{'win%':>6}{'p5%':>7}{'entry vs now%':>14}")
        for name in order:
            q = sub[sub.rule == name]
            f = q.ret.notna()
            ret = q.ret.fillna(0)  # missed = cash
            print(f"{name:<34}{f.mean()*100:>7.0f}{ret.mean()*100:>7.1f}{ret.median()*100:>7.1f}{(ret > 0).mean()*100:>6.0f}"
                  f"{ret.quantile(.05)*100:>7.1f}{q.px_vs_now.mean()*100:>14.1f}")

# waiting 10pp deeper: split episodes by whether the deeper level was hit, compare with buying at -X on the same episodes
for X in (.15, .25):
    w = r[r.X == X].pivot_table(index=["t", "s"], columns="rule", values=["ret", "px_vs_now"], aggfunc="first")
    hit = w.px_vs_now["-X-10 deeper"].notna()
    print(f"\n-X = -{X:.0%}: wait for -{X + .10:.0%} vs buy now, same episodes, exit start + {EXIT}d")
    print(f"{'episodes':<30}{'n':>6}{'now mean%':>11}{'now win%':>10}{'deeper mean%':>14}{'deeper win%':>13}")
    for lab, m in [("deeper level hit", hit), ("never hit (3 mo)", ~hit)]:
        now, deep = w.ret["-X now"][m], w.ret["-X-10 deeper, else buy at day 63"][m]
        print(f"{lab:<30}{m.sum():>6}{now.mean()*100:>11.1f}{(now > 0).mean()*100:>10.0f}{deep.mean()*100:>14.1f}{(deep > 0).mean()*100:>13.0f}")
    now, deep = w.ret["-X now"], w.ret["-X-10 deeper, else buy at day 63"]
    print(f"{'all (deeper else buy day 63)':<30}{len(w):>6}{now.mean()*100:>11.1f}{(now > 0).mean()*100:>10.0f}{deep.mean()*100:>14.1f}{(deep > 0).mean()*100:>13.0f}")
