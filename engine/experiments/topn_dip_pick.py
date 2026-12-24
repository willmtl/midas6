"""Dip pick on point-in-time top 20/50/100 US stocks by market cap (extends mag7_dip_pick).
Universe at each entry date: top 300 by dollar volume (Polygon grouped daily), then Polygon ticker details market_cap
as of that date, CS/ADRC, one ticker per CIK; top N by cap. Delisted names stay in (no survivorship); after a
delisting the last price is held (cash-out proxy). Episodes, entries (dip / bounce) and holds as in mag7_dip_pick.
Rules read at the entry close, pick top k of N: fall (deepest drop since the QQQ peak), beta (252d), vol (60d),
rs (60d return), asym (252d up-day beta minus down-day beta). Paired excess vs the top-N equal weight.
Book: buy the picks at the dip close, hold to the QQQ high, cash (0%) otherwise; daily CAGR/Sharpe/DD vs the same
timing in ew/QQQ and QQQ buy and hold.
  deck-stack exec backend -- python -m engine.experiments.topn_dip_pick"""
import json
import numpy as np
import pandas as pd
from engine import data
from engine.vol import bs_price
from engine.experiments.mag7_dip_pick import episodes

NS = (20, 50, 100)
KS = (1, 3, 5, 10)
HOLDS = (20, 60, "end")
START = pd.Timestamp("2018-01-01")
ALIAS = {"FB": "META"}  # bars("META") stitches FB history


def universe(day):
    d = day.strftime("%Y-%m-%d")
    def build():
        g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{d}", adjusted="false")
        top = sorted(g, key=lambda r: -r["c"] * r["v"])[:300]; rows = []
        for r in top:
            url = f"https://api.polygon.io/v3/reference/tickers/{r['T']}?date={d}&apiKey={data.os.environ['POLYGON_API_KEY']}"
            try:
                x = json.loads(data._get(url)).get("results", {})
            except Exception:
                continue
            if x.get("type") in ("CS", "ADRC") and x.get("market_cap"):
                rows.append(dict(tk=r["T"], cik=x.get("cik") or r["T"], cap=x["market_cap"]))
        return pd.DataFrame(rows)
    u = data._cached(f"topn/univ_{d}", build).sort_values("cap", ascending=False).drop_duplicates("cik")
    return [ALIAS.get(t, t) for t in u.tk.head(max(NS))]


def prices(tks, idx):
    out = {}
    for tk in tks:
        try:
            out[tk] = data.bars(tk, "2016-12-01").adj_close
        except Exception:
            pass
    return pd.DataFrame(out).reindex(idx).ffill(limit=None)


def scores(px, ret, qr, i, peak):
    live = px.columns[px.iloc[i - 252].notna() & px.iloc[i].notna()]
    w = ret[live].iloc[i - 251:i + 1]; q = qr.iloc[i - 251:i + 1]; up, dn = q > 0, q < 0
    beta = lambda m: w[m].apply(lambda c: c.cov(q[m])) / q[m].var()
    return pd.DataFrame({"fall": -(px.iloc[i][live] / px.loc[peak:px.index[i], live].max() - 1),
                         "beta": beta(q.notna()), "vol": w.iloc[-60:].std(),
                         "rs": px.iloc[i][live] / px[live].iloc[i - 60] - 1, "asym": beta(up) - beta(dn)})


def stats(r):
    eq = (1 + r).cumprod(); yrs = len(r) / 252
    return f"{eq.iloc[-1] ** (1 / yrs) - 1:+6.1%} Sh {r.mean() / r.std() * 252 ** .5:4.2f} DD {(eq / eq.cummax().clip(lower=1) - 1).min():6.1%}"


