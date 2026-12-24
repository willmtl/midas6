"""Short-side leads re-priced with real IBKR borrow (engine.data.borrow(), IBorrowDesk) instead of a flat fee.
  shell    8-K Item 5.06 shell exits (de-SPAC / reverse merger), first filing per company, entry >= $5, hold 126 sessions
           (auditor_scan.shells; old book: 20%/yr flat)
  auditor  8-K Item 4.01 auditor resignations, entry >= $5, no SPAC/name-change deal, hold 126 (auditor_scan.study; old: 0-20% flat)
  atm      8-K "at-the-market offering" (buyback_8k efts), prior close >= $3, 20-day median dollar volume $1-10M, hold 21
           (merger_arb side -1 small/21 cell; old: 20%/yr flat)
Short at the open of the first session after the filing date, cover at the close h sessions later (delisted: last close).
Shell/auditor prices: data.bars adjusted (auditor_scan.prices); atm: grouped panel (gap_news.panel, rows near splits dropped).
Borrow: last IB row in the 7 days before entry (fee, available); fee of each held day (carried forward) /360 on the marked
position. Not shortable = no IB row or available 0 at entry. Excess = short return minus a short SPY over the same days.
Costs 25 bp a side. IS <= 2023, OOS 2024+.
  deck-stack exec backend -- timeout 2h env THREADS=1 python -W ignore -m engine.experiments.short_leads_real_borrow"""
import contextlib, io
import numpy as np, pandas as pd
from engine import data
from engine.experiments import auditor_scan as A, buyback_8k
from engine.experiments.gap_news import panel

COST, FLAT = .0025, 20.0
SPY = data.bars("SPY", "2015-01-01")

def path_bars(tk, filed, hold):   # adjusted open/close path after the filing, or None
    b = A.prices(tk, 2015)
    px = b.loc[b.index > pd.Timestamp(filed)]
    if px.empty or (px.index[0] - pd.Timestamp(filed)).days > 7 or px.open.iloc[0] < 5: return None
    dead = px.index[-1] < SPY.index[-1] - pd.Timedelta(days=10)
    if len(px) <= hold and not dead: return None
    px = px.iloc[:hold + 1]
    return pd.DataFrame({"open": px.adj_open, "close": px.adj_close, "raw": px.open})

def edgar_events():
    out = []
    ev = A.changes("2015-01-01", pd.Timestamp.now("America/New_York").date(), A.shell_exits, "shell")
    ev = A.resolve(ev.sort_values("filed").drop_duplicates("cik")).dropna(subset=["ticker"])
    out += [("shell", t, f, 126) for t, f in zip(ev.ticker, ev.filed)]
    ev = A.changes("2015-01-01", pd.Timestamp.now("America/New_York").date())
    ev = A.resolve(ev[ev.resignation].drop_duplicates(["cik", "filed"])).dropna(subset=["ticker"])
    out += [("auditor", t, f, 126) for t, f, c in zip(ev.ticker, ev.filed, ev.cik) if not A.deal_flag(A.cik_meta(c), f)]
    return out

def atm_paths():
    with contextlib.redirect_stdout(io.StringIO()):
        ms = [str(p) for p in pd.period_range("2016-10", pd.Timestamp.today().to_period("M") - 1, freq="M")]
        f = pd.concat([buyback_8k.month(m, '"at-the-market offering"') for m in ms])
    f["ticker"] = f.name.str.extract(r"\(([A-Z]{1,5})[,)]")[0]
    f = f.dropna().assign(filed=lambda x: pd.to_datetime(x.filed)).sort_values("filed")
    keep, last = [], {}
    for tk, d in zip(f.ticker, f.filed):
        ok = tk not in last or (d - last[tk]).days > 90
        keep.append(ok); last[tk] = d if ok else last[tk]
    e = f[keep]
    p = panel()
    p = p[p.ticker.isin(set(e.ticker))]
    p["dvol"] = (p.close * p.volume).groupby(p.ticker).transform(lambda v: v.shift().rolling(20, min_periods=10).median())
    p["prev"] = p.groupby("ticker").close.shift()
    g = {t: x.set_index("date") for t, x in p.groupby("ticker")}
    for t, d in zip(e.ticker, e.filed):
        x = g.get(t)
        if x is None: continue
        x = x[x.index > d]
        if x.empty or (x.index[0] - d).days > 7 or not (x.prev.iloc[0] >= 3 and 1e6 <= x.dvol.iloc[0] <= 1e7): continue
        x = x.iloc[:22]
        if (x.index[-1] - x.index[0]).days > 45: continue   # bars dropped near a split: skip
        yield "atm", t, d, pd.DataFrame({"open": x.open, "close": x.close, "raw": x.open})

