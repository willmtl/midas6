"""CRCL (Circle, IPO 2025-06-05): three tests on its short history. IS = 2025, OOS = 2026.

1. Options income: cash-secured put wheel (put delta 0.15/0.25/0.35 -> 0.20-delta calls once assigned) and covered
   calls (shares + 0.20/0.30-delta calls), ~30 DTE (21-45), sold at the 15:50 bid (ThetaData chain_at), settled on the
   expiry close. Delta: Black-Scholes from the 15:50 mid, spot = that day's close (no intraday stock bars). Cash earns
   4%/yr flat (shortcut: T-bill rate not tracked, ~0.3pt/yr off in 2026). Marked at the 15:50 mid, else intrinsic.
2. Crypto / USDC signals: long CRCL next session when the signal is on, else cash. BTC k-day momentum uses bars
   through d-1 (the X:BTCUSD bar for d closes 00:00 UTC, after CRCL's close); USDC supply (DefiLlama, 00:00 UTC
   snapshot) through d. 5 bps per switch.
3. Pair vs COIN: residual e = r_crcl - b.r_coin, b = 40d OLS beta from the past; z = sum of last L residuals /
   (40d sd * sqrt L); hold sign*(-1 if z>k, +1 if z<-k) next day. Costs 10 bps per unit change, borrow 10%/yr when
   short CRCL, 1%/yr short COIN. Grid picked on IS Sharpe, read on OOS.

  deck-stack exec backend -- python -u -m engine.experiments.crcl_three
"""
import glob
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import engine.data as D
from engine.vol import bs_delta, implied_vol

OOS = pd.Timestamp("2026-01-01")
px = lambda tk, s="2024-01-01": D.bars(tk, s)
crcl, coin, btc = px("CRCL", "2025-06-05"), px("COIN", "2021-04-14"), px("X:BTCUSD")
r = crcl.adj_close.pct_change().dropna()
sess = r.index


def sharpe(x):
    return x.mean() / x.std() * 252 ** .5 if x.std() > 0 else np.nan


def summ(x, name):
    """Return path split IS/OOS, with the 5 best days removed: no verdict on the mean alone."""
    x = x.dropna()
    cut = x.drop(x.nlargest(5).index)
    tot = lambda y: (1 + y).prod() - 1
    eq = (1 + x).cumprod()
    return dict(rule=name, tot=tot(x), IS=tot(x[x.index < OOS]), OOS=tot(x[x.index >= OOS]),
                sh_IS=sharpe(x[x.index < OOS]), sh_OOS=sharpe(x[x.index >= OOS]),
                tot_wo_best5=tot(cut), maxdd=(eq / eq.cummax() - 1).min(), days_in=(x != 0).mean())


# ---- 2. crypto / USDC signals ----
def signals():
    rows = [summ(r, "CRCL hold")]
    b = btc.adj_close
    for k in (1, 5, 20):
        on = (b.pct_change(k).shift(1).reindex(sess, method="ffill") > 0).shift(1).fillna(False).astype(bool)   # decided at d-1 close
        rows.append(summ(r * on - on.astype(int).diff().abs().fillna(0) * 5e-4, f"BTC {k}d mom > 0"))
    u = pd.read_csv(sorted(glob.glob("engine/.cache/usdc_supply_*.csv"))[-1], index_col=0, parse_dates=True).usdc
    for k in (7, 28):
        g = u.pct_change(k)
        for name, s in ((f"USDC {k}d growth > 0", g > 0), (f"USDC {k}d growth > its 90d mean", g > g.rolling(90).mean())):
            on = s.reindex(sess, method="ffill").shift(1).fillna(False).astype(bool)
            rows.append(summ(r * on - on.astype(int).diff().abs().fillna(0) * 5e-4, name))
    print("\n==== 2. signals (long CRCL when on, else cash)")
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    # USDC rule robustness: an extra day of lag (DefiLlama's stamp may be end of day), where the edge comes from,
    # circular-shift placebo, and the same rule on COIN (2021+, a longer history with the same USDC exposure)
    rng, rows = np.random.default_rng(0), []
    for tk, rr in (("CRCL", r), ("COIN", coin.adj_close.pct_change().dropna()[lambda x: x.index >= "2021-05-01"])):
        for k in (7, 28):
            for lag in (1, 2):
                on = (u.pct_change(k) > 0).reindex(rr.index, method="ffill").shift(lag).fillna(False).astype(bool)
                x = rr * on - on.astype(int).diff().abs().fillna(0) * 5e-4
                tot = lambda y: (1 + y).prod() - 1
                plc = [tot(rr * np.roll(on.values, s)) for s in rng.integers(20, len(rr) - 20, 300)]
                worst = rr.nsmallest(10).index
                rows.append(dict(tk=tk, rule=f"USDC {k}d > 0 lag {lag}", tot=tot(x), hold=tot(rr),
                                 placebo_p=np.mean(np.array(plc) >= tot(x)), on_med=rr[on].median(), off_med=rr[~on].median(),
                                 on_hit=(rr[on] > 0).mean(), off_hit=(rr[~on] > 0).mean(), worst10_dodged=(~on[worst]).mean(),
                                 best10_kept=on[rr.nlargest(10).index].mean(), wo_best5=tot(x.drop(x.nlargest(5).index)),
                                 **({} if tk == "CRCL" else {f"y{y}": tot(x.loc[str(y)]) - tot(rr.loc[str(y)]) for y in range(2021, 2027)})))
    print("\n  USDC supply rule, robustness (placebo_p = share of 300 circular shifts that beat it; yNNNN = rule minus hold)")
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    # raw predictive link, IS vs OOS: next-day CRCL return vs signal value
    f = pd.DataFrame({"btc1": b.pct_change().shift(1).reindex(sess, method="ffill").shift(1),
                      "btc5": b.pct_change(5).shift(1).reindex(sess, method="ffill").shift(1),
                      "usdc28": u.pct_change(28).reindex(sess, method="ffill").shift(1), "r": r})
    for h, m in (("IS", f.index < OOS), ("OOS", f.index >= OOS)):
        print(f"  corr with next-day CRCL return {h}:", f[m].corr()["r"].drop("r").round(3).to_dict())


