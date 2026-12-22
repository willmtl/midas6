"""Item 6, counterfactual portfolio simulator on the flagship rotation book (engine/.cache/studies/flagship_history.json,
monthly picks 2016-08..2026-11: ticker, sector ETF, relative weight normalized to the exposure; cash at 0%). Prices = DB closes (price
only, no dividends; a delisted pick is held at its last close, i.e. becomes cash). One pot of capital, no overlap, no
leverage: a book is bought at one close and sold at the close where the next book is bought.
Variants (each a full daily book, same weights):
  base     = buy at close(formation date), sell at close(next formation date)
  delay1   = whole schedule one session late (buy formation+1, sell next formation+1; sell funds the next buy)
  hold+5   = old book held 5 extra sessions; with one pot the next book can only be bought when that cash is freed, so
             the schedule shifts 5 sessions (= delay5). Diagnostic: old picks minus new picks over those 5 sessions.
  etf      = each pick replaced by its own sector ETF ("the underlying")
  spy      = SPY at the same exposure (benchmark substitute)
Tests: monthly paired differences (variant - base), IS 2020-23 / OOS 2024+, BH over the set. Last full month Nov 2026.
Not covered: cash/collateral of the options wheel (needs live fill logs and 15:50 chains)."""
import json, numpy as np, pandas as pd, ttt_common as C

H = json.load(open("/app/engine/.cache/studies/flagship_history.json"))
M = [m for m in H["months"] if m.get("picks")]
for m in M:                                                       # weights are relative (1 or 4): normalize to the exposure
    tw = sum(p["weight"] for p in m["picks"]); ex_ = m.get("exposure", 1.0) or 1.0
    for p in m["picks"]:
        p["weight"] = p["weight"] / tw * ex_
tk = sorted({p["ticker"] for m in M for p in m["picks"]} | {p.get("etf") for m in M for p in m["picks"] if p.get("etf")} | {"SPY"})
px = C.closes(tk, start="2016-01-01")
px = px[px.index <= "2026-12-21"]
idx = px.index
have = set(px.columns[px.notna().sum() > 20])
print(f"months {len(M)}; tickers {len(tk)}; with DB closes {len(have)}; missing {sorted(set(tk) - have)[:40]}")
A = px.values; col = {t: k for k, t in enumerate(px.columns)}
pos = lambda d: int(idx.searchsorted(pd.Timestamp(d)))          # first session on/after d

def legs(kind):
    out = []
    for m in M:
        ws = {}
        if kind == "spy":
            ws["SPY"] = sum(p["weight"] for p in m["picks"])
        else:
            for p in m["picks"]:
                t = p.get("etf") if kind == "etf" else p["ticker"]
                if t in have:
                    ws[t] = ws.get(t, 0) + p["weight"]
        out.append((pos(m["date"]), pos(m["ndate"]) if m.get("ndate") else len(idx) - 1, ws))
    return out

def daily(kind, k=0):
    r = pd.Series(0.0, idx)
    for e0, e1, ws in legs(kind):
        a, b = e0 + k, min(e1 + k, len(idx) - 1)
        if a >= b:
            continue
        V = np.zeros(b - a + 1); cash = 1 - sum(ws.values())
        for t, w in ws.items():
            s = pd.Series(A[a:b + 1, col[t]]).ffill().values
            if not np.isfinite(s[0]):
                cash += w; continue
            V += w * s / s[0]
        V += cash
        r.iloc[a + 1:b + 1] = V[1:] / V[:-1] - 1
    return r[:"2026-11-30"]

books = {"base": daily("pick"), "delay1": daily("pick", 1), "hold+5 (= delay5)": daily("pick", 5),
         "etf substitute": daily("etf"), "spy substitute": daily("spy")}
# validation against the stored per-pick returns
chk = []
for m in M:
    e0, e1 = pos(m["date"]), pos(m["ndate"]) if m.get("ndate") else None
    for p in m["picks"]:
        if e1 and p["ticker"] in have and p.get("ret") is not None:
            s = A[e0:e1 + 1, col[p["ticker"]]]; s = pd.Series(s).ffill().values
            if np.isfinite(s[0]):
                chk.append((p["ret"], s[-1] / s[0] - 1, p.get("delisted", False)))
