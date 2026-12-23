"""SPY volume reverter (video II_NU7lTSWw: 2004-01..2025-01, 221 trades, +0.8%/trade, PF 1.55, win 62.9%, 8.3% CAGR at
20.3% exposure, max DD 15.7%, one down year). Rule: volume < its 5-day mean and close = lowest close of the last 5 days,
buy next open; sell at entry + 2.5 x ATR(14) (limit, filled at max(target, open) on a gap up) or at the next open after
5 bars. Price only (no dividends, cash earns 0), no costs (the video's commission is ~0.5c/share). Also on QQQ, IWM, DIA,
and with volume filter off. Tails: by year, without the best 5% of trades, halves.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/volume_reverter.py"""
import numpy as np
import pandas as pd
from engine import data


def run(b, use_vol=True, sig=None, stop=None):
    """sig: own signal array (default the volume reverter); stop: ATR multiple for a stop below entry (filled at
    min(stop, open) on a gap down; on a day touching both, the stop is assumed first)."""
    o, h, l, c, v = (b[k].values for k in ("open", "high", "low", "close", "volume"))
    tr = np.maximum(h - l, np.maximum(abs(h - np.roll(c, 1)), abs(l - np.roll(c, 1))))
    atr = pd.Series(tr).rolling(14).mean().values
    if sig is None:
        low5 = pd.Series(c).rolling(5).min().values
        vma = pd.Series(v).rolling(5).mean().values
        sig = (c <= low5) & ((v < vma) if use_vol else True)
    sig = sig & ~np.isnan(atr)
    out, i, n = [], 15, len(c)
    while i < n - 1:
        if not sig[i]:
            i += 1
            continue
        e = i + 1
        px, tgt = o[e], o[e] + 2.5 * atr[i]
        sl = o[e] - stop * atr[i] if stop else -np.inf
        x, xp = None, None
        for k in range(e, min(e + 5, n)):
            if l[k] <= sl:
                x, xp = k, min(sl, o[k])
                break
            if k > e and o[k] >= tgt:
                x, xp = k, o[k]
                break
            if h[k] >= tgt:
                x, xp = k, tgt
                break
        if x is None:
            x = min(e + 5, n - 1)
            xp = o[x]
        out.append(dict(date=b.index[e], ret=xp / px - 1, days=x - e + 1))
        i = x
    return pd.DataFrame(out)


def summary(t, b, label):
    if t.empty:
        return f"  {label}: no trades"
    r = t.ret
    years = (b.index[-1] - b.index[0]).days / 365.25
    eq = (1 + r).cumprod()
    cagr = eq.iloc[-1] ** (1 / years) - 1
    k = max(1, len(r) // 20)
    ex = (1 + r.sort_values().iloc[:-k]).prod() ** (1 / years) - 1
    pf = r[r > 0].sum() / -r[r < 0].sum()
    bh = (b.close.iloc[-1] / b.close.iloc[0]) ** (1 / years) - 1
    expo = t.days.sum() / len(b)
    return (f"  {label:<22} n {len(r):4d} mean {r.mean()*100:+.2f}% median {r.median()*100:+.2f}% win {(r>0).mean()*100:3.0f}% "
            f"PF {pf:4.2f} CAGR {cagr*100:+5.1f}% w/o best 5% {ex*100:+5.1f}% DD {(eq/eq.cummax()-1).min()*100:5.1f}% "
            f"exposure {expo*100:3.0f}% | buy-hold {bh*100:+5.1f}%")


if __name__ == "__main__":
    lines = [__doc__.split("\n")[0], ""]
    for tk in ("SPY", "QQQ", "IWM", "DIA"):
        b = data.bars(tk, "2004-01-01")
        b = b[b.index <= "2026-11-30"].copy()
        f = b.adj_close / b.close   # split-adjust (IWM 2:1 in 2005)
        b[["open", "high", "low", "close"]] = b[["open", "high", "low", "close"]].mul(f, axis=0)
        b["volume"] = b.volume / f
        if tk == "SPY":
            r5 = b.open.shift(-6) / b.open.shift(-1) - 1
            lines.append(f"SPY bars {b.index[0]:%Y-%m-%d}..{b.index[-1]:%Y-%m-%d}; any-day 5-bar hold mean {r5.mean()*100:+.2f}% "
                         f"median {r5.median()*100:+.2f}% win {(r5 > 0).mean()*100:.0f}%")
        for use_vol in (True, False):
            t = run(b, use_vol)
            lab = f"{tk} {'vol filter' if use_vol else 'no vol filter'}"
            lines.append(summary(t, b, lab))
            if tk == "SPY" and use_vol:
                spy = t
            for era, lo, hi in (("2004-14", "2004", "2015"), ("2015-26", "2015", "2027")):
                lines.append(summary(t[(t.date >= lo) & (t.date < hi)], b[(b.index >= lo) & (b.index < hi)], f"   {era}"))
    yr = spy.groupby(spy.date.dt.year).ret.apply(lambda r: (1 + r).prod() - 1) * 100
    lines += ["", "SPY vol filter, by year (%) and trades", (pd.DataFrame({"ret": yr.round(1), "n": spy.groupby(spy.date.dt.year).size()})).to_string()]
    txt = "\n".join(lines)
    print(txt)
    open("engine/reports/volume_reverter.txt", "w").write(txt + "\n")
