"""The flagship's own sector ranking traded as ETFs: equal-weight top-k ranked sector ETFs (k = 1/3/5/10, all_sectors
rank, same-month etf_ret), alone and as a 20/30% sleeve next to the official book (exposure x basket_ret). ETFs with no
etf_ret count as cash. Monthly Sharpe."""
import json
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
ix = pd.to_datetime([m["date"] for m in M])
off = pd.Series([m["exposure"] * m["basket_ret"] for m in M], ix)
spy = pd.Series([m["spy_ret"] for m in M], ix).astype(float)


def line(r):
    out = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        x = r[sl]
        st = stats(pd.concat([pd.Series([1.0], [x.index[0] - pd.DateOffset(months=1)]), (1 + x).cumprod()]))   # base one month earlier: month one counts
        out.append(f"{st['cagr'] * 100:6.1f} / {r[sl].mean() / r[sl].std() * np.sqrt(12):.2f} / {st['max_dd'] * 100:6.1f}")
    return " | ".join(out)


print("[all | 2016-2020 | 2021+] cagr / monthly sharpe / max dd (monthly)")
print(f"  {'official':24s} {line(off)}")
print(f"  {'SPY':24s} {line(spy)}  corr {off.corr(spy):+.2f}")
for k in (1, 3, 5, 10):
    e = pd.Series([np.mean([s.get("etf_ret") or 0 for s in sorted(m["all_sectors"], key=lambda s: s["rank"])[:k]]) for m in M], ix)
    print(f"  {f'top {k} ETFs':24s} {line(e)}  corr {off.corr(e):+.2f}")
    for g in (0.2, 0.3):
        print(f"  {f'official + {g:.0%} top {k}':24s} {line((1 - g) * off + g * e)}", flush=True)
