"""Item 41, options liquidity deterioration (QQQ, SPY replication; 16:15 EOD only). Wheel bucket = puts |delta| 0.15-0.25,
5-9 DTE (calls 0.40-0.60 for the call leg). Daily bucket median relative spread (ask-bid)/mid over valid quotes (bid > 0,
ask >= bid; crossed/one-sided removed; 'traded' variant also drops volume == 0 contracts as stale). Abnormal spread = log(rs /
prior-21-session median). To separate underlying volatility from liquidity, log rs is regressed on log ATM IV, log |return| of
the day and log bucket premium (tick-size effect) on IS 2020-23 only, applied unchanged to OOS: the residual is the liquidity
part. Tests: (a) does a wide residual (top quintile) predict next-session |return| / (IV/sqrt 252) beyond IV, (b) next-session
spread persistence, (c) wheel trade: sell the 0.20-delta ~7-DTE put at the bid, hold to expiry (P&L per strike notional, fee
0.65): wide-day trades vs the rest (skipping them = losing their P&L), and a weekly-cycle curve that waits (up to 4 sessions)
instead of selling on a wide day vs always selling; Sharpe and Omega per cycle.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_41_liquidity.py
shortcut: no time-of-day dimension (EOD only; the 'same time of day' comparison needs intraday chains) and the 16:15 closing
  NBBO is wider than the tradable 15:50 quote, so levels overstate cost; the relative ranking is what is tested."""
import numpy as np, pandas as pd
from engine.experiments._chain_common import chain, spot, split_row, judge, tails_split, write, fmt, metrics, IS, FEE


def welch_row(test, s, flag, grp=None):
    """wide minus normal; grp (Series of keys, e.g. expiry) averages overlapping trades per key and flag first."""
    o = dict(test=test)
    s = pd.Series(s); flag = pd.Series(flag).reindex(s.index).fillna(False).astype(bool)
    for h, (a, b) in {"is": IS, "oos": ("2024-01-01", "2026-12-31"), "all": (IS[0], "2026-12-31")}.items():
        x, f = s[a:b].dropna(), flag[a:b]
        A, Bb = x[f.reindex(x.index).values], x[~f.reindex(x.index).values]
        if grp is not None:
            A, Bb = A.groupby(grp.reindex(A.index).values).mean(), Bb.groupby(grp.reindex(Bb.index).values).mean()
        d = A.mean() - Bb.mean(); se = np.sqrt(A.var() / len(A) + Bb.var() / len(Bb)) if len(A) > 2 and len(Bb) > 2 else np.nan
        o[f"m_{h}"], o[f"t_{h}"], o[f"n_{h}"] = d, d / se if se else np.nan, len(A)
    return o


def study(tk):
    C = chain(tk); B = spot(tk)
    v = C[C.ok & C.delta.notna() & C.dte.between(5, 9)].copy()
    v["rs"] = (v.ask - v.bid) / v.mid
    P = v[(v.right == "P") & v.delta.abs().between(.15, .25)]
    Cc = v[(v.right == "C") & v.delta.between(.40, .60)]
    atm = v[(v.delta.abs() - .5).abs() < .1].groupby("date").iv.median()
    D = pd.DataFrame({"rs": P.groupby("date").rs.median(), "rs_tr": P[P.volume > 0].groupby("date").rs.median(),
                      "rs_call": Cc.groupby("date").rs.median(), "prem": P.groupby("date").mid.median(), "iv": atm}).dropna(subset=["rs", "iv"])
    r = np.log(B.close).diff()
    D["absr"] = r.abs().reindex(D.index); D["next_absr"] = r.shift(-1).abs().reindex(D.index)
    D = D[(D.rs > 0) & D.absr.notna() & (D.prem > 0)]
    D["abn"] = np.log(D.rs / D.rs.rolling(21, min_periods=15).median().shift(1))
    X = np.column_stack([np.ones(len(D)), np.log(D.iv), np.log(D.absr.clip(lower=1e-4)), np.log(D.prem)])
    y = np.log(D.rs).values; isn = (D.index <= IS[1])
    beta = np.linalg.lstsq(X[isn], y[isn], rcond=None)[0]
    D["resid"] = y - X @ beta
    D["wide"] = D.resid > D.resid[:IS[1]].quantile(.8)                   # IS-fixed threshold
    D["nvr"] = D.next_absr / (D.iv / np.sqrt(252))
    D["next_rs"] = np.log(D.rs.shift(-1) / D.rs)
    # wheel put trades: every session's pick
    liq = C.ok & C.delta.notna() & (C.right == "P") & C.dte.between(3, 12)
    c = C[liq].copy(); c["dd"] = (c.dte - 7).abs(); c = c[c.dd == c.groupby("date").dd.transform("min")]
    c["dz"] = (c.delta.abs() - .2).abs(); pk = c.loc[c.groupby("date").dz.idxmin()].set_index("date")
    pk = pk[pk.expiration.isin(B.index)]
    pk["pnl"] = (pk.bid - np.maximum(pk.strike - pk.expiration.map(B.close), 0) - FEE / 100) / pk.strike
    pk["cost"] = (pk.mid - pk.bid) / pk.strike
    D = D.join(pk[["pnl", "cost", "expiration"]], how="left")
    return D, beta


