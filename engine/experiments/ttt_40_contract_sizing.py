"""Item 40, contract sizing sensitivity. Whole-contract QQQ wheel replay on the 16:15 EOD chains (2020-2026): the ~0.20-delta
put in the expiry closest to 7 DTE (3-12, at the bid, spread <= 10% of mid + 0.05, as ttt_22), held to expiry; assigned when the
expiry close < K (100 shares a contract at K); while shares are held, the 0.50-delta ~7-DTE call on every lot (shares // 100)
the session after each call expiry; called away when the close > K. Fee $0.65 a contract a fill. Cash earns 0.
Identical paths with one input moved, for starting cash at each contract threshold n x 100 x K0 (n = 1..10, K0 = first put
strike): base = threshold + $100, start-below = threshold - $100; fee 0 / 1.30; deposit +$1,000 at session 250; assignment cash
-$1,000 at the first assignment (slippage). Sizing rules: floor (whole contracts the cash can secure), reserve (floor on cash
minus a fixed 5% of the starting cash), nearest (round to the nearest contract; a violation = collateral above cash).
Per (rule, perturbation): orders with a different contract count (IS 2020-23 / OOS 2024+), idle cash (% of equity, put days),
sessions from the first changed order until 10 orders in a row agree again (nan = never), max drawdown and final equity
difference vs base (tails over n).
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_40_contract_sizing.py
shortcut: calls on every session (not the live call_signal), no early assignment, odd-lot shares are just held."""
import numpy as np, pandas as pd
from engine.experiments._chain_common import chain, spot, write, metrics, FEE

C = chain("QQQ"); B = spot("QQQ"); days = B.index[(B.index >= C.date.min()) & (B.index <= C.date.max())]
liq = C.ok & ((C.ask - C.bid) <= .10 * C.mid + .05) & C.delta.notna()
MID = C.set_index(["date", "expiration", "strike", "right"]).mid
MID = MID[~MID.index.duplicated()].to_dict()


def picker(right, target):
    c = C[liq & (C.right == right) & C.dte.between(3, 12)].copy()
    c["dd"] = (c.dte - 7).abs(); c = c[c.dd == c.groupby("date").dd.transform("min")]
    c["dz"] = (c.delta.abs() - target).abs()
    return {d: g.sort_values("dz").iloc[0] for d, g in c.groupby("date")}


PUTS, CALLS = picker("P", .20), picker("C", .50)
K0 = PUTS[next(d for d in days if d in PUTS)].strike


def run(cash0, rule="floor", fee=FEE, dep=0.0, acash=0.0):
    cash, sh, short, first = cash0, 0, None, True
    eq, orders, idle, viol = [], {}, [], 0
    for i, d in enumerate(days):
        S = B.close[d]
        if i == 250:
            cash += dep
        if short is not None and d >= short["x"]:
            n, K = short["n"], short["K"]
            if short["rt"] == "P" and S < K:
                cash -= 100 * n * K; sh += 100 * n
                if first:
                    cash += acash; first = False
            elif short["rt"] == "C" and S > K:
                cash += 100 * n * K; sh -= 100 * n
            short = None
        if short is None:
            if sh >= 100 and d in CALLS:
                c = CALLS[d]; n = sh // 100
            elif sh < 100 and d in PUTS:
                c = PUTS[d]; free = cash - (0.05 * cash0 if rule == "reserve" else 0)
                n = int(np.round(free / (100 * c.strike))) if rule == "nearest" else int(np.floor(max(free, 0) / (100 * c.strike)))
                viol += int(100 * n * c.strike > cash); orders[d] = n
                idle.append((cash - 100 * n * c.strike) / (cash + sh * S))
            else:
                c, n = None, 0
            if c is not None and n > 0 and c.expiration <= days[-1]:
                cash += 100 * n * c.bid - fee * n
                short = dict(x=c.expiration, K=c.strike, rt=c.right, n=n, e=c.expiration, m=c.mid)
        if short:                                                     # missing quote: carry the last mark (was 0 = short worth nothing)
            short["m"] = MID.get((d, short["x"], short["K"], short["rt"]), short["m"])
        m = short["m"] * 100 * short["n"] if short else 0.0
        eq.append(cash + sh * S - m)
    return pd.Series(eq, days), pd.Series(orders, dtype=float), np.mean(idle), viol


