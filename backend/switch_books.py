"""All-in switching between books, no blending: 100% in one book, picked on each month's first session from data through the prior day.
Books: final QQQ wheel, crash-bounce PIT N=10, no-hindsight momentum PIT top 10 (same equity CSVs as blend_books.py).
shortcut: a switch joins the book's running equity mid-trade (crash-bounce holds up to 21 sessions, wheel puts up to ~a month);
fine for a monthly switch read, a live switch would wait for open trades to close. Switch cost 0.2% of equity.
IS 2020-03..2023, OOS 2024+."""
import pandas as pd, yfinance as yf

B = pd.concat(sort=True, objs=[pd.read_csv(f"_{f}.csv", index_col=0, parse_dates=True).iloc[:, 0].rename(k) for k, f in
               (("wheel", "wheel_equity"), ("cb", "eq_cb_pit"), ("mom", "eq_mom_pit"))], axis=1)
q = yf.download("QQQ", start="2017-01-01", progress=False, auto_adjust=True).Close.squeeze()
R = B.pct_change().join(q.pct_change().rename("qqq"), how="outer").loc["2018":"2026-12-19"]
W = R.loc["2020-03-03":].fillna(0)
first = W.index.to_series().groupby(W.index.to_period("M")).transform("first") == W.index  # month's first session


def run(pick, cost=.002):
    """pick(d) -> book name from data before d; held until next month's first session"""
    out, cur = [], None
    for d, r in W.iterrows():
        if first[d]:
            new = pick(d)
            c = cost if cur is not None and new != cur else 0
            cur = new
        else:
            c = 0
        out.append((1 + r[cur]) * (1 - c) - 1)
    return pd.Series(out, W.index), cur


def stats(r):
    e = (1 + r).cumprod()
    return (e.iloc[-1] ** (252 / len(r)) - 1, (e / e.cummax().clip(lower=1) - 1).min())   # base 1 = the prior close


def full(r, f):
    """compound daily r into periods (f = "M" or "Y"), keeping only periods W covers end to end: the sample starts
    2020-03-03 (Mar-2020 misses the 2nd, 2020 misses Jan-Feb) and ends 2026-12-18 (Dec-2026 / 2026 still running).
    Partial periods must not set worst_mo / worst_yr / the best-5 months that no_best5 removes."""
    x = (1 + r).resample(f + "E").prod() - 1
    bd = pd.offsets.BDay()
    keep = [bd.rollforward(t.to_period(f).start_time) >= W.index[0] and bd.rollback(t.to_period(f).end_time.normalize()) <= W.index[-1]
            for t in x.index]
    return x[keep]


def trail(books, k, f="ret"):
    """book with the best trailing k-month return (or return/vol); wheel when no history yet"""
    def pick(d):
        h = R.loc[:d - pd.Timedelta(days=1), books].iloc[-21 * k:]
        if h.wheel.isna().sum() > 5 if "wheel" in books else False:
            return "wheel"
        s = (1 + h).prod() - 1 if f == "ret" else h.mean() / h.std()
        return s.idxmax()
    return pick


def regime(n, on="mom", off="wheel"):
    """on-book while QQQ closed above its n-day average yesterday, else off-book"""
    up = (q > q.rolling(n).mean()).shift()
    return lambda d: on if up[d] else off


rules = {"wheel only": lambda d: "wheel", "momentum only": lambda d: "mom", "crash-bounce only": lambda d: "cb"}
for k in (1, 2, 3, 6, 12):
    for books in (["wheel", "mom"], ["wheel", "cb", "mom"]):
        for f in ("ret", "sharpe"):
            rules[f"best trailing {k}m {f} of {'/'.join(books)}"] = trail(books, k, f)
for n in (50, 100, 150, 200):
    rules[f"mom if QQQ>{n}d else wheel"] = regime(n)
    rules[f"wheel if QQQ>{n}d else cb"] = regime(n, "wheel", "cb")
    rules[f"mom if QQQ>{n}d else cb"] = regime(n, "mom", "cb")
rows = []
for k, p in rules.items():
    r, _ = run(p)
    m = full(r, "M")
    rows.append((k, *stats(r[:"2023"]), *stats(r["2024":]), *stats(r), (1 + m.drop(m.nlargest(5).index)).prod() ** (12 / len(m)) - 1,
                 full(r, "Y").min(), m.min(), int(sum(1 for a, b in zip(r.index[:-1], r.index[1:]) if 0) or 0)))
g = pd.DataFrame(rows, columns=["rule", "is_c", "is_dd", "oos_c", "oos_dd", "c", "dd", "no_best5", "worst_yr", "worst_mo", "_"]).drop(columns="_")
g["is_score"] = g.is_c / -g.is_dd
pd.set_option("display.width", 250)
print(g.sort_values("is_score", ascending=False).round(3).to_string(index=False))

# guarded momentum: wheel by default, momentum only when QQQ is above its n-day average AND the momentum book's own curve is above its m-day average
em = (1 + R.mom.fillna(0)).cumprod()
rows = []
for n in (100, 200):
    for m in (50, 100, 200):
        ok = ((q > q.rolling(n).mean()) & (em > em.rolling(m).mean()).reindex(q.index).ffill()).shift()
        r, _ = run(lambda d: "mom" if ok[d] else "wheel")
        mo = full(r, "M")
        rows.append((f"mom if QQQ>{n}d & mom curve>{m}d else wheel", *stats(r[:"2023"]), *stats(r["2024":]), *stats(r),
                     (1 + mo.drop(mo.nlargest(5).index)).prod() ** (12 / len(mo)) - 1, full(r, "Y").min(), mo.min(),
                     (r.index.isin(W.index[first]) & ok.reindex(W.index).astype(bool)).sum()))
print(pd.DataFrame(rows, columns=["rule", "is_c", "is_dd", "oos_c", "oos_dd", "c", "dd", "no_best5", "worst_yr", "worst_mo", "mom_months"]).round(3).to_string(index=False))
