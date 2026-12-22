"""User 2026-12-19: find reversals with RSI 14 crossing its 14-day SMA (daily), mixed with the theme layers.
S&P 500 and Nasdaq. Part 1: odds after up/down crosses at 3/10/40 sessions (entry = cross close), all and inside a dip
(>= 5% under the 60d high), split by layer. Part 2: standalone long while RSI > its SMA (from an up cross to a down cross),
plain and with entry only in a dip / per layer; picked on 1985-2005, judged 2006+. Cash 0.
  deck-stack exec backend -- env PYTHONPATH=.pylib python -W ignore -m engine.experiments.rsi_ma_reversal"""
import numpy as np
import pandas as pd
from engine.regimes import frame
from engine.themes import prices, probs

df, ev, sp = frame()
px = prices()
SP = ("credit spike (HYG/IEF -5% in 20d)", "yen carry unwind (USDJPY -4% in 10d, VIX 25+)", "vol shock (VIX +50% in 1d)",
      "dollar spike (DXY +4% in 20d)")
spike = pd.Series(0.0, sp.index)
for lab in SP:
    pos = sp.index.searchsorted(pd.DatetimeIndex(ev[lab]), "left") - 1
    spike.iloc[pos[pos >= 0]] = 1
vq = df.vol20.expanding(250).rank(pct=True)  # point-in-time vol percentile
LAYERS = {"under 200d": df.below200 == 1, "over 200d": df.below200 == 0, "10y +0.75 in 6m": df.rates_up == 1,
          "vol20 top third": vq > 2 / 3, "vol20 bottom third": vq < 1 / 3, "spike in 40d": spike.shift(fill_value=0).rolling(40, min_periods=1).max() == 1,   # flags sit on the session before the event
          "under 200d & 10y rising": (df.below200 == 1) & (df.rates_up == 1)}
COLS = ["n", "indep n", "P up %", "median end %", "P dip 5% %", "+5% first %", "-5% first %"]
pd.set_option("display.width", 250)


def rsi(p, n=14):
    d = p.diff()
    up, dn = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(), (-d).clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def sharpe(r):
    return r.mean() / r.std() * 252 ** .5 if r.std() > 0 else np.nan


for a in ("S&P 500", "Nasdaq"):
    p = px[a].dropna()
    r, ma = rsi(p), rsi(p).rolling(14).mean()
    above = r > ma
    cu, cd = above & ~above.shift(fill_value=False), ~above & above.shift(fill_value=False)
    dip = p / p.rolling(60).max() - 1 <= -.05
    lay = {k: v.reindex(p.index).fillna(False).astype(bool) for k, v in LAYERS.items()}
    nxt = lambda m: p.index[np.flatnonzero(m.values[:-1]) + 1]
    tab = {"all days (base)": probs(p.to_frame(a))}
    for lab, m in {"cross up": cu, "cross up in dip": cu & dip, "cross down": cd, "cross down, not in dip": cd & ~dip,
                   **{f"cross up in dip, {k}": cu & dip & v for k, v in lay.items()},
                   **{f"cross down, {k}": cd & v for k, v in lay.items()}}.items():
        tab[lab] = probs(p.to_frame(a), nxt(m))
    t = pd.concat({k: v.set_index("h")[COLS] for k, v in tab.items()})
    print(f"\n## {a}: odds after RSI14 / SMA14 crosses, entry = cross close, {p.index[0].date()}+\n", t.round(1).to_string())

    # Part 2: long state from an up cross (optionally gated at the cross) until the next down cross
    ret = p.pct_change().fillna(0)
    def state(gate):
        s = pd.Series(np.nan, p.index)
        s[cu & gate] = 1
        s[cd] = 0
        return s.ffill().fillna(0)
    rows = {"B&H": pd.Series(1.0, p.index), "long while RSI > SMA": above.astype(float), "entry only in dip": state(dip)}
    rows.update({f"entry in dip & {k}": state(dip & v) for k, v in lay.items()})
    out = {}
    for k, e in rows.items():
        s = e.shift(1).fillna(0) * ret
        o = {"exp": e.mean()}
        for era, (x, y) in {"1985-2005": ("1985", "2005"), "2006+": ("2006", "2030"), "2009-19": ("2009", "2019"), "2020+": ("2020", "2030")}.items():
            o[f"Sharpe {era}"] = sharpe(s[x:y])
            o[f"matched {era}"] = sharpe(ret[x:y])  # constant exposure has B&H Sharpe
        eq = (1 + s["2006":]).cumprod()
        o["CAGR 2006+"] = (eq.iloc[-1] ** (252 / len(eq)) - 1) * 100
        o["DD 2006+"] = (eq / eq.cummax().clip(lower=1) - 1).min() * 100
        out[k] = o
    print(f"\n## {a}: standalone long, cash 0 (matched = B&H Sharpe, same for any constant exposure)\n",
          pd.DataFrame(out).T.drop(columns=[c for c in pd.DataFrame(out).columns if c.startswith("matched") and "2006" not in c]).round(2).to_string())
