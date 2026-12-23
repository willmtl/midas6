"""Forward factor calendar (video 6ao3uXE5KhU: 30/60 ATM call calendar when FF = (IV_front - IV_fwd) / IV_fwd is high,
claimed 27% CAGR, Sharpe 2.4; FF > ~0.2 is where returns turn positive; avoid earnings before the back expiry).
Our cached 15:50 chains (max 60 DTE), 2020-2026, 12 liquid names (NFLX dropped: chains cached only to 2022). Entry every 5th session per ticker: front = 25-35 DTE,
back = 53-60 DTE, strike nearest the forward; hold to the front expiry and close as a spread there.
Fills halfway between mid and the far side; no fees. Return on debit, by FF bin, IS 2020-22 / OOS 2023+, tails split.
Shortcut: undiscounted Black-76 IV with the forward from put-call parity (r ignored, fine for a ratio of two IVs)."""
import numpy as np, pandas as pd
from engine import data

TICKERS = ["SPY", "QQQ", "IWM", "AAPL", "AMZN", "AVGO", "COST", "GOOGL", "META", "MSFT", "NVDA", "TSLA"]
H = 0.5
N = lambda x: 0.5 * (1 + np.vectorize(__import__("math").erf)(x / np.sqrt(2)))


def iv(price, F, K, T):
    lo, hi = 1e-3, 5.0
    for _ in range(60):
        s = (lo + hi) / 2
        d1 = (np.log(F / K) + s * s * T / 2) / (s * np.sqrt(T))
        if F * N(d1) - K * N(d1 - s * np.sqrt(T)) > price: hi = s
        else: lo = s
    return (lo + hi) / 2


def trades(tk):
    ch = pd.concat([data.chain_at(tk, y) for y in range(2020, 2027)   # cached years only: a missing year means a long ThetaData refetch
                    if any((data.ROOT / "chain_1550" / tk).glob(f"{y}*.parquet"))])
    ch = ch[(ch.bid > 0) & (ch.ask >= ch.bid)].copy()
    ch["mid"] = (ch.bid + ch.ask) / 2
    q = ch.set_index(["date", "expiration", "strike", "right"])[["bid", "ask", "mid"]].sort_index()
    q = q[~q.index.duplicated()]
    days = sorted(ch.date.unique())
    earn = pd.to_datetime(data.earnings(tk).report_date).dropna().values if tk not in ("SPY", "QQQ", "IWM") else np.array([], "datetime64[ns]")
    out = []
    for d in days[::5]:
        x = ch[ch.date == d]
        dte = (x.expiration - d).dt.days
        exps = pd.Series(sorted(set(x.expiration)))
        e_dte = (exps - d).dt.days
        f = exps[(e_dte >= 25) & (e_dte <= 35)]
        b = exps[(e_dte >= 53) & (e_dte <= 60)]
        if f.empty or b.empty: continue
        e1 = f.iloc[(abs((f - d).dt.days - 30)).argmin()]
        e2 = b.iloc[(abs((b - d).dt.days - 60)).argmin()]
        legs = {}
        for e in (e1, e2):
            p = x[x.expiration == e].pivot_table(index="strike", columns="right", values="mid").dropna()
            if len(p) < 3: break
            k0 = (p.C - p.P).abs().idxmin()
            legs[e] = (p, k0 + p.C[k0] - p.P[k0])
        if len(legs) < 2: continue
        F1 = legs[e1][1]
        common = legs[e1][0].index.intersection(legs[e2][0].index)
        if common.empty: continue
        K = common[np.abs(common - F1).argmin()]
        T1, T2 = (e1 - d).days / 365, (e2 - d).days / 365
        s1 = iv(legs[e1][0].C[K], legs[e1][1], K, T1)
        s2 = iv(legs[e2][0].C[K], legs[e2][1], K, T2)
        v = (s2 * s2 * T2 - s1 * s1 * T1) / (T2 - T1)
        if v <= 0: continue
        ff = (s1 - np.sqrt(v)) / np.sqrt(v)
        try:
            fb, bb = q.loc[(d, e1, K, "C")], q.loc[(d, e2, K, "C")]
        except KeyError:
            continue
        debit = (bb.mid + H * (bb.ask - bb.mid)) - (fb.mid - H * (fb.mid - fb.bid))
        xd = [t for t in days if t <= e1][-1]
        if xd <= d or debit <= 0: continue
        try:
            bx = q.loc[(xd, e2, K, "C")]
        except KeyError:
            continue
        try:
            fx = q.loc[(xd, e1, K, "C")]
            front_cost = fx.mid + H * (fx.ask - fx.mid)
        except KeyError:
            front_cost = 0.0   # no quote left on the expiry day: front worthless (near-ATM rarely; counted below)
        value = (bx.mid - H * (bx.mid - bx.bid)) - front_cost
        has_e = bool(((earn > np.datetime64(d)) & (earn <= np.datetime64(e2))).any())
        out.append(dict(tk=tk, date=d, ff=ff, s1=s1, s2=s2, debit=debit, ret=value / debit - 1, earn=has_e))
    return out


def line(r, label):
    if len(r) < 5: return f"  {label:<22} n {len(r)}"
    top = r.nlargest(max(1, len(r) // 100))
    return (f"  {label:<22} n {len(r):5d} mean {r.mean()*100:+6.1f}% median {r.median()*100:+6.1f}% win {(r>0).mean()*100:3.0f}% "
            f"mean w/o top1% {r.drop(top.index).mean()*100:+6.1f}%")


if __name__ == "__main__":
    rows = []
    for tk in TICKERS:
        t = trades(tk)
        print(tk, len(t), flush=True)
        rows += t
    df = pd.DataFrame(rows)
    df.to_csv("/tmp/forward_factor.csv", index=False)
    lines = [__doc__.split("\n")[0], ""]
    for name, sub in [("no earnings to back expiry", df[~df.earn]), ("all", df)]:
        lines.append(f"== {name}")
        sub = sub.assign(q=pd.qcut(sub.ff, 5, labels=False))
        for era, e in [("2020-22", sub[sub.date < "2023-01-01"]), ("2023+", sub[sub.date >= "2023-01-01"]), ("all years", sub)]:
            lines.append(f" {era}")
            for k in range(5):
                g = e[e.q == k]
                lines.append(line(g.ret, f"FF q{k+1} ({g.ff.min():+.2f}..{g.ff.max():+.2f})" if len(g) else f"q{k+1}"))
            lines.append(line(e[e.ff > 0.2].ret, "FF > 0.2"))
            lines.append(line(e.ret, "every entry"))
    lines.append("== FF > 0.2, no earnings, per ticker")
    for tk, g in df[(~df.earn) & (df.ff > 0.2)].groupby("tk"):
        lines.append(line(g.ret, tk))
    txt = "\n".join(lines)
    print(txt)
    open("engine/reports/forward_factor.txt", "w").write(txt + "\n")
