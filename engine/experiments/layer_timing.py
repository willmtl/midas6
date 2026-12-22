"""User 2026-12-19: "we want to time trade". Two standalone timing tests on S&P 500 and Nasdaq, vs buy-and-hold (B&H) and a
constant exposure matched to the strategy's average ("matched"). Cash earns 0, leverage costs 0 (both flatter nothing much).
A) Combined score: walk-forward (yearly refit, 1995+) logistic on all theme layers -> P(up in h sessions); exposure 0 / 1 / 1.5
   by the training predictions' terciles; set at close t, earns t+1.
B) Shock-buy: after a credit / yen / vol / dollar spike trigger close, hold h sessions (in = 1, else 0; overlay = 1 + 0.5 in);
   placebo = same number of random entry days, 300 draws.
  deck-stack exec backend -- env PYTHONPATH=.pylib python -W ignore -m engine.experiments.layer_timing"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from engine.regimes import frame
from engine.themes import H, prices

df, ev, p = frame()
SPIKES = {"credit": "credit spike (HYG/IEF -5% in 20d)", "yen": "yen carry unwind (USDJPY -4% in 10d, VIX 25+)",
          "vol": "vol shock (VIX +50% in 1d)", "dollar": "dollar spike (DXY +4% in 20d)",
          "yield": "yield spike (10y +0.5 in 20d)", "oil": "oil spike (+25% in 20d)"}
entry = {k: pd.Series(0.0, p.index) for k in SPIKES}
for k, lab in SPIKES.items():
    pos = p.index.searchsorted(pd.DatetimeIndex(ev[lab]), "left") - 1
    entry[k].iloc[pos[pos >= 0]] = 1
for k in SPIKES:
    df[f"{k}40"] = entry[k].rolling(40, min_periods=1).max()
X = ["below200", "rates_up", "dist200", "ret20", "vol20", "tnx126", "gpr_z", "oil_dd", "shock10", "relief10"] + [f"{k}40" for k in SPIKES]
rets = {a: prices()[a].dropna().pct_change().reindex(p.index).fillna(0) for a in ("S&P 500", "Nasdaq")}
ERAS = {"1995-2008": ("1995", "2008"), "2009-2019": ("2009", "2019"), "2020+": ("2020", "2030")}


def stats(r):
    eq = (1 + r).cumprod()
    return f"{r.mean() / r.std() * np.sqrt(252):5.2f} {(eq.iloc[-1] ** (252 / len(r)) - 1) * 100:6.1f} {(eq / eq.cummax().clip(lower=1) - 1).min() * 100:6.1f}"


def report(name, e, start="1995"):
    """e = exposure decided at close t (applies to t+1 return). Sharpe / CAGR % / max DD % full and by era."""
    e = e[start:]
    out = []
    for a, r in rets.items():
        r = r[start:]
        s, m, b = e.shift(1).fillna(0) * r, e.mean() * r, r
        row = [f"{name:28.28s} {a:7.7s} exp {e.mean():.2f} | strat {stats(s)} | matched {stats(m)} | B&H {stats(b)} |"]
        row += [f" {k} {s[a0:a1].mean() / s[a0:a1].std() * 252 ** .5:+.2f}/{m[a0:a1].mean() / m[a0:a1].std() * 252 ** .5:+.2f}"
                for k, (a0, a1) in ERAS.items()]
        out.append("".join(row))
    print("\n".join(out))


print("columns: Sharpe CAGR% maxDD%; eras: strat/matched Sharpe\n## A) combined walk-forward score")
df["oil_dd"] = df.oil_dd.fillna(0)  # oil prices start 2000
d = df[X + [f"up{h}" for h in H]].dropna(subset=X)
for h in H:
    e = pd.Series(np.nan, p.index)
    for y in range(1995, p.index[-1].year + 1):
        tr = d[: f"{y - 1}-12-31"].iloc[:-h].dropna(subset=[f"up{h}"])
        te = d.loc[f"{y}"]
        if te.empty:
            continue
        sc = StandardScaler().fit(tr[X])
        m = LogisticRegression(C=.1, max_iter=1000).fit(sc.transform(tr[X]), tr[f"up{h}"].astype(int))
        lo, hi = np.quantile(m.predict_proba(sc.transform(tr[X]))[:, 1], [1 / 3, 2 / 3])
        q = m.predict_proba(sc.transform(te[X]))[:, 1]
        e[te.index] = np.where(q >= hi, 1.5, np.where(q >= lo, 1.0, 0.0))
    report(f"score h{h}", e.ffill().fillna(1))
    if h == 40:
        print("   coefficients (last fit):", ", ".join(f"{x} {c:+.2f}" for x, c in zip(X, m.coef_[0])))

print("\n## B) shock-buy (in = 1 else 0 | overlay 1 + 0.5 in), start 1995 (credit 2007+, yen 1996+)")
rng = np.random.default_rng(0)
fams = {**{k: entry[k] for k in ("credit", "yen", "vol", "dollar")}, "any of 4": sum(entry[k] for k in ("credit", "yen", "vol", "dollar")).clip(0, 1)}
for k, en in fams.items():
    for h in H:
        inn = en.rolling(h, min_periods=1).max()
        report(f"{k} h{h} n{int(en['1995':].sum())}", inn)
        report(f"{k} h{h} overlay", 1 + .5 * inn)
        r = rets["Nasdaq"]["1995":]
        sr = lambda x: (x.shift(1).fillna(0) * r).pipe(lambda s: s.mean() / s.std())
        obs, nn, idx = sr(inn["1995":]), int(en["1995":].sum()), r.index
        pl = [sr(pd.Series(np.isin(np.arange(len(idx)), rng.choice(len(idx), nn, replace=False)), idx).astype(float).rolling(h, min_periods=1).max())
              for _ in range(300)]
        print(f"   placebo Nasdaq Sharpe p = {np.mean(np.array(pl) >= obs):.2f}")
