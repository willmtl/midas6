"""Path-free event study: on every name-day sampled, what each leg would have earned held to a ~30-DTE expiry,
sliced by scenario (regime, trend, DD Independent sign, SPY realized vol, IV z, reversal) and calendar (month,
day of month, week of month, option-expiry week) and the stock's move into the entry (1 and 5 sessions: selling
after a drop vs after a rally, alone and inside the EMA50 trend). Legs on real closing quotes at the signal day (an upper bound
on fills: the backtest fills a session later):
  put   ~25-delta put sold at the bid, cash-secured, P&L in bp of strike
  call  ~20-delta call sold at the bid against shares, overlay P&L in bp of spot (premium minus upside given up)
  stock raw close to the expiry close, % (no dividends)
Samples with a split before expiry are dropped. t-stats treat samples as independent; they are not (overlapping
holds, names on the same day move together), so read |t| < ~4 as noise.
  deck-stack exec backend -- python -m engine.experiments.event_study --every 3"""
import argparse
import numpy as np
import pandas as pd
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.run import OUT, md_table

DIMS = ("regime", "trend", "dd", "spy_rv", "ivz", "reversal", "move1", "move5", "trend_move5", "spy_move5", "month", "dom", "wom", "opex_week")


def third_friday(d):
    first = d.replace(day=1)
    return first + pd.Timedelta(days=(4 - first.weekday()) % 7 + 14)


def samples(bt, every):
    cfg, rows = bt.cfg, []
    spy5 = bt.spy_close.pct_change(5)
    for tk, t in bt.t.items():
        x = t.ind
        rev = ((x.rsi.shift() <= x.rsi_sig.shift()) & (x.rsi > x.rsi_sig) & (x.isortino > 0)
               & (x.isortino > x.isortino.shift()) & (x.bmom > 0) & (x.wha > 0))
        sess = t.close.index
        r1, r5 = x.adj.pct_change(), x.adj.pct_change(5)
        for d in bt.sessions[::every]:
            S = t.close.get(d)
            if S is None or d not in x.index or np.isnan(x.isortino.get(d, np.nan)):
                continue
            legs = {}
            for right, delta in (("P", 0.25), ("C", 0.20)):
                row = pick(t.surface(d, right, bt.rate[d]), delta, 30, (delta - 0.07, delta + 0.07), cfg.costs)
                if row is None:
                    continue
                k = sess.searchsorted(row.expiration, side="right") - 1          # last session on/before expiry
                e = sess[k] if k >= 0 else None
                if e is None or e <= d or any(d < s <= e for s in t.splits):
                    continue
                ST = t.close.iloc[k]
                legs[right] = (row.bid - max(row.strike - ST, 0)) / row.strike * 1e4 if right == "P" \
                    else (row.bid - max(ST - row.strike, 0)) / S * 1e4
                legs["stock"] = (ST / S - 1) * 100
            if not legs:
                continue
            tf = third_friday(d)
            rows.append(dict(tk=tk, day=d, put_bp=legs.get("P"), call_bp=legs.get("C"), stock_pct=legs.get("stock"),
                             regime=bt.regime.get(d), trend="above50" if x.adj[d] > x.ema50[d] else "below50",
                             dd="dd+" if x.isortino[d] > 0 else "dd-", rv=bt.spy_rv.get(d),
                             ivz_v=t.iv_z.get(d, np.nan) if t.iv_z is not None else np.nan,
                             reversal=bool(rev.get(d, False)), r1=r1.get(d), r5=r5.get(d), spy5=spy5.get(d), month=d.month, dom=(d.day - 1) // 7 + 1,
                             opex_week=tf - pd.Timedelta(days=4) <= d <= tf))
    df = pd.DataFrame(rows)
    df["wom"] = df.dom.clip(upper=4).map({1: "1st", 2: "2nd", 3: "3rd", 4: "4th+"})
    df["dom"] = pd.cut(df.day.dt.day, [0, 5, 10, 15, 20, 25, 31], labels=["1-5", "6-10", "11-15", "16-20", "21-25", "26-31"])
    df["move1"] = pd.cut(df.r1, [-9, -0.01, 0.01, 9], labels=["down>1%", "flat", "up>1%"])
    df["move5"] = pd.cut(df.r5, [-9, -0.03, 0.03, 9], labels=["down>3%", "flat", "up>3%"])
    df["spy_move5"] = pd.cut(df.spy5, [-9, -0.02, 0.02, 9], labels=["down>2%", "flat", "up>2%"])
    df["trend_move5"] = df.trend + " " + df.move5.astype(str)
    df["spy_rv"] = pd.cut(df.rv, [0, 0.12, 0.20, 9], labels=["<12%", "12-20%", ">20%"])
    df["ivz"] = pd.cut(df.ivz_v, [-99, 0, 1.5, 99], labels=["<0", "0-1.5", ">1.5"])
    return df


def table(df, col):
    out = {}
    for leg in ("put_bp", "call_bp", "stock_pct"):
        g = df.groupby(col, observed=True)[leg]
        out[f"{leg} n"], out[f"{leg} mean"] = g.count(), g.mean()
        out[f"{leg} win"] = g.apply(lambda s: (s > 0).mean())
        out[f"{leg} t"] = g.mean() / (g.std() / np.sqrt(g.count()))
    return pd.DataFrame(out).astype(float)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--every", type=int, default=3)
    ap.add_argument("--start", default="2020-03-02")
    a = ap.parse_args()
    bt = Backtest(Config(), a.start)
    df = samples(bt, a.every)
    out = OUT / "event_study"
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "samples.csv", index=False)
    md = [f"# Event study ({len(df)} name-days, every {a.every} sessions from {a.start})", "", __doc__, ""]
    for col in DIMS:
        md += [f"## {col}", "", md_table(table(df, col), ".2f"), ""]
    (out / "REPORT.md").write_text("\n".join(md))
    print("\n".join(md))
