"""Item 65, American vs European model disagreement on the wheel's picks (QQQ, SPY replication; 16:15 EOD chains). Every
session, the expiry closest to 7 DTE (3-12): puts with BS |delta| 0.08-0.40 and calls 0.30-0.70 (the wheel's 0.20 put and 0.50
call neighbourhoods), re-priced with the IBKR-style tree (engine/vol.tree_iv_delta: CRR 100 steps, early exercise, cached
discrete dividends escrowed, ex-date 09:30). Per session: does the 0.20-delta put / 0.50-delta call strike change between BS
and tree (strike selection), IV gap tree-BS in vol pts (signal level), and where the pick changes, the paired P&L difference
of the two picks (sell at the bid, hold to expiry, % of strike, fee 0.65). Split by whether an ex-dividend date falls before
the expiry (the only time the models should differ much at 7 DTE). Week-clustered t, IS 2020-23 / OOS 2024+, BH across the item.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_65_american_european.py
shortcut: liquidity filter as live (spread <= 10% mid + 0.05); 'rejects a plausible signal' is covered by the IV gap (any IV
  threshold signal moves by it), not by replaying each signal; calls held to expiry ignore early assignment before ex-date."""
import glob
import numpy as np, pandas as pd
from engine.data import ROOT
from engine.vol import tree_iv_delta, YEAR_SECONDS
from engine.experiments._chain_common import chain, spot, split_row, judge, tails_split, write, fmt, FEE


def divs(tk):
    f = sorted(glob.glob(str(ROOT / "dividends" / f"{tk}_*.parquet")))[-1]
    d = pd.read_parquet(f); d["ex"] = pd.to_datetime(d.ex_dividend_date)
    return d.set_index("ex").cash_amount.sort_index()


def study(tk):
    C = chain(tk); B = spot(tk); D = divs(tk)
    c = C[C.ok & ((C.ask - C.bid) <= .10 * C.mid + .05) & C.delta.notna() & C.dte.between(3, 12)].copy()
    c["dd"] = (c.dte - 7).abs(); c = c[c.dd == c.groupby("date").dd.transform("min")]
    c = c[((c.right == "P") & c.delta.abs().between(.08, .40)) | ((c.right == "C") & c.delta.between(.30, .70))].reset_index(drop=True)
    c["exdiv"] = [bool(((D.index > d) & (D.index <= e)).any()) for d, e in zip(c.date, c.expiration)]
    c["tiv"], c["tdelta"] = np.nan, np.nan
    for rt in ("C", "P"):
        m = (c.right == rt) & ~c.exdiv                                    # no dividend inside: one batch
        iv, de = tree_iv_delta(c.mid[m].values, c.S[m].values, c.strike[m].values, c["T"][m].values, rt, c.r[m].values)
        c.loc[m, "tiv"], c.loc[m, "tdelta"] = iv, de
        for (d, r), g in c[(c.right == rt) & c.exdiv].groupby(["date", "r"]):  # per session with its own dividend schedule
            dv = [(((x - d).days * 86400 - 6.75 * 3600) / YEAR_SECONDS, cash) for x, cash in D[(D.index > d) & (D.index <= g.expiration.max())].items()]
            iv, de = tree_iv_delta(g.mid.values, g.S.values, g.strike.values, g["T"].values, rt, r, dv)
            c.loc[g.index, "tiv"], c.loc[g.index, "tdelta"] = iv, de
    c["pnl"] = np.where(c.expiration.isin(B.index), 100 * (c.bid - np.maximum(np.where(c.right == "P", 1, -1) *
                        (c.strike - c.expiration.map(B.close)), 0) - FEE / 100) / c.strike, np.nan)
    return c


rows, txt = [], []
for tk in ("QQQ", "SPY"):
    c = study(tk)
    for rt, tgt in (("P", .20), ("C", .50)):
        x = c[(c.right == rt) & c.tdelta.notna()]
        pk = []
        for d, g in x.groupby("date"):
            b = g.loc[(g.delta.abs() - tgt).abs().idxmin()]; t = g.loc[(g.tdelta.abs() - tgt).abs().idxmin()]
            a = g.loc[(g.delta.abs() - .5).abs().idxmin()]
            pk.append(dict(date=d, exdiv=b.exdiv, change=b.strike != t.strike, dK=t.strike - b.strike, gap=100 * (a.tiv - a.iv),
                           gap_pick=100 * (b.tiv - b.iv), dpnl=t.pnl - b.pnl, bpnl=b.pnl))
        P = pd.DataFrame(pk).set_index("date")
        for ex in (False, True):
            q = P[P.exdiv == ex]
            txt.append(f"{tk} {'put 0.20' if rt == 'P' else 'call 0.50'} {'ex-div inside' if ex else 'no ex-div'}: sessions {len(q)}, "
                       f"pick changes {100 * q.change.mean():.1f}% (tree strike higher {100 * (q.dK > 0).mean():.1f}%, lower {100 * (q.dK < 0).mean():.1f}%), "
                       f"ATM IV gap tree-BS median {q.gap.median():.2f} vp (q10 {q.gap.quantile(.1):.2f}, q90 {q.gap.quantile(.9):.2f}), "
                       f"at the pick {q.gap_pick.median():.2f} vp")
            lab = f"{tk} {rt} {'exdiv' if ex else 'nodiv'}"
            rows.append(split_row(f"{lab}: pick-change rate", q.change.astype(float)))
            rows.append(split_row(f"{lab}: ATM IV gap tree-BS vp", q.gap))
            rows.append(split_row(f"{lab}: P&L tree pick - BS pick % K (changed only)", q.dpnl[q.change]))
        if tk == "QQQ" and rt == "P":
            txt.append("\nQQQ put, P&L tree pick - BS pick on changed sessions (% K):\n```\n" + tails_split(P.dpnl[P.change]).to_string() + "\n```\n")
R = judge(rows)
body = "\n".join(txt) + "\n\n## Tests (week-clustered; BH across all rows)\n\n" + fmt(R) + "\n"
pr = R[R.test.str.contains("P&L") & R["pass"]]
body += ("\n**Verdict:** the models disagree mechanically (rate/gap rows are descriptive, a nonzero rate 'passes' trivially); "
         "decision-relevant P&L difference of the pick " + ("passes: " + "; ".join(pr.test) if len(pr) else "passes in no row") + ".\n")
write("ttt_65_american_european", __doc__, body)
