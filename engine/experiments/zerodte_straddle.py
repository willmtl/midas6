"""Long SPXW 0DTE straddles intraday: can a conditioned long straddle reach Sharpe 3? (follow-up to long_straddle_search,
whose daily-close entries never did). ThetaData 1-minute NBBO (cache from dl_chain1m.py), 2021..2026.
Spot each minute = put-call parity at the strike where |C - P| is smallest. ATM straddle (strike nearest spot) bought at
the ask at an entry minute (09:35 .. 15:30), sold at the bid 5 / 15 / 30 / 60 minutes later, or held to the close and
settled at |spot 15:59 - K| (shortcut: parity spot at 15:59 stands in for the 16:00 SPX settlement). $0.65 a leg. FILL=mid: in and out at mid (upper bound).
Signals known at entry (quantiles expanding over past days, same entry minute, 120-day warm-up):
  realized/implied  1-minute realized vol since 09:31 over the straddle's implied (straddle ~ 0.8 sigma S sqrt(T)): top 20%
  cheap             premium / spot bottom 20%;  gap |open / prev 15:59 spot - 1| top 20%;  prev day |move| top 20%
  events            FOMC decision day (statement at 14:00), CPI day (08:30 release); lists from event_straddles.py
Book: one trade a day when the signal is on, else cash; Sharpe = mean / sd of daily returns on premium * sqrt(252).
Halves 2021..2023 | 2024+; pass = Sharpe >= 3 in both. Tails per trade (q10 / q50 / q90, mean without the top 5%).
  cd backend && deck-stack exec backend -- env PYTHONPATH=/app timeout 2h python -m engine.experiments.zerodte_straddle"""
import glob
import os
import re
from pathlib import Path
import numpy as np
import pandas as pd

ev = (Path(__file__).parent / "event_straddles.py").read_text()   # event lists, parsed as dale_iron_fly does
FOMC, CPI = (pd.to_datetime(re.search(rf'{k} = """(.*?)"""', ev, re.S).group(1).split()) for k in ("FOMC", "CPI"))

ENTRIES = ["09:35", "10:00", "11:00", "12:00", "13:00", "13:55", "14:30", "15:00", "15:30"]
EXITS = [5, 15, 30, 60, "close"]
FEE = 0.0065   # $0.65 a contract, in index points
IN, OUT = ("mid", "mid") if os.environ.get("FILL") == "mid" else ("ask", "bid")   # FILL=mid: upper bound, no spread paid

rows = {}
for fp in sorted(glob.glob("/app/engine/.cache/chain1m/SPXW/*.parquet")):
    d = pd.read_parquet(fp)
    day = pd.Timestamp(os.path.basename(fp)[:8])
    d = d[(d.expiration == day) & (d.bid > 0) & (d.ask >= d.bid)]
    if d.empty:
        continue
    d["t"] = d.timestamp.dt.strftime("%H:%M")
    d["mid"] = (d.bid + d.ask) / 2
    w = d.pivot_table(index=["t", "strike"], columns="right", values=["bid", "ask", "mid"])
    m = w["mid"].dropna()
    par = (m.C - m.P).abs().groupby(level=0).idxmin()
    S = pd.Series({t: k + m.C[(t, k)] - m.P[(t, k)] for t, (_, k) in par.items()}).sort_index()
    if "09:31" not in S or "15:59" not in S:
        continue
    lr = np.log(S[S.index >= "09:31"]).diff()
    r = {"open": S["09:31"], "close": S["15:59"]}
    for e in ENTRIES:
        if e not in S:
            continue
        ks = m.loc[e].index
        k = ks[np.abs(ks - S[e]).argmin()]
        try:
            cost = w[IN].loc[(e, k)].sum() + 2 * FEE
        except KeyError:
            continue
        left = (pd.Timestamp(f"{day.date()} 16:00") - pd.Timestamp(f"{day.date()} {e}")).seconds / 60
        rv = lr[lr.index <= e].std() * np.sqrt(390)
        r[(e, "prem")] = cost / S[e]
        r[(e, "rr")] = rv / (cost / (0.8 * S[e] * np.sqrt(left / 390)))
        for x in EXITS:
            if x == "close":
                r[(e, x)] = (abs(S["15:59"] - k)) / cost - 1
                continue
            t1 = (pd.Timestamp(f"2000-01-01 {e}") + pd.Timedelta(minutes=x)).strftime("%H:%M")
            try:
                b = w[OUT].loc[(t1, k)]
                r[(e, x)] = (b.C + b.P - 2 * FEE) / cost - 1
            except KeyError:
                pass
    rows[day] = r
D = pd.DataFrame(rows).T.sort_index()
days = D.index
print(f"SPXW 0DTE: {len(days)} days {days[0].date()}..{days[-1].date()}", flush=True)

hi = lambda s, q=0.8: s > s.expanding(120).quantile(q).shift(1)
lo = lambda s, q=0.2: s < s.expanding(120).quantile(q).shift(1)
prev = D.close.shift(1)
gap, pmove = (D.open / prev - 1).abs(), (D.close / D.open - 1).abs().shift(1)
fomc, cpi = pd.Series(days.isin(FOMC), days), pd.Series(days.isin(CPI), days)
out = []
for e in ENTRIES:
    sig = {"all": pd.Series(True, days), "realized/implied top20%": hi(D[(e, "rr")]), "cheap prem bottom20%": lo(D[(e, "prem")]),
           "gap top20%": hi(gap), "prev day move top20%": hi(pmove), "FOMC day": fomc, "CPI day": cpi,
           "realized/implied top20% + cheap": hi(D[(e, "rr")]) & lo(D[(e, "prem")])}
    for x in EXITS:
        y = D.get((e, x))
        if y is None:
            continue
        for sn, s in sig.items():
            s = s.fillna(False).astype(bool)
            row = [e, x, sn]
            for a, b in (("2021", "2023-12-31"), ("2024", "2026-12-31"), ("2021", "2026-12-31")):
                br = y[a:b].where(s[a:b], 0.0).fillna(0.0)
                row += [br.mean() / br.std() * np.sqrt(252) if br.std() > 0 else np.nan, int((s[a:b] & y[a:b].notna()).sum())]
            t = y[s].dropna()
            row += [t.quantile(.1), t.median(), t.quantile(.9), t.mean(), t[t < t.quantile(.95)].mean()] if len(t) else [np.nan] * 5
            out.append(row)
T = pd.DataFrame(out, columns=["entry", "exit", "signal", "sh1", "n1", "sh2", "n2", "sh", "n", "q10", "q50", "q90", "mean", "trim"])
T["pass"] = (T.sh1 >= 3) & (T.sh2 >= 3)
txt = [f"SPXW 0DTE ATM straddle, fills {IN} in / {OUT} out, {len(days)} days; pass (Sharpe >= 3 both halves): {int(T['pass'].sum())} of {len(T)}",
       T.sort_values("sh", ascending=False).head(40).round(3).to_string(index=False),
       "\nAlways-on rows:", T[T.signal == "all"].round(3).to_string(index=False)]
print("\n".join(txt))
p = "/app/engine/reports/zerodte_straddle" + ("_mid" if IN == "mid" else "") + ".md"
open(p + ".tmp", "w").write(__doc__ + "\n```\n" + "\n".join(txt) + "\n```\n")
os.replace(p + ".tmp", p)