def compare(b, p):
    (eb, ob, *_), (ep, op, *_) = b, p
    o = pd.concat([ob, op], axis=1).dropna(); dif = o[0] != o[1]
    rc = np.nan
    if dif.any():
        k = dif.values.argmax(); run_ = 0
        for j in range(k, len(o)):
            run_ = run_ + 1 if not dif.values[j] else 0
            if run_ == 10:
                rc = len(days[(days >= o.index[k]) & (days <= o.index[j])]) - 1; break
    return dict(chg=int(dif.sum()), chg_is=int(dif[:"2023"].sum()), chg_oos=int(dif["2024":].sum()), n_ord=len(o), rc=rc,
                ddd=metrics(ep.pct_change().dropna())["MaxDD"] - metrics(eb.pct_change().dropna())["MaxDD"],
                fin=100 * (ep.iloc[-1] / eb.iloc[-1] - 1))


PERT = {"start -$200 (below threshold)": dict(cash0=-200), "fee 0": dict(fee=0.0), "fee 1.30": dict(fee=1.30),
        "deposit +$1k @250": dict(dep=1000.0), "assignment cash -$1k": dict(acash=-1000.0)}
rows, base_txt = [], []
for rule in ("floor", "reserve", "nearest"):
    for n in range(1, 11):
        c0 = n * 100 * K0 + 100
        b = run(c0, rule); m = metrics(b[0].pct_change().dropna())
        base_txt.append(dict(rule=rule, n=n, cagr=m["CAGR"], sh=m["Sharpe"], om=m["Omega"], dd=m["MaxDD"], idle=100 * b[2], viol=b[3], nord=len(b[1])))
        for nm, kw in PERT.items():
            kw = dict(kw); c = c0 + kw.pop("cash0", 0)
            rows.append(dict(rule=rule, n=n, pert=nm, **compare(b, run(c, rule, **kw))))
R, Bt = pd.DataFrame(rows), pd.DataFrame(base_txt)
tab = ["| rule | perturbation | changed orders median (q10 / q90) of ~orders | IS / OOS median | never reconverge (of 10) | reconverge sessions median | "
       "MaxDD diff q10 / q50 / q90 (pts) | final equity diff q10 / q50 / q90 % |", "|---" * 8 + "|"]
for (rule, pert), g in R.groupby(["rule", "pert"], sort=False):
    tab.append(f"| {rule} | {pert} | {g.chg.median():.0f} ({g.chg.quantile(.1):.0f} / {g.chg.quantile(.9):.0f}) of {g.n_ord.median():.0f} | "
               f"{g.chg_is.median():.0f} / {g.chg_oos.median():.0f} | {int(g.rc.isna().sum())} | {g.rc.median():.0f} | "
               f"{g.ddd.quantile(.1):.2f} / {g.ddd.median():.2f} / {g.ddd.quantile(.9):.2f} | {g.fin.quantile(.1):.2f} / {g.fin.median():.2f} / {g.fin.quantile(.9):.2f} |")
bt = ["| rule | n (contracts at start) | CAGR | Sharpe | Omega | MaxDD | idle cash % (put days) | collateral violations |", "|---" * 8 + "|"]
for r in Bt.itertuples():
    bt.append(f"| {r.rule} | {r.n} | {r.cagr:.2f} | {r.sh:.2f} | {r.om:.2f} | {r.dd:.2f} | {r.idle:.1f} | {r.viol} |")
S = R.groupby("rule").agg(chg=("chg", "median"), never=("rc", lambda s: int(s.isna().sum())), fin=("fin", lambda s: s.abs().median()),
                          ddd=("ddd", lambda s: s.abs().max()))
txt = [f"K0 = {K0:.0f} (first put strike); thresholds ${100 * K0:,.0f} .. ${1000 * K0:,.0f}.",
       "Per rule over all perturbations: " + "; ".join(f"{k}: changed orders median {v.chg:.0f}, never reconverge {v.never} of {len(R) // 3}, "
                                                      f"|final equity diff| median {v.fin:.2f}%, |MaxDD diff| max {v.ddd:.2f} pts" for k, v in S.iterrows())]
body = "\n".join(txt) + "\n\n## Perturbation vs base (tails over n = 1..10)\n\n" + "\n".join(tab) + "\n\n## Base paths\n\n" + "\n".join(bt) + "\n"
write("ttt_40_contract_sizing", __doc__, body)
