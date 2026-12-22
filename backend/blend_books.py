"""Blend the books to cut drawdown: QQQ wheel (engine), crash-bounce PIT N=10, no-hindsight momentum PIT top 10 (QQQ 150d switch).
2020-03 to 2026-12 (the wheel's window). Weights are held constant daily (shortcut: daily rebalance, no blend-level cost; monthly would
drift a little). Vol targeting scales a book's exposure by target / its 20d realised vol (lagged a day, capped at 1, rest in cash)."""
import itertools, os, pandas as pd, yfinance as yf

B = pd.concat(sort=True, objs=[pd.read_csv(f"_{f}.csv", index_col=0, parse_dates=True).iloc[:, 0].rename(k) for k, f in
               (("wheel", "wheel_equity"), ("crash-bounce", "eq_cb_pit"), ("momentum", "eq_mom_pit"))], axis=1)
px = yf.download(["SPY", "QQQ"], start="2020-01-01", progress=False, auto_adjust=True).Close
R = pd.concat([B.pct_change(), px.pct_change()], axis=1).loc["2020-03-03":"2026-12-19"].fillna(0)


def stats(r):
    e = (1 + r).cumprod()
    m = e.resample("ME").last().pct_change().fillna(e.resample("ME").last().iloc[0] - 1)
    y = e.groupby(e.index.year).last().pct_change().fillna(e.groupby(e.index.year).last().iloc[0] - 1)
    return (f"{100 * (e.iloc[-1] ** (252 / len(r)) - 1):5.1f}% {100 * (e / e.cummax().clip(lower=1) - 1).min():4.0f}% sh {r.mean() / r.std() * 252 ** .5:4.2f}"
            f"  worst month {100 * m.min():4.0f}%  worst year {100 * y.min():4.0f}%")


def vt(r, tgt):
    return r * (tgt / (r.rolling(20).std() * 252 ** .5)).shift().clip(upper=1).fillna(1)


S = {k: R[k] for k in R}
for k in ("crash-bounce", "momentum"):
    for t in (.15, .20):
        S[f"{k}, vol target {t:.0%}"] = vt(R[k], t)
for a, b in itertools.combinations(("wheel", "crash-bounce", "momentum"), 2):
    S[f"50/50 {a} + {b}"] = (R[a] + R[b]) / 2
S["1/3 each"] = R[["wheel", "crash-bounce", "momentum"]].mean(axis=1)
S["1/3 each, books vol-targeted 20%"] = (R.wheel + vt(R["crash-bounce"], .2) + vt(R.momentum, .2)) / 3
iv = 1 / R[["wheel", "crash-bounce", "momentum"]].rolling(60).std().shift()
S["inverse-vol weights (60d)"] = (R[iv.columns] * iv.div(iv.sum(axis=1), axis=0)).sum(axis=1).where(iv.notna().all(axis=1), R[iv.columns].mean(axis=1))
S["50 wheel / 25 / 25"] = R.wheel / 2 + (R["crash-bounce"] + R.momentum) / 4


def monthly(w):
    """weights reset on each month's first session and left to drift inside the month, 0.1% cost on the turnover"""
    out, cur = [], None
    for d, r in R[list(w)].iterrows():
        if cur is None or d.month != prev.month:
            tot = sum(cur.values()) if cur else 1.
            new = {k: tot * v for k, v in w.items()}
            c = sum(abs(new[k] - cur[k]) for k in w) * .001 if cur else 0
            cur = {k: v - c * w[k] for k, v in new.items()}
            base = tot
        else:
            base = sum(cur.values())
        cur = {k: v * (1 + r[k]) for k, v in cur.items()}
        out.append(sum(cur.values()) / base - 1)
        prev = d
    return pd.Series(out, R.index)


S["50 wheel / 25 / 25, monthly rebalance"] = monthly({"wheel": .5, "crash-bounce": .25, "momentum": .25})
S["1/3 each, monthly rebalance"] = monthly({"wheel": 1 / 3, "crash-bounce": 1 / 3, "momentum": 1 / 3})
print(f"{'2020-03 to 2026-12':42} CAGR / DD / Sharpe                                 | 2020-23 | 2024+")
for k, r in S.items():
    print(f"{k:42} {stats(r)} | {stats(r[:'2023'])[:20]} | {stats(r['2024':])[:20]}")