def hedged(p, rv, m, ivx, h=None, hrv=None, beta=1.0):
    """Daily returns of shares + 21-session puts (strike (1-m) x spot), rolled every 21 sessions, premium paid by
    selling shares (self-financing), modelled at IV = ivx x 60d RV + 0.4 x m (skew). h: put on this series (QQQ)
    instead of the stock, notional = beta x position."""
    u = p if h is None else h; vol = rv if h is None else hrv
    S, U = p.values, u.values; V, K, t0, q, n = [], None, 0, 1.0, 0.0
    for t in range(len(S)):
        T = max(21 - (t - t0), 0) / 252
        if K is None or T == 0:
            W = q * S[t] + (n * max(K - U[t], 0) if K is not None else 0)
            K, sig, t0, T = U[t] * (1 - m), ivx * vol.iloc[t] + 0.4 * m, t, 21 / 252
            per = beta * S[t] / U[t]; q = W / (S[t] + per * float(bs_price(U[t], K, T, sig, "P"))); n = q * per
        V.append(q * S[t] + n * float(bs_price(U[t], K, max(T, 1e-6), sig, "P")))
    v = pd.Series(V, p.index)
    return (v.diff() / v.shift()).iloc[1:]


def mdd(r):
    eq = (1 + r).cumprod(); return (eq / eq.cummax().clip(lower=1) - 1).min()


def dd_fixes(bk, full):
    """Drawdown cuts on the best rules; 'at QQQ DD' = exposure scaled so the max DD equals QQQ buy and hold's."""
    target = mdd(full)
    print(f"drawdown fixes (target DD = QQQ B&H {target:.1%})")
    for n, s in ((50, "beta3"), (50, "beta5"), (50, "beta10"), (20, "fall5"), (50, "vol3"), (50, "ew")):
        dip, bo, q = bk["dip", n, s], bk["bounce", n, s], bk["dip", n, "qqq"]
        for name, r in (("dip", dip), ("bounce", bo), ("half dip+half bounce", 0.5 * dip + 0.5 * bo),
                        ("50% picks+50% QQQ", 0.5 * dip + 0.5 * q)):
            sc = next(x for x in np.arange(3, 0, -0.01) if mdd(x * r) >= target)
            print(f"  N{n:<3} {s:6} {name:21} {stats(r)} | at QQQ DD x{sc:.2f} {stats(sc * r)}")
    for key in sorted(k for k in bk if "put" in k[2]):
        r = bk[key]; sc = next(x for x in np.arange(3, 0, -0.01) if mdd(x * r) >= target)
        print(f"  N{key[1]:<3} {key[2]:13} dip {stats(r)} | at QQQ DD x{sc:.2f} {stats(sc * r)}")
    q = bk["dip", 50, "qqq"]; sc = next(x for x in np.arange(3, 0, -0.01) if mdd(x * q) >= target)
    print(f"  QQQ dips-only scaled x{sc:.2f} {stats(sc * q)}")


