"""Item 15, quiet accumulation. Range compression: 20-session ATR / close in the bottom 20% of the name's own prior 252
sessions (live top-500, first signal per name per 21 sessions). Split by volume: rising = 10-day / 50-day average volume
> 1.2, falling = < 0.8. Questions: (1) does rising volume predict expansion (larger |21-session raw return| and higher
next-21 realized volatility relative to the compressed ATR) than falling volume; (2) is direction predictable (signed
21-session excess vs EW, and for rising volume, the sign split by the prior 20-session trend). Entry next close."""
import numpy as np, pandas as pd, ttt_common as C

P = C.panel()
c, h, l, v, live = P["close"], P["high"], P["low"], P["volume"], P["live"]
tr = pd.concat([h - l, (h - c.shift(1)).abs(), (l - c.shift(1)).abs()]).groupby(level=0).max().reindex(c.index)
atrp = tr.rolling(20).mean() / c
q20 = atrp.shift(1).rolling(252, min_periods=200).quantile(.2)
comp = (atrp <= q20) & live
vr = v.rolling(10).mean() / v.rolling(50).mean()
tr20 = c / c.shift(20) - 1
rv_fwd = P["ret"].rolling(21).std().shift(-22) * np.sqrt(252)      # realized vol over the 21 sessions after entry (d+2..d+22)
e = comp.stack(); e = e[e].reset_index(); e.columns = ["d", "t", "x"]
e = e[e.d >= C.IS[0]][["t", "d"]]
e = C.forward(P, e, horizons=())
e = C.first_per(e, 21)
col = {t: k for k, t in enumerate(c.columns)}; ci = e.t.map(col).values; ii = e.i.values
e["vr"], e["tr20"] = vr.values[ii, ci], tr20.values[ii, ci]
e["volx"] = rv_fwd.values[ii, ci] / (atrp.values[ii, ci] * np.sqrt(252) / 1.25)   # fwd realized vol / ATR-implied vol
e = C.forward(P, e[["t", "d", "vr", "tr20", "volx"]])
e = e[e.x63.notna()]
e["a21"] = e.r21.abs()
U, D = e[e.vr > 1.2], e[e.vr < .8]
rows = C.comp_rows(15, "rising - falling vol", U, D, ["a21", "volx", "x21", "x63"]) + \
    C.comp_rows(15, "rising vol: up-trend - down-trend", U[U.tr20 > 0], U[U.tr20 <= 0], ["x21"]) + \
    C.level_rows(15, "rising vol level", U, ["x21"]) + C.level_rows(15, "all compressed level", e, ["x21"])
R = C.judge(rows)
body = (f"Events: compressed {len(e)}, rising volume {len(U)}, falling volume {len(D)}.\n\n## Tests (monthly-clustered t)\n\n```\n" +
        R.round(3).to_string() + "\n```\n\n## Tails of 21-session excess\n\n```\n" +
        C.tails_table({"rising": U, "falling": D, "all": e}, "x21") + "\n```\n\n## Event books (21-session hold)\n\n" +
        C.book_table(P, {"rising vol": U, "falling vol": D}, 21) + "\n")
C.write("ttt_15_quiet_accumulation", __doc__, body)