print("\ndaily return correlation\n" + R[["wheel", "crash-bounce", "momentum", "QQQ"]].corr().round(2).to_string())
# drawdown cutters on the momentum book: its own equity curve over its 50d average (yesterday's), else cash
eqm = (1 + R.momentum).cumprod()
S["momentum, own-curve filter 50d"] = R.momentum.where((eqm > eqm.rolling(50).mean()).shift(fill_value=True), 0)
R["mom_f"], R["mom_vt"] = S["momentum, own-curve filter 50d"], vt(R.momentum, .2)
S["60 wheel / 20 / 20, monthly"] = monthly({"wheel": .6, "crash-bounce": .2, "momentum": .2})
S["50/25/25 mom vol-target 20%, monthly"] = monthly({"wheel": .5, "crash-bounce": .25, "mom_vt": .25})
S["50/25/25 mom own-curve filter, monthly"] = monthly({"wheel": .5, "crash-bounce": .25, "mom_f": .25})
for k in list(S)[-4:]:
    print(f"{k:42} {stats(S[k])} | {stats(S[k][:'2023'])[:20]} | {stats(S[k]['2024':])[:20]}")
print("\ntails: CAGR with the 5 best months removed, share of months down, worst 3 months")
for k in ("wheel", "momentum", "momentum, vol target 20%", "1/3 each, monthly rebalance", "60 wheel / 20 / 20, monthly", "50/25/25 mom vol-target 20%, monthly"):
    m = (1 + S[k]).resample("ME").prod() - 1
    cut = m.drop(m.nlargest(5).index)
    print(f"{k:42} {(1 + cut).prod() ** (12 / len(m)) - 1:6.1%}  down {(m < 0).mean():4.0%}  {' '.join(f'{x:+.0%}' for x in m.nsmallest(3))}")

if os.environ.get("WGRID"):
    # weight grid picked on 2020-23 (IS), judged on 2024+ (OOS); momentum raw or vol-targeted 25%
    R["mom_vt25"] = vt(R.momentum, .25)
    rows = []
    for m in ("momentum", "mom_vt", "mom_vt25"):
        for a in range(40, 100, 5):
            for b in range(0, 100 - a + 1, 5):
                w = {"wheel": a / 100, "crash-bounce": b / 100, m: (100 - a - b) / 100}
                r = monthly(w)
                f = lambda x: ((1 + x).prod() ** (252 / len(x)) - 1, ((1 + x).cumprod() / (1 + x).cumprod().cummax().clip(lower=1) - 1).min())
                rows.append((m, a, b, *f(r[:"2023"]), *f(r["2024":]), *f(r)))
    g = pd.DataFrame(rows, columns=["mom", "wheel", "cb", "is_c", "is_dd", "oos_c", "oos_dd", "c", "dd"])
    g["is_score"] = g.is_c / -g.is_dd
    print(g.sort_values("is_score", ascending=False).head(12).round(3).to_string())
    print("beats 60/20/20 on both CAGR and DD (full window):")
    print(g[(g.c > .323) & (g.dd > -.14)].sort_values("c", ascending=False).head(12).round(3).to_string())
for k, w in (("90 wheel / 10 momentum, monthly", {"wheel": .9, "momentum": .1}), ("85 wheel / 15 momentum, monthly", {"wheel": .85, "momentum": .15})):
    r = monthly(w); m = (1 + r).resample("ME").prod() - 1
    print(f"{k:42} {stats(r)} | {stats(r[:'2023'])[:20]} | {stats(r['2024':])[:20]}")
    print(f"{'':42} best-5-months-removed {(1 + m.drop(m.nlargest(5).index)).prod() ** (12 / len(m)) - 1:.1%}  down {(m < 0).mean():.0%}  worst 3 {' '.join(f'{x:+.0%}' for x in m.nsmallest(3))}")