rows, txt, curves = [], [], []
for tk in ("QQQ", "SPY"):
    D, beta = study(tk)
    txt.append(f"{tk}: sessions {len(D)} ({D.index.min().date()}..{D.index.max().date()}), median rel spread put bucket "
               f"{100 * D.rs.median():.1f}% (traded-only {100 * D.rs_tr.median():.1f}%), call bucket {100 * D.rs_call.median():.1f}%; "
               f"IS fit log rs = {beta[0]:.2f} + {beta[1]:.2f} log IV + {beta[2]:.3f} log|r| + {beta[3]:.2f} log premium; "
               f"corr(abn, resid) {D[['abn', 'resid']].corr().iloc[0, 1]:.2f}")
    rows.append(welch_row(f"{tk} wide resid: next |r| / IV-implied", D.nvr, D.wide))
    rows.append(welch_row(f"{tk} wide abn (raw, top quintile): next |r| / IV-implied", D.nvr, D.abn > D.abn[:IS[1]].quantile(.8)))
    rows.append(welch_row(f"{tk} wide resid: next-session log spread change", D.next_rs, D.wide))
    rows.append(welch_row(f"{tk} wide resid: put trade P&L % notional (expiry-clustered)", 100 * D.pnl, D.wide, D.expiration))
    rows.append(welch_row(f"{tk} wide resid: half-spread cost % notional (expiry-clustered)", 100 * D.cost, D.wide, D.expiration))
    if tk == "QQQ":
        txt.append("\nQQQ put trade P&L (% notional), wide-residual days:\n```\n" + tails_split(100 * D.pnl[D.wide]).to_string() +
                   "\n```\nother days:\n```\n" + tails_split(100 * D.pnl[~D.wide]).to_string() + "\n```")
    # weekly-cycle curves: always sell vs wait on wide days (<= 4 sessions)
    days = D.index[D.pnl.notna()]
    for wait in (False, True):
        cyc, i = [], 0
        while i < len(days):
            j = i
            if wait:
                while j < min(i + 4, len(days) - 1) and D.wide[days[j]]:
                    j += 1
            d = days[j]; cyc.append((d, D.pnl[d]))
            nx = days.searchsorted(D.expiration[d], side="right")
            i = max(nx, j + 1)
        s = pd.Series(dict(cyc))
        for lab, (a, b) in {"IS": IS, "OOS": ("2024-01-01", "2026-12-31")}.items():
            m = metrics(s[a:b]); curves.append(f"| {tk} {'wait-if-wide' if wait else 'always'} {lab} | {len(s[a:b])} | {m.get('CAGR', np.nan):.1f} | "
                                                f"{m.get('Sharpe', np.nan):.2f} | {m.get('Omega', np.nan):.2f} | {m.get('MaxDD', np.nan):.1f} |")
R = judge(rows)
body = ("\n".join(txt) + "\n\n## Tests (wide minus normal days, Welch t; BH across all rows)\n\n" + fmt(R) +
        "\n\n## Weekly put cycles, 1x notional (no leverage, cash 0%)\n\n| curve | cycles | CAGR % | Sharpe | Omega | MaxDD % |\n|---|---|---|---|---|---|\n" + "\n".join(curves) + "\n")
pas = R[R["pass"]]
body += "\n**Verdict:** " + ("passes: " + "; ".join(pas.test) if len(pas) else "no test passes (same sign, |t|>2 both halves, q<0.10)") + ".\n"
write("ttt_41_liquidity", __doc__, body)
