"""Larry Williams volatility breakout (video 0y8yBvqJyXU, NQ futures 5m, 2021-10..2026-11: buy stop at the open + 0.5 x
yesterday's range, sell stop at the open - 0.5 x range, stop at the opposite level, out at the close; 946 trades, 54% win,
PF 1.29, every year 2022-26 profitable, PF 1.28-1.29 for multipliers 0.4-0.7, max DD 2,283 NQ points).
QQQ and SPY regular-session 5m bars (orb.bars5 cache) 2017-2026. Range = yesterday's RTH high - low. One trade a day: the
first trigger hit (fill at the trigger, or the bar open on a gap through); a bar touching both triggers counts as a full
stop-out (conservative). Stop fills at the level or the bar open past it; else out at the 15:55 bar close. 1 bp a side.
Returns in % of price, 1x. Tails: halves, w/o best 5% of days, by year, long vs short.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/larry_breakout.py"""
import numpy as np
import pandas as pd
from engine.experiments.orb import bars5

COST = 1e-4


def trades(b, k):
    out = []
    days = list(b.groupby(b.index.date))
    for (_, y), (d, x) in zip(days[:-1], days[1:]):
        R = y.high.max() - y.low.min()
        o, h, l, c = x.open.values, x.high.values, x.low.values, x.close.values
        up, dn = o[0] + k * R, o[0] - k * R
        side = px = None
        for i in range(len(o)):
            if side is None:
                hu, hd = h[i] >= up, l[i] <= dn
                if hu and hd:
                    out.append(dict(date=d, side="both", ret=-(up - dn) / o[0] - 2 * COST))
                    break
                if hu or hd:
                    side, px, stop = (1, max(up, o[i]), dn) if hu else (-1, min(dn, o[i]), up)
                    if (side == 1 and l[i] <= stop and i > 0 and False):
                        pass
                    continue
            else:
                if (side == 1 and l[i] <= stop) or (side == -1 and h[i] >= stop):
                    xp = min(stop, o[i]) if side == 1 else max(stop, o[i])
                    out.append(dict(date=d, side="long" if side == 1 else "short", ret=side * (xp / px - 1) - 2 * COST))
                    break
        else:
            if side is not None:
                out.append(dict(date=d, side="long" if side == 1 else "short", ret=side * (c[-1] / px - 1) - 2 * COST))
    return pd.DataFrame(out)


def line(t, n_days, label):
    if len(t) < 10:
        return f"  {label:<18} n {len(t)}"
    r = t.ret
    g = r[r > 0].sum() / -r[r < 0].sum()
    k = max(1, len(r) // 20)
    eq = (1 + r).cumprod()
    yrs = n_days / 252
    return (f"  {label:<18} n {len(r):5d} mean {r.mean()*1e4:+6.1f}bp win {(r>0).mean()*100:3.0f}% PF {g:4.2f} "
            f"CAGR {(eq.iloc[-1] ** (1/yrs) - 1)*100:+5.1f}% w/o best 5% {(r.sort_values().iloc[:-k].add(1).prod() ** (1/yrs) - 1)*100:+5.1f}% "
            f"DD {(eq/eq.cummax()-1).min()*100:5.1f}% Sharpe {r.sum()/n_days / (r.std()*np.sqrt(len(r)/n_days)) * np.sqrt(252):+.2f}")


if __name__ == "__main__":
    lines = [__doc__.split("\n")[0], ""]
    for tk in ("QQQ", "SPY"):
        b = bars5(tk)
        nd = b.index.normalize().nunique()
        lines.append(f"{tk} 5m bars {b.index[0]:%Y-%m-%d}..{b.index[-1]:%Y-%m-%d}, {nd} sessions")
        for k in (0.4, 0.5, 0.6, 0.7):
            t = trades(b, k)
            t["date"] = pd.to_datetime(t.date)
            lines.append(line(t, nd, f"k {k}"))
            if k == 0.5:
                t5 = t
                for era, lo, hi in (("2017-21", "2017", "2022"), ("2022+", "2022", "2027"), ("video 2021-10+", "2021-10", "2027")):
                    s = t[(t.date >= lo) & (t.date < hi)]
                    lines.append(line(s, b[(b.index >= lo) & (b.index < hi)].index.normalize().nunique(), f"   {era}"))
                for sd in ("long", "short", "both"):
                    lines.append(line(t[t.side == sd], nd, f"   {sd}"))
        yr = t5.groupby(t5.date.dt.year).ret.agg(["size", "sum"])
        lines += [f"  {tk} k 0.5 by year: " + "  ".join(f"{y} {s*100:+.1f}%" for y, s in yr["sum"].items()), ""]
    txt = "\n".join(lines)
    print(txt)
    open("engine/reports/larry_breakout.txt", "w").write(txt + "\n")
