"""Big buyback authorizations: 20-session hold, split by SPY regime (user: "maybe they pick up more in a SPY bull market").
Rows: buyback_authsize_rows.csv. Entry: open of the session after the filing session (open = filing close x (1 + gap)), or
that session's close. Exit: close 20 sessions after entry. Raw and excess vs SPY (same entry point; SPY from close-to-close
for the open entry, shortcut: SPY's own overnight gap ignored, < 0.1% on average). Regime at the filing close:
SPY above / below its 200-session average, and SPY 63-session return > 0 / <= 0.
  deck-stack exec backend -- python -m engine.experiments.buyback_authsize_regime"""
import numpy as np, pandas as pd
import engine.data as D

E = pd.read_csv(D.ROOT.parent / "reports/buyback_authsize_rows.csv", parse_dates=["filed"])
C = pd.read_parquet(D.ROOT / "backend/bb/grouped_close.parquet")
R = C.pct_change(fill_method=None)
bad = ((R < -.45) | (R > .80)).values
Cv, col = C.values, {t: i for i, t in enumerate(C.columns)}
spy = C["SPY"]
ma, r63 = spy.rolling(200).mean(), spy.pct_change(63)
pos = C.index.searchsorted(E.filed)
H = 20


def ret(t, a, b, o, sa):   # entry price o in session a, SPY baseline at close of session sa
    i = col.get(t)
    if i is None or b >= len(C) or bad[a + 1:b + 1, i].any() or not Cv[a, i] > 0 or np.isnan(o):
        return np.nan, np.nan
    return Cv[b, i] / o - 1, spy.iloc[b] / spy.iloc[sa] - 1


for nm, f in (("open", lambda t, p, g: ret(t, p + 1, p + 1 + H, Cv[p, col[t]] * (1 + g) if t in col else np.nan, p)),
              ("close", lambda t, p, g: ret(t, p + 1, p + 1 + H, Cv[p + 1, col[t]] if t in col and p + 1 < len(C) else np.nan, p + 1))):
    v = [f(t, p, g) for t, p, g in zip(E.ticker, pos, E.gap)]
    E[f"raw_{nm}"], E[f"spy_{nm}"] = [a for a, _ in v], [b for _, b in v]
    E[f"x_{nm}"] = E[f"raw_{nm}"] - E[f"spy_{nm}"]
E["bull200"] = np.where(np.isnan(ma.values[pos]), np.nan, spy.values[pos] > ma.values[pos])
E["up63"] = r63.values[pos] > 0


def s(x):
    x = x.dropna()
    if len(x) < 20:
        return f"n {len(x)}"
    k = x.drop(x.nlargest(len(x) // 20).index)
    return f"n {len(x):4d} mean {x.mean():+.2%} med {x.median():+.2%} t {x.mean() / x.std() * len(x) ** .5:+.1f} hit {(x > 0).mean():.0%} | no top5% {k.mean():+.2%}"


G = {"size >= 5%, $1B+": (E.sz >= .05) & (E.mcap >= 1e9), "size < 5% (control)": E.sz < .05}
for nm in ("open", "close"):
    for reg in ("bull200", "up63"):
        print(f"\n== entry next {nm}, hold {H}, by {'SPY > 200-day average' if reg == 'bull200' else 'SPY 63-session return > 0'} ==")
        for per, pm in (("IS <=2020", E.filed <= "2020-12-31"), ("OOS 2021+", E.filed > "2020-12-31")):
            for gn, gm in G.items():
                for rv, rl in ((True, "bull"), (False, "bear")):
                    m = pm & gm & (E[reg] == rv)
                    print(f"  {per} {gn:20s} {rl}  excess {s(E.loc[m, f'x_{nm}'])}")
                    print(f"  {'':9s} {'':20s}       raw    {s(E.loc[m, f'raw_{nm}'])}")