chk = pd.DataFrame(chk, columns=["stored", "db", "delisted"])
scale = 100 if chk.stored.abs().median() > .5 else 1
chk["stored"] = chk.stored / scale
val = (f"Per-pick check vs stored returns: n {len(chk)}, corr {chk.stored.corr(chk.db):.3f}, median |diff| "
       f"{(chk.stored - chk.db).abs().median() * 100:.2f} pp, |diff|>5pp {((chk.stored - chk.db).abs() > .05).mean() * 100:.1f}% "
       f"(stored returns include dividends / delisting values; DB closes are price only).")
bk = books["base"].reindex(idx).fillna(0).values
seg = pd.DataFrame([(m["basket_ret"], np.prod(1 + bk[pos(m["date"]) + 1:pos(m["ndate"]) + 1]) - 1) for m in M
                    if m.get("ndate") and m.get("basket_ret") is not None and m["ndate"] <= "2026-11-30"], columns=["stored", "db"])
val += (f" Monthly book check vs stored basket_ret: n {len(seg)}, corr {seg.stored.corr(seg.db):.3f}, mean stored "
        f"{seg.stored.mean() * 100:.2f}% vs DB {seg.db.mean() * 100:.2f}% per month.")

mon = pd.DataFrame({k: (1 + v).groupby(v.index.to_period("M")).prod() - 1 for k, v in books.items()})
mon = mon[mon.index >= pd.Period("2020-01")]
rows = []
for k in list(books)[1:]:
    d = (mon[k] - mon["base"]) * 100
    i, o = d[:"2023-12"], d["2024-01":]
    rows.append(dict(item=6, test=f"{k} - base (monthly %)", d_is=i.mean(), t_is=C.tstat(i), d_oos=o.mean(), t_oos=C.tstat(o),
                     d_all=d.mean(), t_all=C.tstat(d), nA=len(d), nB=np.nan))
# extra-hold diagnostic: during the 5 sessions after each rebalance, old picks minus new picks
ex = []
L = legs("pick")
for (e0, e1, old), (_, _, new) in zip(L[:-1], L[1:]):
    if e1 + 5 >= len(idx):
        continue
    def g(ws):
        v, n = 0.0, 0.0
        for t, w in ws.items():
            s = pd.Series(A[e1:e1 + 6, col[t]]).ffill().values
            if np.isfinite(s[0]):
                v += w * (s[-1] / s[0] - 1); n += w
        return v / n if n else np.nan
    ex.append(dict(d=idx[e1], x=(g(old) - g(new)) * 100))
EX = pd.DataFrame(ex).dropna(); EX = EX[EX.d <= "2026-11-30"]
for lab, sub in (("old-new picks, 5 sessions after rebalance (%)", EX),):
    i, o = sub[sub.d <= C.IS[1]].x, sub[sub.d >= C.OOS[0]].x
    rows.append(dict(item=6, test=lab, d_is=i.mean(), t_is=C.tstat(i), d_oos=o.mean(), t_oos=C.tstat(o), d_all=sub.x.mean(),
                     t_all=C.tstat(sub.x), nA=len(sub), nB=np.nan))
T = C.judge(rows)

lines = [C.MHEAD]
for k, v in books.items():
    for lab, (a, b) in {"IS": C.IS, "OOS": C.OOS}.items():
        lines.append(C.fmt_metrics(f"{k} {lab}", v[a:b]))
tl = []
for k in list(books)[1:]:
    d = (mon[k] - mon["base"]) * 100
    for lab, sl in (("IS", slice(None, "2023-12")), ("OOS", slice("2024-01", None))):
        tl.append(dict(group=f"{k} - base {lab}", **C.tails(d[sl])))
for lab, sub in (("IS", EX[EX.d <= C.IS[1]]), ("OOS", EX[EX.d >= C.OOS[0]])):
    tl.append(dict(group=f"old-new 5d {lab}", **C.tails(sub.x)))
TL = pd.DataFrame(tl).set_index("group").round(2)
# big wins: does the base edge over SPY come from a few months?
dsp = (mon["base"] - mon["spy substitute"]) * 100
big = dsp.sort_values(ascending=False)
bw = (f"Base minus SPY substitute, % per month: mean {dsp.mean():.2f}; without the best 3 months {big.iloc[3:].mean():.2f}; "
      f"best 3 {', '.join(f'{p}: {v:+.1f}' for p, v in big.head(3).items())}.")
body = (val + "\n\n## Tests (variant - base, % per month)\n\n```\n" + T.round(3).to_string() + "\n```\n\n## Books (daily, 2020+)\n\n" +
        "\n".join(lines) + "\n\n## Tails of the paired differences\n\n```\n" + TL.to_string() + "\n```\n\n" + bw + "\n")
C.write("ttt_6_counterfactual", __doc__, body)
