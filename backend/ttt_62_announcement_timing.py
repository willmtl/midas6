"""Item 62, uncertain announcement times (stock-level part; the option-decision part needs chains). EODHD earnings events
for PIT top-500 names, live, 2020+. For events with a known BeforeMarket/AfterMarket stamp, recompute the reaction with
the WRONG assumption (window shifted by one session) and measure: absolute reaction error, sign flips, how often the
item-12/13 category (beat/miss x rose/fell/steady) changes, and the forward 21-session excess measured from the wrong
decision date. Also: share of events with no timing stamp per year, and whether 'the window with the larger absolute
excess move' recovers the true stamp (accuracy on known events), which would be the rule for filling unknown stamps."""
import numpy as np, pandas as pd, ttt_common as C, ttt_earn_common as EC

P = C.panel()
raw = EC.raw(); raw = raw[(raw.report_date >= C.IS[0]) & (raw.report_date <= "2026-11-30")]
unk = raw.groupby(raw.report_date.dt.year).when.apply(lambda s: 100 * (~s.isin(["BeforeMarket", "AfterMarket"])).mean()).round(1)
E = EC.events(P); E = E[(E.d >= C.IS[0]) & (E.d <= "2026-11-30")].copy()
cf, W = P["cf"].values, P["ewi"].values; col = {t: k for k, t in enumerate(P["cf"].columns)}; ci = E.t.map(col).values
a_ok = np.where(E.when == "BeforeMarket", E.ri - 1, E.ri)
a_bad = np.where(E.when == "BeforeMarket", E.ri, E.ri - 1)
ok = (a_bad + 1 < len(W)) & (a_bad >= 0)
E = E[ok]; ci = ci[ok]; a_ok = a_ok[ok]; a_bad = a_bad[ok]
xr = lambda a: 100 * (cf[a + 1, ci] / cf[a, ci] - 1) - 100 * (W[a + 1] / W[a] - 1)
E["x_ok"], E["x_bad"] = xr(a_ok), xr(a_bad)
E["err"] = (E.x_bad - E.x_ok).abs()
E["infer_ok"] = (E.x_ok.abs() > E.x_bad.abs())
def cat(x, sp):
    return np.select([(sp > 2) & (x >= 2), (sp > 2) & (x <= -2), (sp < -2) & (x >= -1), (sp < -2) & (x <= -3)], ["beat rose", "beat fell", "miss steady", "miss fell"], "other")
E["c_ok"], E["c_bad"] = cat(E.x_ok, E.sp), cat(E.x_bad, E.sp)
ok_ev = C.forward(P, E[["t", "d", "when"]].assign(d=P["cf"].index[a_ok + 1]), horizons=(21,))
bad_ev = C.forward(P, E[["t", "d", "when"]].assign(d=P["cf"].index[a_bad + 1]), horizons=(21,))
S = []
for lab, (a, b) in {"IS": C.IS, "OOS": C.OOS}.items():
    for w in ["BeforeMarket", "AfterMarket"]:
        e = E[(E.d >= a) & (E.d <= b) & (E.when == w)]
        S.append(dict(period=lab, stamp=w, n=len(e), med_abs_err=e.err.median(), p90_abs_err=e.err.quantile(.9),
                      sign_flip=100 * (np.sign(e.x_ok) != np.sign(e.x_bad)).mean(), big_err_gt5=100 * (e.err > 5).mean(),
                      category_changed=100 * (e.c_ok != e.c_bad).mean(), infer_by_larger_move=100 * e.infer_ok.mean()))
S = pd.DataFrame(S).round(2)
dd = (bad_ev.x21.values - ok_ev.x21.values)
body = ("Share of events without a timing stamp, by year (%):\n```\n" + unk.to_string() + "\n```\n\n## Wrong-window effect\n\n```\n" + S.to_string() +
        f"\n```\n\nForward 21-session excess measured from the wrong decision date minus the right one: mean {np.nanmean(dd):.2f} pt, "
        f"median {np.nanmedian(dd):.2f}, p5 {np.nanpercentile(dd, 5):.2f}, p95 {np.nanpercentile(dd, 95):.2f} (n {np.isfinite(dd).sum()}).\n")
C.write("ttt_62_announcement_timing", __doc__, body)
