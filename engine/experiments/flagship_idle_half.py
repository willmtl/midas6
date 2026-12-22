"""Flagship pullback months (exposure 0.5): the idle half in cash (official), SPY, QQQ, or full basket (no pullback
rule). Book = exposure x basket_ret + (1 - exposure) x X; basket_ret in flagship_history is the unscaled basket. Cash
earns 0 as in the official book."""
import json
import pandas as pd
from engine import data
from engine.metrics import stats

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
h = pd.DataFrame(M).set_index(pd.to_datetime([m["date"] for m in M]))[["exposure", "basket_ret", "spy_ret", "qqq_ret"]].astype(float)
print(f"months {len(h)}, pullback months {(h.exposure < 1).sum()}; basket in pullback months {h.basket_ret[h.exposure < 1].mean():+.4f}, "
      f"SPY {h.spy_ret[h.exposure < 1].mean():+.4f}, QQQ {h.qqq_ret[h.exposure < 1].mean():+.4f}")
B = {"cash (official)": 0, "SPY": h.spy_ret, "QQQ": h.qqq_ret, "full basket": h.basket_ret}
for per, sl in (("all", slice(None)), ("2016-2020", slice(None, "2020-12-31")), ("2021+", slice("2021-01-01", None))):
    for nm, x in B.items():
        z = (h.exposure * h.basket_ret + (1 - h.exposure) * x)[sl]
        # base 1.0 a month before the first return: stats() measures from the first level, keep month one
        st = stats(pd.concat([pd.Series(1.0, [z.index[0] - pd.DateOffset(months=1)]), (1 + z).cumprod()]))
        print(f"  {per:9} idle in {nm:16} CAGR {st['cagr']:+.1%} Sharpe {z.mean() / z.std() * 12 ** .5:.2f} DD {st['max_dd']:+.1%}")
