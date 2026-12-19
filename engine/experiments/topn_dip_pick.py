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
from engine.experiments.mag7_dip_pick import episodes

NS = (20, 50, 100)
KS = (1, 3, 5)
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
    return f"{eq.iloc[-1] ** (1 / yrs) - 1:+6.1%} Sh {r.mean() / r.std() * 252 ** .5:4.2f} DD {(eq / eq.cummax() - 1).min():6.1%}"


def main():
    qqq = data.bars("QQQ", "2016-12-01").adj_close; qr = qqq.pct_change(); idx = qqq.index
    eps = {dd: [e for e in episodes(qqq, dd) if e[1] >= START] for dd in (0.10, 0.07)}
    days = sorted({d for es in eps.values() for e in es for d in (e[1], e[3]) if d is not None})
    unis = {d: universe(d) for d in days}
    px = prices(sorted({t for u in unis.values() for t in u}), idx); ret = px.pct_change()
    print("cell = pick mean / excess vs top-N ew, t, hit")
    for dd, es in eps.items():
        rows = []; book = {}
        for peak, dip, tr, bo, end in es:
            for kind, day in (("dip", dip), ("bounce", bo)):
                if day is None:
                    continue
                i = idx.get_loc(day); j_end = idx.get_loc(end)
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
                    if kind == "dip":
                        seg = slice(i + 1, j_end + 1)
                        for s, v in sel.items():
                            book.setdefault((n, s), []).append(ret[v].iloc[seg].fillna(0).mean(axis=1))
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
        qb = pd.concat([qr.iloc[idx.get_loc(e[1]) + 1:idx.get_loc(e[4]) + 1] for e in es]).reindex(full.index).fillna(0)
        print(f"  QQQ dips-only {stats(qb)}")
        for (n, s), parts in sorted(book.items()):
            if s in ("ew", "fall1", "fall3", "fall5", "vol1", "vol3", "vol5", "beta1", "beta3", "beta5", "asym1", "asym3", "rs3"):
                r = pd.concat(parts).groupby(level=0).mean().reindex(full.index).fillna(0)
                print(f"  N{n:<3} {s:6} {stats(r)}")
        print(ep[(ep.kind == "dip") & (ep.hold == "end")].pivot_table(index="day", columns="n", values=["fall1_tk", "vol1_tk"], aggfunc="first").to_string())


if __name__ == "__main__":
    main()