# ---- 3. pair vs COIN ----
def pair():
    rc = coin.adj_close.pct_change().reindex(sess)
    cov = r.rolling(40).cov(rc); var = rc.rolling(40).var()
    beta = (cov / var).shift(1)
    e = r - beta * rc
    sd = e.rolling(40).std().shift(1)
    rows = []
    for L in (1, 3, 5):
        z = e.rolling(L).sum() / (sd * L ** .5)
        for k in (0.5, 1.0, 1.5):
            for sign in (-1, 1):
                pos = (sign * (-1.0 * (z > k) + 1.0 * (z < -k))).shift(1)
                cost = pos.diff().abs() * 1e-3 * (1 + beta.abs()) \
                       + (pos < 0) * 0.10 / 252 + (pos > 0) * beta.clip(lower=0) * 0.01 / 252
                x = (pos * e - cost).dropna()
                rows.append(dict(summ(x, f"L{L} k{k} {'mom' if sign > 0 else 'rev'}")))
    t = pd.DataFrame(rows)
    print("\n==== 3. CRCL vs COIN residual (beta-hedged), sorted by IS Sharpe")
    print(t.sort_values("sh_IS", ascending=False).round(3).to_string(index=False))
    print(f"  beta CRCL on COIN: median {beta.median():.2f}, corr {r.corr(rc):.2f};"
          f" OOS Sharpe of IS-best {t.loc[t.sh_IS.idxmax(), 'sh_OOS']:.2f}, median OOS Sharpe of grid {t.sh_OOS.median():.2f}")


# ---- 1. options income ----
def chains():
    df = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob("engine/.cache/chain_1550/CRCL/days/*.parquet")))
    df = df[(df.bid > 0) & (df.ask >= df.bid)].copy()
    df["date"] = pd.to_datetime(df.date); df["expiration"] = pd.to_datetime(df.expiration)
    df["S"] = df.date.map(crcl.close)
    df["T"] = (df.expiration - df.date).dt.days / 365
    df = df[df["T"] > 0].dropna(subset=["S"])
    df["mid"] = (df.bid + df.ask) / 2
    iv = implied_vol(df.mid, df.S, df.strike, df["T"], df.right, 0.04)
    df["delta"] = bs_delta(df.S, df.strike, df["T"], iv, df.right, 0.04)
    return df


def pick(ch, d, right, target):
    c = ch.get(d)
    if c is None:
        return None
    c = c[(c.right == right) & (c["T"] * 365).between(21, 45) & (c.ask - c.bid <= 0.5 * c.mid)].dropna(subset=["delta"])   # wide quote = stale, not fillable
    if c.empty:
        return None
    exp = c.expiration.iloc[((c["T"] * 365) - 30).abs().argmin()]
    c = c[c.expiration == exp]
    return c.iloc[(c.delta.abs() - target).abs().argmin()]


