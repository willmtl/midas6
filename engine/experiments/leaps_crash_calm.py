"""~2-year calls on point-in-time top-100 names that crashed (adj close `dd` below its 1y high on any of the last 60
sessions) and then went calm (20d realized vol <= its 1y median) = leaps_buy.trades(lowvol="60d"), 730 DTE, sold at the
bid with 180 days left. Control: same calls bought on the crash itself (no calm filter); shares over the same days.
  deck-stack exec backend -- python -m engine.experiments.leaps_crash_calm [dd list=0.3,0.4] [strikes=k1.1,k1.2,k1.3 or d0.5] [exits=all of EXITS] [fill=ask or mid]
Exits: 180 days left, held to expiry (intrinsic), +tp / -20% on the bid (else 180 days left), +100..500% with no stop,
managed: half off at +100% (rest to expiry), trailing 30% below the best bid once it has doubled;
roll: at 180 days left, below the 1y high, into a new 2-year call (roll/newhigh also sells at the 1y high);
m45/tp50: 45-day calls sold at each month end or at +50%, rolled the next session while below the 1y high, stock back at its 1y high.
Best high: the best bid within the hold vs the cost; hit x = the bid reached +x before -20%, reach x = ever reached +x (expiry path)."""
import os
import sys
import numpy as np
import pandas as pd
from engine import data
from engine.experiments import leaps_dip
from engine.experiments.leaps_buy import portfolio_long, trades
from engine.experiments.leaps_dip import START, load_top, portfolio, stats

EXITS = {"dte180": (180, 0, 0, False), "expiry": (0, 0, 0, False), "newhigh": (180, 0, 0, True), "trail30": (0, 0, 0, False, 0.3),
         "roll": (180, 0, 0, False, 0, True), "roll/newhigh": (180, 0, 0, True, 0, True),
         "m45/tp50": (0, 0.5, 0, False, 0, True, True, 45),   # 45-DTE calls rolled at each month end or at +50%
         "half100": [(0, 1, 0, False), (0, 0, 0, False)],   # two half tranches: one sold at +100%, one held to expiry
         **{f"tp{x:g}/sl20": (180, x / 100, 0.2, False) for x in (10, 20, 30, 40)},
         **{f"tp{x:g}": (180, x / 100, 0, False) for x in (100, 200, 300, 500)}}   # (exit_dte, tp, sl, recover[, trail, roll, month_end, dte=730])

if __name__ == "__main__":
    from engine.experiments.income_etfs import total_return   # adj_close is split-only: benchmarks / parked cash with dividends
    qqq = total_return("QQQ")[0]
    qret = qqq.pct_change()
    sess = list(qqq.index[qqq.index >= START])
    leaps_dip.TOP, names = load_top(100)                              # in_top reads leaps_dip.TOP
    def has_bars(tk):
        try:
            return data.bars(tk) is not None
        except KeyError:                                              # Polygon returns no rows for the symbol
            print("no bars:", tk); return False
    names = [tk for tk in names if has_bars(tk)]
    both = lambda e: {**stats(e), **{f"{k} 21+": v for k, v in stats(e[e.index >= e.index[e.index < "2021"][-1]]).items() if k in ("cagr", "sharpe", "max_dd")}}   # 21+: base at the last 2020 close keeps day one
    def hit(t, x):
        r = t["val"] / t["cost"] - 1
        up, dn = r.index[r >= x], r.index[r <= -0.2]
        return len(up) > 0 and (len(dn) == 0 or up[0] < dn[0])
    res, log = {}, []
    arg = lambda i, d: [float(x) for x in (sys.argv[i] if len(sys.argv) > i else d).split(",")]
    fill = sys.argv[4] if len(sys.argv) > 4 else 'ask'
    exits = sys.argv[3].split(",") if len(sys.argv) > 3 else list(EXITS)
    for dd, ex in [(dd, ex) for dd in arg(1, "0.3,0.4") for ex in exits]:
        legs = EXITS[ex] if isinstance(EXITS[ex], list) else [EXITS[ex]]
        for sk in [("delta", 0.5) if x == "d0.5" else ("pct", float(x[1:]) - 1) for x in (sys.argv[2] if len(sys.argv) > 2 else "k1.1,k1.2,k1.3").split(",")]:
            for lv in (False, "60d"):
                tag = f"dd{dd:.0%} {'d0.5' if sk[0] == 'delta' else f'k{1 + sk[1]:g}'} {'crash+calm' if lv else 'crash'} {ex}" + (' mid' if fill == 'mid' else '')
                tr = [t | dict(w=1 / len(legs)) for leg in legs for tk in names for t in trades(tk, dd, sk, leg[0], leg[1], (leg[7:] or (730,))[0], lv, *leg[2:7], mid=fill == 'mid')]
                print(tag, len(tr), "trades", flush=True)
                if not tr:
                    continue
                rets = [t["val"].iloc[-1] / t["cost"] - 1 for t in tr]
                per = dict(trades=len(tr), win=np.mean([r > 0 for r in rets]), avg_ret=np.mean(rets), med_ret=np.median(rets),
                           days=np.mean([(t["exit"] - t["entry"]).days for t in tr]),
                           med_best=np.median([t["val"].max() / t["cost"] - 1 for t in tr]))
                if ex == "expiry":
                    per |= {f"hit{x:g}": np.mean([hit(t, x) for t in tr]) for x in (0.1, 0.2, 0.3, 0.4)}
                    per |= {f"reach{x:g}": np.mean([t["val"].max() >= (1 + x) * t["cost"] for t in tr]) for x in (1, 2, 3, 5)}
                for slots, lev, frac, park in ((10, 1, None, None), (10, 2, None, None), (10, np.inf, 0.05, qret), (10, np.inf, 0.1, qret)):
                    e = portfolio_long([dict(t) for t in tr], slots, sess, lev, frac, park)
                    res[f"{tag} " + (f"prem{frac:.0%}+QQQ" if frac else f"lev{lev}")] = both(e) | per
                sh = [dict(entry=t["entry"], exit=t["exit"], px=total_return(t["tk"])[0].reindex(sess).ffill()) for t in tr]   # foreign listings miss some US sessions
                res[f"{tag} SHARES same days"] = both(portfolio(sh, 10, sess, shares=True))
                log += [(tag, t["tk"], t["entry"].date(), t["exit"].date(), t["strike"], round(t["spot"], 2), t["cost"],
                         round(t["val"].iloc[-1], 2)) for t in tr]
    res["QQQ buy-hold"] = both(qqq.reindex(sess))
    pd.set_option("display.width", 250)
    print(pd.DataFrame(res).T.round(3).to_string())
    _dst = data.ROOT / "leaps_crash_calm_trades.csv"
    _tmp = str(_dst) + ".tmp"
    pd.DataFrame(log, columns="tag tk entry exit strike spot cost last".split()).to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
