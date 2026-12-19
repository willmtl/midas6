"""~2-year calls on point-in-time top-100 names that crashed (adj close `dd` below its 1y high on any of the last 60
sessions) and then went calm (20d realized vol <= its 1y median) = leaps_buy.trades(lowvol="60d"), 730 DTE, sold at the
bid with 180 days left. Control: same calls bought on the crash itself (no calm filter); shares over the same days.
  deck-stack exec backend -- python -m engine.experiments.leaps_crash_calm [dd list=0.3,0.4] [strikes=k1.1,k1.2,k1.3 or d0.5]"""
import sys
import numpy as np
import pandas as pd
from engine import data
from engine.experiments import leaps_dip
from engine.experiments.leaps_buy import portfolio_long, trades
from engine.experiments.leaps_dip import START, load_top, portfolio, stats

if __name__ == "__main__":
    qqq = data.bars("QQQ").adj_close
    qret = qqq.pct_change()
    sess = list(qqq.index[qqq.index >= START])
    leaps_dip.TOP, names = load_top(100)                              # in_top reads leaps_dip.TOP
    def has_bars(tk):
        try:
            return data.bars(tk) is not None
        except KeyError:                                              # Polygon returns no rows for the symbol
            print("no bars:", tk); return False
    names = [tk for tk in names if has_bars(tk)]
    both = lambda e: {**stats(e), **{f"{k} 21+": v for k, v in stats(e[e.index >= "2021"]).items() if k in ("cagr", "sharpe", "max_dd")}}
    res, log = {}, []
    for dd in [float(x) for x in (sys.argv[1] if len(sys.argv) > 1 else "0.3,0.4").split(",")]:
        for sk in [("delta", 0.5) if x == "d0.5" else ("pct", float(x[1:]) - 1) for x in (sys.argv[2] if len(sys.argv) > 2 else "k1.1,k1.2,k1.3").split(",")]:
            for lv in (False, "60d"):
                tag = f"dd{dd:.0%} {'d0.5' if sk[0] == 'delta' else f'k{1 + sk[1]:.1f}'} {'crash+calm' if lv else 'crash'}"
                tr = [t for tk in names for t in trades(tk, dd, sk, 180, 0.0, 730, lv)]
                print(tag, len(tr), "trades", flush=True)
                if not tr:
                    continue
                rets = [t["val"].iloc[-1] / t["cost"] - 1 for t in tr]
                per = dict(trades=len(tr), win=np.mean([r > 0 for r in rets]), avg_ret=np.mean(rets), med_ret=np.median(rets),
                           days=np.mean([(t["exit"] - t["entry"]).days for t in tr]))
                for slots, lev, frac, park in ((10, 1, None, None), (10, 2, None, None), (10, np.inf, 0.05, qret), (10, np.inf, 0.1, qret)):
                    e = portfolio_long([dict(t) for t in tr], slots, sess, lev, frac, park)
                    res[f"{tag} " + (f"prem{frac:.0%}+QQQ" if frac else f"lev{lev}")] = both(e) | per
                sh = [dict(entry=t["entry"], exit=t["exit"], px=data.bars(t["tk"]).adj_close.reindex(sess).ffill()) for t in tr]   # foreign listings miss some US sessions
                res[f"{tag} SHARES same days"] = both(portfolio(sh, 10, sess, shares=True))
                log += [(tag, t["tk"], t["entry"].date(), t["exit"].date(), t["strike"], round(t["spot"], 2), t["cost"],
                         round(t["val"].iloc[-1], 2)) for t in tr]
    res["QQQ buy-hold"] = both(qqq.reindex(sess))
    pd.set_option("display.width", 250)
    print(pd.DataFrame(res).T.round(3).to_string())
    pd.DataFrame(log, columns="tag tk entry exit strike spot cost last".split()).to_csv(data.ROOT / "leaps_crash_calm_trades.csv", index=False)