def wheel(ch, days, pdelta=0.25, cdelta=0.20, covered=False):
    cash, sh, short, eq, cycles = 1e6, 0, None, {}, []
    S = crcl.close
    for d in days:
        cash *= 1 + 0.04 / 252
        if covered and not sh and short is None:
            sh = int(cash // (S[d] * 100)) * 100; cash -= sh * S[d]
        if short is not None and d >= short["exp"]:
            k, n = short["K"], short["n"]
            itm = S[d] < k if short["right"] == "P" else S[d] > k
            if itm and short["right"] == "P":
                cash -= k * 100 * n; sh += 100 * n
            elif itm:
                cash += k * 100 * n; sh -= 100 * n
            cycles.append(dict(open=short["d"], close=d, right=short["right"], prem=short["prem"] / short["base"],
                               assigned=itm, move=S[d] / short["S"] - 1))
            short = None
            if covered and not sh:
                sh = int(cash // (S[d] * 100)) * 100; cash -= sh * S[d]
        if short is None:
            right, tgt = ("C", cdelta) if sh else ("P", pdelta)
            row = pick(ch, d, right, tgt)
            if row is not None:
                n = sh // 100 if right == "C" else int(cash // (row.strike * 100))
                if n:
                    cash += row.bid * 100 * n
                    short = dict(d=d, exp=row.expiration, K=row.strike, right=right, n=n, prem=row.bid * 100 * n,
                                 base=cash + sh * S[d], S=S[d])
        liab = 0
        if short is not None:
            c = ch.get(d)
            q = None if c is None else c[(c.expiration == short["exp"]) & (c.strike == short["K"]) & (c.right == short["right"])]
            intr = max(short["K"] - S[d], 0) if short["right"] == "P" else max(S[d] - short["K"], 0)
            liab = (q.mid.iloc[0] if q is not None and len(q) else intr) * 100 * short["n"]
        eq[d] = cash + sh * S[d] - liab
    return pd.Series(eq), pd.DataFrame(cycles)


def options():
    df = chains()
    ch = dict(tuple(df.groupby("date")))
    days = [d for d in sess if d >= min(ch)]
    print(f"\n==== 1. options income, chain days {len(ch)} ({min(ch):%Y-%m-%d}..{max(ch):%Y-%m-%d}), sessions {len(days)}")
    atm = df[(df.right == "P") & (df["T"] * 365).between(21, 45) & ((df.strike / df.S - 1).abs() < 0.05)]
    iv_spread = ((atm.ask - atm.bid) / atm.mid).groupby(atm.date).median()
    print(f"  ATM ~30d put: median bid-ask {iv_spread.median():.1%} of mid (IS {iv_spread[iv_spread.index < OOS].median():.1%},"
          f" OOS {iv_spread[iv_spread.index >= OOS].median():.1%})")
    stack = pd.read_csv("engine/.cache/stack_equity.csv", index_col=0, parse_dates=True)["A+3D take 4x, wait"].pct_change()
    rows, curves = [summ(r[r.index >= days[0]], "CRCL hold")], {}
    variants = {f"wheel put {p}": dict(pdelta=p) for p in (0.15, 0.25, 0.35)}
    variants |= {f"covered call {c}": dict(cdelta=c, covered=True) for c in (0.20, 0.30)}
    for name, kw in variants.items():
        e, cy = wheel(ch, days, **kw)
        x = e.pct_change().dropna(); curves[name] = x
        row = summ(x, name)
        if len(cy):
            row |= dict(cycles=len(cy), assigned=cy.assigned.mean(), prem_med=cy.prem.median(),
                        worst_move=cy.move.min(), best_move=cy.move.max())
        both = pd.concat([stack, x], axis=1, join="inner").dropna()
        row |= dict(corr_stack=both.iloc[:, 0].corr(both.iloc[:, 1]),
                    stack_sh=sharpe(both.iloc[:, 0]), stack_10pct=sharpe(both.iloc[:, 0] + 0.1 * both.iloc[:, 1]))
        rows.append(row)
        if name == "wheel put 0.25" and len(cy):
            print("  wheel put 0.25 cycles:"); print(cy.round(3).to_string(index=False))
    print(pd.DataFrame(rows).round(3).to_string(index=False))


if __name__ == "__main__":
    import sys
    if "opt" not in sys.argv:
        signals(); pair()
    if "noopt" not in sys.argv:
        options()
