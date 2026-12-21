"""Context inside context, five formal models on the engine.themes events and layers. S&P 500 only, horizons 3 / 10 / 40.
Targets per day: dip = worst close within h sessions <= -5% of that close; up = close h sessions later > that close.
1. Markov switching (statsmodels MarkovRegression, 2 states, switching mean + variance) on daily S&P log returns,
   fitted on 1985-2004 only and run as a filter (no look-ahead) over 2005+; odds by state vs the S&P-under-200d layer.
2. Partial pooling: event x layer cells shrunk to the layer's base rate with a beta-binomial prior whose strength
   is fitted by marginal likelihood across the cells (empirical Bayes, the closed-form cousin of a multilevel model).
3. Logit with interaction terms: dip / up on outer layers x event groups, HAC errors (overlapping targets); halves.
4. Survival: events followed by a 3%+ drop within 40 sessions, sessions from the event to a close back above the
   pre-event close; open dips censored at the last close. Kaplan-Meier by layer, log-rank, Cox.
5. Decision tree / gradient boosting on daily features, walk-forward by year 2005+ (train ends h sessions before
   the test year), AUC vs the two-layer logit and a 20d-vol-only logit.
  deck-stack exec backend -- env PYTHONPATH=.pylib python -m engine.regimes"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.optimize import minimize_scalar
from scipy.special import betaln
from engine.themes import H, events, gpr_daily, prices, probs

GROUPS = {"shock": ("war news all", "war news acts", "war news threats", "tariff", "inflation fear, CPI rising",
                    "inflation fear, CPI not rising", "taper", "QT start"),
          "relief": ("oil relief (15% off 60d high)", "yield relief (10y -0.4 in 20d)", "QE start / expansion", "QT end / slowdown")}


def frame():
    g, px = gpr_daily(), prices()
    ev, outer, tnx = events(g, px)
    p = px["S&P 500"].dropna()
    df = pd.DataFrame({"below200": outer["S&P under 200d"], "rates_up": outer["10y +0.75 in 6m"]}).astype(float)
    for grp, keys in GROUPS.items():
        flag = pd.Series(0.0, p.index)
        for k in keys:
            pos = p.index.searchsorted(pd.DatetimeIndex(ev[k]), "right" if k.startswith(("war news", "tariff")) else "left") - 1   # news counts: known the session after
            flag.iloc[pos[pos >= 0]] = 1
        df[grp] = flag
    r = np.log(p).diff()
    lg = np.log(g["GPRD"]).shift(1, freq="D").reindex(p.index, method="ffill")
    oil = px["oil"].dropna()
    df = df.assign(ret=r, ret20=p.pct_change(20), vol20=r.rolling(20).std() * np.sqrt(252), dist200=p / p.rolling(200).mean() - 1,
                   tnx126=tnx.diff(126).reindex(p.index, method="ffill"), gpr_z=(lg - lg.rolling(250).mean()) / lg.rolling(250).std(),
                   oil_dd=(oil / oil.rolling(60).max() - 1).reindex(p.index, method="ffill"),
                   shock10=df["shock"].shift().rolling(10).max(), relief10=df["relief"].shift().rolling(10).max())   # flags sit on the session before the event: shift so only events known by the close count
    for h in H:
        lo = p.rolling(h).min().shift(-h) / p - 1
        df[f"dip{h}"] = (lo <= -.05).where(lo.notna())
        df[f"up{h}"] = (p.shift(-h) > p).where(lo.notna())
    return df, ev, p


def odds(df, mask):
    return {f"{t}{h}": df.loc[mask, f"{t}{h}"].mean() * 100 for h in H for t in ("up", "dip")} | {"n days": int(mask.sum())}


def markov(df):
    r = df["ret"].dropna() * 100
    fit = sm.tsa.MarkovRegression(r[:"2004"], k_regimes=2, switching_variance=True).fit(disp=False, search_reps=20)
    hi = int(np.argmax([fit.params[f"sigma2[{i}]"] for i in range(2)]))
    pr = sm.tsa.MarkovRegression(r, k_regimes=2, switching_variance=True).filter(fit.params).filtered_marginal_probabilities[hi]
    P = fit.regime_transition[:, :, 0]
    print("\n## 1. Markov switching, fitted 1985-2004:", {f"state {i}": f"mean {fit.params[f'const[{i}]']:+.3f}%/d, "
          f"vol {np.sqrt(fit.params[f'sigma2[{i}]'] * 252):.0f}%/y, stays {1 / (1 - P[i, i]):.0f} sessions" for i in range(2)},
          "high-vol state =", hi)
    d = df.loc["2005":].assign(hv=pr.reindex(df.index).loc["2005":] > .5)
    rows = {"all days 2005+": odds(d, d.index == d.index)}
    for lab, m in (("HMM high-vol", d.hv), ("HMM calm", ~d.hv), ("S&P under 200d", d.below200 == 1), ("S&P over 200d", d.below200 == 0),
                   ("both bad", d.hv & (d.below200 == 1)), ("high-vol, over 200d", d.hv & (d.below200 == 0)),
                   ("calm, under 200d", ~d.hv & (d.below200 == 1))):
        rows[lab] = odds(d, m)
    print("filtered P(high-vol) > 0.5 (out of sample), % of days\n", pd.DataFrame(rows).T.round(1).to_string())
    spells = (d.hv != d.hv.shift()).cumsum()[d.hv]
    print("high-vol spells 2005+:", spells.nunique(), "median length", int(spells.value_counts().median()), "sessions")
    return pr


def pooled(df, ev, p):
    rows = []
    for k, days in ev.items():
        if days is None:
            continue
        pos = p.index.searchsorted(pd.DatetimeIndex(days), "left") - 1
        e = df.iloc[pos[pos >= 0]]
        for lay in ("below200", "rates_up"):
            for st in (1, 0):
                rows += [dict(event=k, layer=lay, state=st, h=h, n=int(c.notna().sum()), k=int(c.sum()),
                              base=df.loc[df[lay] == st, f"dip{h}"].mean()) for h in H for c in [e.loc[e[lay] == st, f"dip{h}"]]]
    t = pd.DataFrame(rows).query("n > 0")
    out = []
    for h, c in t.groupby("h"):
        def nll(lk):  # beta-binomial marginal likelihood, prior mean = the layer's base rate, strength exp(lk)
            a, b = np.exp(lk) * c.base, np.exp(lk) * (1 - c.base)
            return -(betaln(a + c.k, b + c.n - c.k) - betaln(a, b)).sum()
        kap = np.exp(minimize_scalar(nll, bounds=(-3, 9), method="bounded").x)
        print(f"h {h}: prior strength {kap:.1f} pseudo-events (higher = cells look like the base rate)")
        out.append(c.assign(raw=c.k / c.n * 100, pooled=(c.k + kap * c.base) / (c.n + kap) * 100, base=c.base * 100))
    t = pd.concat(out).set_index(["event", "layer", "state", "h"])[["n", "base", "raw", "pooled"]]
    t["lift"] = t.pooled - t.base
    print("\n## 2. Partial pooling, P(dip 5%+) %: largest pooled lifts\n", t.sort_values("lift").round(1).iloc[np.r_[0:8, -12:0]].to_string())
    return t


def logit(df):
    print("\n## 3. Logit with interactions (HAC), coefficient (t); halves 1985-2005 / 2006+ signs")
    X = df[["below200", "rates_up", "shock10", "relief10"]].assign(**{
        "below200:rates_up": df.below200 * df.rates_up, "shock10:below200": df.shock10 * df.below200,
        "relief10:rates_up": df.relief10 * df.rates_up, "relief10:below200": df.relief10 * df.below200})
    rows = {}
    for t in ("dip", "up"):
        for h in H:
            d = pd.concat([X, df[f"{t}{h}"].rename("y")], axis=1).dropna()
            f = lambda d: sm.Logit(d.y.astype(float), sm.add_constant(d.drop(columns="y"))).fit(disp=0, cov_type="HAC", cov_kwds={"maxlags": h})
            full, a, b = f(d), f(d[:"2005"]), f(d["2006":])
            rows[f"{t}{h}"] = {c: f"{full.params[c]:+.2f} ({full.tvalues[c]:+.1f}) {'+' if a.params[c] > 0 else '-'}{'+' if b.params[c] > 0 else '-'}"
                               for c in X.columns}
    print(pd.DataFrame(rows).to_string())


def survival(df, ev, p):
    from lifelines import CoxPHFitter, KaplanMeierFitter
    from lifelines.statistics import logrank_test
    rows = []
    for grp, keys in GROUPS.items():
        for k in keys:
            for d in pd.DatetimeIndex(ev[k]):
                i = p.index.searchsorted(d, "left") - 1
                if i < 0 or i + 1 >= len(p):
                    continue
                ref, path = p.iloc[i], p.iloc[i + 1:i + 41]
                if path.min() > .97 * ref:
                    continue
                low = path.values.argmin() + i + 1
                back = np.flatnonzero(p.values[low:] >= ref)
                rows.append(dict(event=k, group=grp, date=p.index[i], depth=path.min() / ref - 1,
                                 dur=(low - i + back[0]) if len(back) else len(p) - 1 - i, E=int(len(back) > 0),
                                 below200=df.below200.iloc[i], rates_up=df.rates_up.iloc[i]))
    s = pd.DataFrame(rows).drop_duplicates("date")
    print(f"\n## 4. Survival: {len(s)} event dips of 3%+ (deduped by date), sessions to close back above the pre-event close")
    print("open (censored):", ", ".join(f"{r.date:%Y-%m-%d} {r.event} {r.depth * 100:.0f}%" for r in s[s.E == 0].itertuples()))
    km = KaplanMeierFitter()
    for lay in ("below200", "rates_up", "group"):
        cells = {}
        for v, c in s.groupby(lay):
            km.fit(c.dur, c.E)
            cells[v] = (f"n {len(c)}, median {km.median_survival_time_:.0f}, still under after 10/40/120: "
                        + "/".join(f"{km.predict(x) * 100:.0f}%" for x in (10, 40, 120)))
        (a, ca), (b, cb) = list(s.groupby(lay))[:2]
        print(f"{lay}:", cells, f"log-rank p {logrank_test(ca.dur, cb.dur, ca.E, cb.E).p_value:.3f}")
    cox = CoxPHFitter().fit(s.assign(shock=(s.group == "shock").astype(float), depth=-s.depth * 100)[
        ["dur", "E", "below200", "rates_up", "shock", "depth"]], "dur", "E")
    print("Cox (hazard ratio > 1 = recovers faster):\n", cox.summary[["exp(coef)", "p"]].round(3).to_string())


def boosting(df, pr):
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.tree import DecisionTreeClassifier, export_text
    F = ["below200", "rates_up", "dist200", "ret20", "vol20", "tnx126", "gpr_z", "oil_dd", "shock10", "relief10", "hmm"]
    df = df.assign(hmm=pr.reindex(df.index))
    print("\n## 5. Walk-forward by year 2005+, AUC (0.5 = coin) and Brier skill vs the base rate (> 0 = better), P(dip 5%+)")
    rows = {}
    for h in H:
        y = f"dip{h}"
        pred = {m: [] for m in ("2 layers", "vol only", "tree d3", "boosting")}
        truth = []
        for yr in range(2005, df.index[-1].year + 1):
            te = df.loc[str(yr)].dropna(subset=[y])
            tr = df.loc[:str(yr - 1)].iloc[:-h].dropna(subset=[y])
            if te.empty:
                continue
            fx = lambda d, c: d[c].fillna(0)
            pred["2 layers"] += list(LogisticRegression().fit(fx(tr, ["below200", "rates_up"]), tr[y].astype(int)).predict_proba(fx(te, ["below200", "rates_up"]))[:, 1])
            pred["vol only"] += list(LogisticRegression().fit(fx(tr, ["vol20"]), tr[y].astype(int)).predict_proba(fx(te, ["vol20"]))[:, 1])
            pred["tree d3"] += list(DecisionTreeClassifier(max_depth=3, min_samples_leaf=200).fit(fx(tr, F), tr[y].astype(int)).predict_proba(fx(te, F))[:, 1])
            pred["boosting"] += list(HistGradientBoostingClassifier(max_depth=3, learning_rate=.05, max_iter=200, min_samples_leaf=200)
                                     .fit(tr[F], tr[y].astype(int)).predict_proba(te[F])[:, 1])
            truth += list(te[y].astype(int))
        truth = np.array(truth)
        for m, v in pred.items():
            v = np.array(v)
            rows[(h, m)] = {"AUC": roc_auc_score(truth, v), "Brier skill": 1 - ((v - truth) ** 2).mean() / truth.var(),
                            "base %": truth.mean() * 100}
    print(pd.DataFrame(rows).T.round(2).to_string())
    d = df.dropna(subset=["dip40"])
    t = DecisionTreeClassifier(max_depth=3, min_samples_leaf=200).fit(d[F].fillna(0), d.dip40.astype(int))
    print("full-sample depth-3 tree for dip40 (in sample, for reading only):\n", export_text(t, feature_names=F, show_weights=True, decimals=2))


def today(df, pr, p):
    """Latest day's layers and the odds (incl. triple barrier) of past days in the same layers with 20d vol within 10 pct pts."""
    c, q = df.iloc[-1], df.vol20.rank(pct=True)
    print(f"\n## Today {df.index[-1].date()}: under 200d {c.below200:.0f}, 10y +0.75 in 6m {c.rates_up:.0f} ({c.tnx126:+.2f}), "
          f"vol20 {c.vol20:.2f} (pct {q.iloc[-1]:.2f}), HMM high-vol {pr.iloc[-1]:.2f}, shock10 {c.shock10:.0f}, relief10 {c.relief10:.0f}")
    like = df.index[(df.below200 == c.below200) & (df.rates_up == c.rates_up) & ((q - q.iloc[-1]).abs() < .1)][:-1]
    nxt = p.index[p.index.get_indexer(like) + 1]  # probs enters at the close before the day passed
    cols = ["n", "indep n", "P up %", "P dip 5% %"] + [f"{s}{k}% first %" for k in (2, 5, 10) for s in "+-"]
    for lab, d in (("like today 1985+", nxt), ("like today 2009+", nxt[nxt >= "2009"]), ("all days", None)):
        print(lab, "\n", probs(p.to_frame("S&P 500"), d).set_index("h")[cols].round(0).to_string())


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    df, ev, p = frame()
    pr = markov(df)
    pooled(df, ev, p)
    logit(df)
    survival(df, ev, p)
    boosting(df, pr)
    today(df, pr, p)
