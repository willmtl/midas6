"""Item 22, assignment recovery after a QQQ put assignment. Put leg as the live wheel: sell the ~0.20-delta put in the expiry
closest to 7 DTE (16:15 EOD chain, at the bid, spread <= 10% of mid + 0.05), hold to expiry, a new put the next session; assigned
when the expiry close < K. For every assignment, replay the next H sessions (21, 63) holding 100 shares at cost K under:
none (hold shares), immediate (0.50-delta ~7-DTE call at the bid from the first session after assignment, a new one the session
after each expiry), live (same call only on the live rule's down+intra days, engine/live/wheel_live.py call_signal), basis
(immediate but strike >= K), delay5 (from session 5), positive (from the first up close), normvol (from the first session the
7-DTE ATM IV <= its trailing 60-session median), partial (half the shares immediate, half none). Called away = expiry close >
call strike: cash at the strike, idle afterwards. Per event: total return on 100*K at H, premium, share value given up vs
holding (forgone upside), recovery time (first session the mark >= 100*K, short call marked at the 16:15 mid; censored at H).
Paired per-event differences vs none and vs live, month-clustered, IS 2020-23 / OOS 2024+, BH across the item.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_22_assignment_recovery.py
shortcut: cash earns 0 (T-bills ignored: favours holding shares a little), no dividends on held shares (QQQ ~0.6%/yr, same
  for all policies until called away), puts keep being sold through recovery windows so events overlap (month clustering)."""
import numpy as np, pandas as pd
from engine import data
from engine.experiments._chain_common import chain, spot, split_row, judge, tails_split, write, fmt, FEE

C = chain("QQQ"); B = spot("QQQ"); days = B.index[B.index >= C.date.min()]
liq = C.ok & ((C.ask - C.bid) <= .10 * C.mid + .05) & C.delta.notna()
MID = C.set_index(["date", "expiration", "strike", "right"]).mid


def picker(right, target):
    c = C[liq & (C.right == right) & C.dte.between(3, 12)].copy()
    c["dd"] = (c.dte - 7).abs()
    c = c[c.dd == c.groupby("date").dd.transform("min")]
    c["dz"] = (c.delta.abs() - target).abs()
    return {d: g.sort_values("dz") for d, g in c.groupby("date")}


PUTS, CALLS = picker("P", .20), picker("C", .50)
iv7 = C[liq & C.dte.between(5, 9) & (C.delta.abs() - .5).abs().lt(.1)].groupby("date").iv.median()
ivn = (iv7 <= iv7.rolling(60, min_periods=40).median().shift(1)).reindex(days).fillna(False)


def ema(s, n):
    return s.ewm(span=n, adjust=False, min_periods=n).mean()


def call_signal(bars, spy):                                           # copy of engine/live/wheel_live.py (ib_async not in image)
    c = bars.close
    r, rm = c.pct_change(), spy.pct_change().reindex(c.index)
    beta = (r.rolling(60).cov(rm) / rm.rolling(60).var()).shift(1)
    resid = r - beta * rm
    eq = np.log((1 + resid).clip(lower=1e-6)).fillna(0.0).cumsum()
    dd = np.exp(eq - eq.rolling(60).max()) - 1
    risk = np.sqrt(ema(resid.clip(upper=0) ** 2, 14)) + (-dd).clip(lower=0) * 0.10
    srt = ema((ema(resid, 14) / risk).where(risk > 1e-8, 0.0).where(risk.notna()), 3)
    return (c < ema(c, 50)) & (srt < 0) & (c < bars.open)


QA = data.bars("QQQ", "2019-01-01"); SA = data.bars("SPY", "2019-01-01")
QA.index, SA.index = pd.to_datetime(QA.index), pd.to_datetime(SA.index)
sig = call_signal(pd.DataFrame({"close": QA.adj_close, "open": QA.adj_open}), SA.adj_close).reindex(days).fillna(False)

# ---- put cycles -> assignments
ev, i = [], 0
while i < len(days):
    d = days[i]
    if d not in PUTS:
        i += 1; continue
    p = PUTS[d].iloc[0]
    if p.expiration > days[-1]:
        break
    x = days[days.searchsorted(p.expiration, side="right") - 1]       # expiry not a session (holiday-dated): settle on the last session before (was: break, ended the replay)
    if B.close[x] < p.strike:
        ev.append(dict(d=x, K=p.strike, prem=p.bid))
    i = days.get_loc(x) + 1
E = pd.DataFrame(ev)