def main():
    qqq = data.bars("QQQ", "2016-12-01").adj_close; qr = qqq.pct_change(); idx = qqq.index
    eps = {dd: [e for e in episodes(qqq, dd) if e[1] >= START] for dd in (0.10, 0.07)}
    days = sorted({d for es in eps.values() for e in es for d in (e[1], e[3]) if d is not None})
    unis = {d: universe(d) for d in days}
    px = prices(sorted({t for u in unis.values() for t in u}), idx); ret = px.pct_change()
    rv = ret.rolling(60).std() * 252 ** .5; qrv = qr.rolling(60).std() * 252 ** .5
    print("cell = pick mean / excess vs top-N ew, t, hit")
    for dd, es in eps.items():
        rows = []; book = {}
        for peak, dip, tr, bo, end in es:
            for kind, day in (("dip", dip), ("bounce", bo)):
                if day is None:
                    continue
                i = idx.get_loc(day); j_end = min(idx.get_loc(end) + 1, len(idx) - 1)   # end = last underwater close: hold through the new-high session
                for n in NS:
                    u = [t for t in unis[day][:n] if t in px]
                    sc = scores(px[u], ret[u], qr, i, peak)
                    sel = {f"{rule}{k}": sc[rule].nlargest(k).index for rule in sc for k in KS}
                    sel["ew"] = sc.index
                    for h in HOLDS:
                        j = j_end if h == "end" else min(i + h, len(idx) - 1)
                        r = px[sc.index].iloc[j] / px[sc.index].iloc[i] - 1
                        rows.append(dict(kind=kind, n=n, hold=h, day=day.date(), qqq=qqq.iloc[j] / qqq.iloc[i] - 1,
                                         **{s: r[v].mean() for s, v in sel.items()}, fall1_tk=sel["fall1"][0], vol1_tk=sel["vol1"][0]))
                    seg = slice(i + 1, j_end + 1)
                    for s, v in sel.items():
                        book.setdefault((kind, n, s), []).append(ret[v].iloc[seg].fillna(0).mean(axis=1))
                    if kind == "dip":
                        book.setdefault((kind, n, "qqq"), []).append(qr.iloc[seg])
                    if kind == "dip" and (n, ) in ((50, ), (20, )):
                        rule = "beta3" if n == 50 else "fall5"; seg2 = slice(i, j_end + 1)
                        b = sc.beta[sel[rule]]
                        for m in (0.0, 0.05, 0.10):
                            book.setdefault((kind, n, f"{rule}_put{int(m * 100)}"), []).append(pd.concat(
                                [hedged(px[v].iloc[seg2], rv[v].iloc[seg2], m, 1.1) for v in sel[rule]], axis=1).fillna(0).mean(axis=1))
                            book.setdefault((kind, n, f"{rule}_qput{int(m * 100)}"), []).append(pd.concat(
                                [hedged(px[v].iloc[seg2], None, m, 1.2, qqq.iloc[seg2], qrv.iloc[seg2], b[v]) for v in sel[rule]], axis=1).fillna(0).mean(axis=1))
        ep = pd.DataFrame(rows); ep.to_csv(data.ROOT / f"topn_dip_pick_{int(dd * 100)}.csv", index=False)
        rules = [c for c in ep if c[-1].isdigit()]
        print(f"\n=== QQQ dd >= {dd:.0%}: {ep[ep.kind == 'dip'].day.nunique()} episodes 2018+ ===")
        for (kind, n, h), g in ep.groupby(["kind", "n", "hold"], sort=False):
            x = g[rules].sub(g.ew, axis=0); t = x.mean() / x.std() * len(g) ** .5
            best = t.sort_values(ascending=False).index[:6]
            print(f"{kind:6} N{n:<3} {str(h):>3} n={len(g):2} ew {g.ew.mean():+.1%} qqq {g.qqq.mean():+.1%} | "
                  + "  ".join(f"{k} {g[k].mean():+.1%}/{x[k].mean():+.1%} t{t[k]:+.1f} {(x[k] > 0).mean():.0%}" for k in best))
        full = qr.loc[START:].fillna(0)
        print(f"book (dip close to QQQ high, cash between) 2018+ | QQQ B&H {stats(full)}")
        qb = pd.concat([qr.iloc[idx.get_loc(e[1]) + 1:idx.get_loc(e[4]) + 2] for e in es]).reindex(full.index).fillna(0)
        print(f"  QQQ dips-only {stats(qb)}")
        bk = {key: pd.concat(p).groupby(level=0).mean().reindex(full.index).fillna(0) for key, p in book.items()}
        dd_fixes(bk, full)
        for (kind, n, s), parts in sorted(book.items()):
            if kind == "dip" and s in ("ew", "fall1", "fall3", "fall5", "vol1", "vol3", "vol5", "beta1", "beta3", "beta5", "asym1", "asym3", "rs3"):
                r = pd.concat(parts).groupby(level=0).mean().reindex(full.index).fillna(0)
                print(f"  N{n:<3} {s:6} {stats(r)}")
        print(ep[(ep.kind == "dip") & (ep.hold == "end")].pivot_table(index="day", columns="n", values=["fall1_tk", "vol1_tk"], aggfunc="first").to_string())


if __name__ == "__main__":
    main()
