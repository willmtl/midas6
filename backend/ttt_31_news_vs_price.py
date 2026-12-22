"""Items 12, 13 and 31, earnings news versus price reaction (the only dated 'news' in the local data: core_newsitem is empty).
Events: EODHD earnings history for names in the PIT top 500 (2019+ members), live at the report, known timing only.
Surprise = EODHD surprise % (estimate as stored today, not verified point-in-time). Reaction window: BeforeMarket = close
before -> report-day close; AfterMarket = report-day close -> next close; reaction in excess of the EW universe.
Decision at the close ending the reaction window; entry at the NEXT close; forward excess vs EW.
12 bad-news immunity: misses (surprise < -2%) holding steady (reaction >= -1%) vs misses that fell (reaction <= -3%).
13 good-news rejection: beats (surprise > +2%) that fell (reaction <= -2%) vs beats that rose (reaction >= +2%), and the
   level of the rejected group. Primary 21 sessions for both.
31 expected vs observed: expected reaction = pooled OLS of reaction on surprise (clipped +-50%) fitted on events from
   earlier calendar months only (expanding); gap = reaction - expected, also scaled by the prior 60-session daily vol.
   Monthly quintiles of gap; Q5 - Q1 at 1/5/10/21/63 sessions. Categories: positive news + gain, negative + loss,
   neutral (|surprise| <= 2%) + large move (|reaction| > 5%) each vs all earnings events. Sector control not available
   (core_sector empty); market and volatility controlled via EW excess and the vol-scaled gap."""
import numpy as np, pandas as pd, ttt_common as C, ttt_earn_common as EC

P = C.panel()
E = EC.events(P)
vol = P["ret"].rolling(60, min_periods=40).std().shift(2) * 100           # known before the reaction window
col = {t: k for k, t in enumerate(P["cf"].columns)}
E["vol"] = vol.values[E.ri.values - 1, E.t.map(col).values]
E["spc"] = E.sp.clip(-50, 50)
E = E[E.d >= "2019-01-01"]
# expanding expected reaction
E["mon"] = E.d.dt.to_period("M")
exp = {}
for m in sorted(E.mon.unique()):
    past = E[(E.mon < m) & E.spc.notna()]
    if len(past) > 500:
        b = np.polyfit(past.spc, past.xreact, 1); exp[m] = b
E = E[E.mon.isin(exp) & E.spc.notna()].copy()
E["expct"] = [exp[m][0] * s + exp[m][1] for m, s in zip(E.mon, E.spc)]
E["gap"] = E.xreact - E.expct
E["gapz"] = E.gap / E.vol
ev = C.forward(P, E[["t", "d", "sp", "xreact", "gap", "gapz", "vol"]], horizons=(1, 5, 10, 21, 63))
ev = ev[(ev.d >= C.IS[0]) & ev.x63.notna()]
H = ["x1", "x5", "x10", "x21", "x63"]
# 12
miss = ev[ev.sp < -2]
A12, B12 = miss[miss.xreact >= -1], miss[miss.xreact <= -3]
R12 = C.judge(C.comp_rows(12, "miss steady - miss fell", A12, B12, ["x5", "x21", "x63"]) + C.comp_rows(12, "miss steady - all events", A12, ev, ["x21"]))
# 13
beat = ev[ev.sp > 2]
A13, B13 = beat[beat.xreact <= -2], beat[beat.xreact >= 2]
R13 = C.judge(C.comp_rows(13, "beat fell - beat rose", A13, B13, ["x5", "x21", "x63"]) + C.level_rows(13, "beat fell level", A13, ["x5", "x21", "x63"]))
# 31
rows = []
evm = ev.assign(d=ev.d.dt.to_period("M").dt.to_timestamp())        # quintiles within each calendar month of decision
for key in ["gap", "gapz"]:
    for h in H:
        rows.append(C.spread_row(31, f"{key} Q5-Q1 {h}", C.qspread(evm, key, h)))
cats = {"pos+gain": ev[(ev.sp > 2) & (ev.xreact > 2)], "neg+loss": ev[(ev.sp < -2) & (ev.xreact < -2)],
        "neutral+big up": ev[(ev.sp.abs() <= 2) & (ev.xreact > 5)], "neutral+big down": ev[(ev.sp.abs() <= 2) & (ev.xreact < -5)]}
for k, e in cats.items():
    rows += C.comp_rows(31, f"{k} - all", e, ev, ["x21"])
R31 = C.judge(rows)
slope = pd.Series({str(m): b[0] for m, b in exp.items()}).iloc[[0, len(exp) // 2, -1]]
def rep(name, doc, R, groups, h):
    body = (f"Earnings events (2020+, full 63-session window): {len(ev)}. Groups: " + ", ".join(f"{k} {len(v)}" for k, v in groups.items()) +
            "\n\n## Tests (excess %, monthly-clustered t)\n\n```\n" + R.round(3).to_string() + "\n```\n\n## Tails of 21-session excess\n\n```\n" +
            C.tails_table(groups, "x21") + f"\n```\n\n## Event books ({h}-session hold)\n\n" + C.book_table(P, groups, h) + "\n")
    C.write(name, doc, body)
rep("ttt_12_bad_news_immunity", __doc__, R12, {"miss steady": A12, "miss fell": B12}, 21)
rep("ttt_13_good_news_rejection", __doc__, R13, {"beat fell": A13, "beat rose": B13}, 21)
q = C.qspread(evm, "gap", "x21")
rep("ttt_31_news_vs_price", __doc__ + f"\n\nExpected-reaction slope (pct of reaction per pct of surprise), first/middle/last month: {slope.round(3).to_dict()}\n\n"
    "Mean monthly x21 by gap quintile (IS | OOS):\n```\n" + pd.DataFrame({"IS": q[C.IS[0]:C.IS[1]].mean(), "OOS": q[C.OOS[0]:].mean()}).round(2).T.to_string() + "\n```",
    R31, cats, 21)