def run(e, H, rule, floor=False):
    """one 100-share path from assignment session e.d; rule(j, d) -> may sell a call at session j's close."""
    i0 = days.get_loc(e.d); end = min(i0 + H, len(days) - 1)
    shares, cash, prem, short, rec = 100, 0.0, 0.0, None, None
    for j in range(i0 + 1, end + 1):
        d = days[j]; S = B.close[d]
        if short is not None and d >= short[2]:                       # call expiry (snapped to a session: a holiday-dated one never matched)
            if S > short[1]:
                cash += 100 * short[1]; shares = 0
            short = None
        elif short is None and shares and rule(j - i0, d) and d in CALLS:
            g = CALLS[d]
            if floor:
                g = g[g.strike >= e.K]
            if len(g):
                c = g.iloc[0]; prem += 100 * c.bid - FEE; short = (c.expiration, c.strike, days[days.searchsorted(c.expiration, side="right") - 1])
        mark = shares * S + cash + prem
        if short is not None:
            mark -= 100 * MID.get((d, short[0], short[1], "C"), max(S - short[1], 0))
        if rec is None and mark >= 100 * e.K:
            rec = j - i0
    S = B.close[days[end]]
    if short is not None:                                             # open call at H: buy back at the mid
        m = MID.get((days[end], short[0], short[1], "C"), max(S - short[1], 0)); cash -= 100 * m
    val = shares * S + cash
    return dict(ret=(val + prem) / (100 * e.K) - 1, prem=prem / (100 * e.K), forgone=(100 * S - val) / (100 * e.K),
                rec=rec if rec is not None else H + 1, called=float(shares == 0))


POL = {"none": lambda k, d: False, "immediate": lambda k, d: True, "live": lambda k, d: bool(sig[d]),
       "delay5": lambda k, d: k >= 5}
rows, out, keep = [], [], {}
for H in (21, 63):
    res = {}
    for e in E.itertuples():
        first_up = next((k for k in range(1, H + 1) if days.get_loc(e.d) + k < len(days) and
                         B.close[days[days.get_loc(e.d) + k]] > B.close[days[days.get_loc(e.d) + k - 1]]), H + 1)
        first_nv = next((k for k in range(1, H + 1) if days.get_loc(e.d) + k < len(days) and ivn[days[days.get_loc(e.d) + k]]), H + 1)
        pol = dict(POL, positive=lambda k, d: k >= first_up, normvol=lambda k, d: k >= first_nv)
        for name, rule in pol.items():
            res.setdefault(name, []).append(run(e, H, rule))
        res.setdefault("basis", []).append(run(e, H, POL["immediate"], floor=True))
    F = {n: pd.DataFrame(v, index=E.d) for n, v in res.items()}
    F["partial"] = (F["immediate"] + F["none"]) / 2
    keep[H] = F
    tb = pd.DataFrame({n: dict(ret_mean=100 * f.ret.mean(), ret_q10=100 * f.ret.quantile(.1), ret_q50=100 * f.ret.median(),
                               ret_q90=100 * f.ret.quantile(.9), omega=f.ret[f.ret > 0].sum() / -f.ret[f.ret < 0].sum(),
                               prem=100 * f.prem.mean(), forgone=100 * f.forgone.mean(), rec_med=f.rec.median(),
                               unrecovered=100 * (f.rec > H).mean(), called=100 * f.called.mean()) for n, f in F.items()}).T.round(2)
    out.append(f"## H = {H} sessions (per event, % of assignment notional 100*K)\n\n```\n{tb.to_string()}\n```")
    for n in F:
        if n != "none":
            rows.append(split_row(f"H{H} {n} - none ret", F[n].ret - F["none"].ret, cluster="M"))
        if n not in ("none", "live"):
            rows.append(split_row(f"H{H} {n} - live ret", F[n].ret - F["live"].ret, cluster="M"))
R = judge(rows)
body = (f"Put cycles {len(days)} sessions, assignments {len(E)} ({E.d.min().date()}..{E.d.max().date()}; IS {int((E.d <= '2023-12-31').sum())}, "
        f"OOS {int((E.d >= '2024-01-01').sum())}).\n\n" + "\n\n".join(out) +
        "\n\n## Paired per-event return differences (month-clustered t; BH across all rows)\n\n" + fmt(R) +
        "\n\n## Tails: H63 immediate - none (per event)\n\n```\n" + tails_split(keep[63]["immediate"].ret - keep[63]["none"].ret).to_string() +
        "\n```\n\n## Tails: H63 live - none\n\n```\n" + tails_split(keep[63]["live"].ret - keep[63]["none"].ret).to_string() + "\n```\n")
pas = R[R["pass"]]
body += "\n**Verdict:** " + ("passes: " + "; ".join(pas.test) if len(pas) else "no policy difference passes (same sign, |t|>2 both halves, q<0.10)") + ".\n"
write("ttt_22_assignment_recovery", __doc__, body)