def jobs():
    for lead, t, f, h in edgar_events():
        try: w = path_bars(t, f, h)
        except Exception as ex: print(lead, t, f, "skipped", type(ex).__name__, flush=True); continue
        if w is not None: yield lead, t, pd.Timestamp(f), w
    yield from atm_paths()

J = list(jobs())
print("events with prices", pd.Series([j[0] for j in J]).value_counts().to_dict(), flush=True)
B = pd.read_parquet(data.ROOT / "iborrowdesk" / "usa.parquet", columns=["ticker", "date", "fee", "available"],
                    filters=[("ticker", "in", sorted({j[1] for j in J}))])
B = {t: g.groupby("date")[["fee", "available"]].max().sort_index() for t, g in B.groupby("ticker", observed=True)}   # several conids: max
rows = []
for lead, t, f, w in J:
    o, d0, d1 = w.open.iloc[0], w.index[0], w.index[-1]
    b = B.get(t)
    pre = b[(b.index < d0) & (b.index >= d0 - pd.Timedelta(days=7))] if b is not None else None
    fee0, av0 = (pre.fee.iloc[-1], pre.available.iloc[-1]) if pre is not None and len(pre) else (np.nan, np.nan)
    if b is not None:
        hb = b.reindex(b.index.union(w.index)).ffill().reindex(w.index)
        fee, avmin = hb.fee.fillna(fee0), hb.available.min()
    else:
        fee, avmin = pd.Series(np.nan, w.index), np.nan
    days = np.diff(np.r_[w.index.values, (d1 + pd.Timedelta(days=1)).to_datetime64()]).astype("timedelta64[D]").astype(int)
    mark = w.close / o * days / 360
    gross = -(w.close.iloc[-1] / o - 1)
    s0, s1 = SPY.adj_open.asof(d0), SPY.adj_close.asof(d1)
    rows.append(dict(lead=lead, t=t, filed=f, d0=d0, px=w.raw.iloc[0], fee0=fee0, av0=av0, feemax=fee.max(), avmin=avmin,
                     gross=gross, spy=-(s1 / s0 - 1), real=gross - (fee / 100 * mark).sum() - 2 * COST,
                     flat=gross - FLAT / 100 * mark.sum() - 2 * COST))
R = pd.DataFrame(rows)
R["oos"] = R.d0 >= "2024-01-01"; R["matched"] = R.fee0.notna(); R["shortable"] = R.av0 > 0
for c in ("real", "flat"): R[c + "_x"] = R[c] - R.spy
R.to_csv("engine/reports/short_leads_real_borrow_rows.csv", index=False)

def st(r):
    r = r.dropna()
    if len(r) < 3: return f"n {len(r)}"
    q, top = r.quantile([.05, .5]), max(1, len(r) // 20)
    return (f"n {len(r):4d} med {q[.5] * 100:+6.1f} win {(r > 0).mean():4.0%} ex-top5% mean {r.sort_values().iloc[:-top].mean() * 100:+6.1f} "
            f"p5 {q[.05] * 100:+6.1f} worst {r.min() * 100:+5.0f} best {r.max() * 100:+4.0f}")
out = ["% of entry notional, 25 bp a side; real = IB fee of each day; flat = 20%/yr; _x = minus short SPY (excess)"]
for lead, g in R.groupby("lead", sort=False):
    S = g[g.shortable]
    out += [f"\n==== {lead}: events {len(g)}, IB row at entry {g.matched.mean():.0%}, shortable (available > 0) {g.shortable.mean():.0%} "
            f"(IS {g.shortable[~g.oos].mean():.0%} OOS {g.shortable[g.oos].mean():.0%})",
            f"  entry fee (shortable): median {S.fee0.median():.1f}% p75 {S.fee0.quantile(.75):.1f}% p90 {S.fee0.quantile(.9):.0f}% "
            f"> 20%: {(S.fee0 > 20).mean():.0%}; fee rose >= 2x and +10 pts while held: {((S.feemax >= 2 * S.fee0) & (S.feemax >= S.fee0 + 10)).mean():.0%}; "
            f"available hit 0 while held: {(S.avmin == 0).mean():.0%}",
            f"  gross short, all events     {st(g.gross)}",
            f"  gross short, not shortable  {st(g.gross[~g.shortable])}"]
    for c in ("flat_x", "real_x", "real"):
        out += [f"  {c:7s} shortable all {st(S[c])}", f"  {'':7s} IS           {st(S[c][~S.oos])}", f"  {'':7s} OOS          {st(S[c][S.oos])}"]
    fb = pd.cut(S.fee0, [-1, 1, 10, 50, 1e9], labels=["<=1%", "1-10%", "10-50%", ">50%"])
    out += [f"  real_x fee {b:>6s} {st(x.real_x)}" for b, x in S.groupby(fb, observed=True)]
print("\n".join(out)); open("engine/reports/short_leads_real_borrow.txt", "w").write("\n".join(out) + "\n")
