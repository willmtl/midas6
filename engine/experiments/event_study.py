"""Path-free event study: on every name-day sampled, what each leg would have earned held to a ~30-DTE expiry,
sliced by scenario (regime, trend, DD Independent sign daily and weekly, rolling Sortino sign, RSI of the DD score
against its signal, RSI(14) of price, each daily and weekly; SPY realized vol, IV z, reversal) and calendar (month,
day of month, week of month, option-expiry week) and the stock's move into the entry (1 and 5 sessions, the last night's gap and the entry session's open-to-close: selling
after a drop vs after a rally, alone and inside the EMA50 trend), stock volume (5- over 50-session average; the
day's over its 20-session average), option put/call volume (per name, and SPY's as the market-wide ratio) and open interest (put/call OI ratio; total OI over its 20-session mean) and skew
(~25-delta put IV minus ~25-delta call IV, ~30 DTE). Put/call volume, put/call OI and skew are bucketed in terciles of each
name's own history (descriptive, uses the whole sample). Legs on real closing quotes at the signal day (an upper bound
on fills: the backtest fills a session later):
  put   ~25-delta put sold at the bid, cash-secured, P&L in bp of strike
  call  ~20-delta call sold at the bid against shares, overlay P&L in bp of spot (premium minus upside given up)
  stock raw close to the expiry close, % (no dividends)
Samples with a split before expiry are dropped. t-stats treat samples as independent; they are not (overlapping
holds, names on the same day move together), so read |t| < ~4 as noise.
  deck-stack exec backend -- python -m engine.experiments.event_study --every 3"""
import os
import argparse
import numpy as np
import pandas as pd
from engine import data
from engine.backtest import Backtest, pick
from engine.config import Config
from engine.run import OUT, md_table

DIMS = ("regime", "trend", "dd", "dd_w", "sortino", "sortino_w", "srsi", "srsi_w", "rsi", "rsi_w", "spy_rv", "ivz", "reversal", "move1", "gap", "day_move", "move5", "trend_move5", "spy_move5", "vol_trend", "vol_day", "pc_volume", "spy_pc", "pc_oi", "oi_trend", "skew", "month", "dom", "wom", "opex_week")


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
        gap, dmv = t.bars.adj_open / x.adj.shift() - 1, x.adj / t.bars.adj_open - 1   # overnight vs session move
        v = t.bars["volume"]
        vtr, vday = v.rolling(5).mean() / v.rolling(50).mean(), v / v.rolling(20).mean()
        oi = pd.concat(data.open_interest(tk, y) for y in range(bt.sessions[0].year, bt.sessions[-1].year + 1))
        oi = oi[oi.expiration >= oi.date].pivot_table("open_interest", "date", "right", aggfunc="sum")
        pc_oi, oi_tr = oi.P / oi.C, (oi.P + oi.C) / (oi.P + oi.C).rolling(20).mean()
        for d in bt.sessions[::every]:
            S = t.close.get(d)
            if S is None or d not in x.index or np.isnan(x.isortino.get(d, np.nan)):
                continue
            legs, surf = {}, {}
            for right, delta in (("P", 0.25), ("C", 0.20)):
                surf[right] = t.surface(d, right, bt.rate[d])
                row = pick(surf[right], delta, 30, (delta - 0.07, delta + 0.07), cfg.costs)
                if right == "P" and row is not None:
                    legs["put_iv"] = row.iv
                if row is None:
                    continue
                k = sess.searchsorted(row.expiration, side="right") - 1          # last session on/before expiry
                e = sess[k] if k >= 0 else None
                if e is None or e <= d or pd.Timestamp(row.expiration) > sess[-1] or any(d < s <= e for s in t.splits):   # expiry past the data: no settle
                    continue
                ST = t.close.iloc[k]
                legs[right] = (row.bid - max(row.strike - ST, 0)) / row.strike * 1e4 if right == "P" \
                    else (row.bid - max(ST - row.strike, 0)) / S * 1e4
                legs["stock"] = (ST / S - 1) * 100
            if not legs:
                continue
            tf = third_friday(d)
            c25 = pick(surf.get("C"), 0.25, 30, (0.18, 0.32), cfg.costs)
            pv, cv = (surf[k].volume.sum() if surf.get(k) is not None and "volume" in surf[k] else np.nan for k in "PC")   # QUOTE=15:50 chains carry no volume
            rows.append(dict(tk=tk, day=d, put_bp=legs.get("P"), call_bp=legs.get("C"), stock_pct=legs.get("stock"),
                             regime=bt.regime.get(d), trend="above50" if x.adj[d] > x.ema50[d] else "below50",
                             dd="dd+" if x.isortino[d] > 0 else "dd-", dd_w="dd+" if x.isortino_w[d] > 0 else "dd-",
                             sortino="srt+" if x.sortino[d] > 0 else "srt-", sortino_w="srt+" if x.sortino_w[d] > 0 else "srt-",
                             srsi="above sig" if x.isortino_rsi[d] > x.isortino_rsi_sig[d] else "below sig",
                             srsi_w="above sig" if x.isortino_rsi_w[d] > x.isortino_rsi_sig_w[d] else "below sig",
                             rsi_v=x.rsi[d], rsi_w_v=x.rsi_w[d], rv=bt.spy_rv.get(d),
                             ivz_v=t.iv_z.get(d, np.nan) if t.iv_z is not None else np.nan,
                             reversal=bool(rev.get(d, False)), r1=r1.get(d), gap_v=gap.get(d), dmv_v=dmv.get(d), r5=r5.get(d), spy5=spy5.get(d), vtr=vtr.get(d), vday=vday.get(d),
                             skew_v=legs.get("put_iv", np.nan) - (c25.iv if c25 is not None else np.nan),
                             pc_v=pv / cv if cv else np.nan, pc_oi_v=pc_oi.get(d, np.nan), oi_tr=oi_tr.get(d, np.nan), month=d.month, dom=(d.day - 1) // 7 + 1,
                             opex_week=tf - pd.Timedelta(days=4) <= d <= tf))
    df = pd.DataFrame(rows)
    df["wom"] = df.dom.clip(upper=4).map({1: "1st", 2: "2nd", 3: "3rd", 4: "4th+"})
    df["dom"] = pd.cut(df.day.dt.day, [0, 5, 10, 15, 20, 25, 31], labels=["1-5", "6-10", "11-15", "16-20", "21-25", "26-31"])
    df["move1"] = pd.cut(df.r1, [-9, -0.01, 0.01, 9], labels=["down>1%", "flat", "up>1%"])
    for c in ("rsi", "rsi_w"):
        df[c] = pd.cut(df[c + "_v"], [0, 30, 50, 70, 100], labels=["<30", "30-50", "50-70", ">70"])
    df["gap"] = pd.cut(df.gap_v, [-9, -0.005, 0.005, 9], labels=["gap down>0.5%", "flat", "gap up>0.5%"])
    df["day_move"] = pd.cut(df.dmv_v, [-9, -0.005, 0.005, 9], labels=["down>0.5%", "flat", "up>0.5%"])
    df["move5"] = pd.cut(df.r5, [-9, -0.03, 0.03, 9], labels=["down>3%", "flat", "up>3%"])
    df["vol_trend"] = pd.cut(df.vtr, [0, 0.8, 1.2, 99], labels=["falling<0.8", "steady", "rising>1.2"])
    df["vol_day"] = pd.cut(df.vday, [0, 0.7, 1.5, 99], labels=["light<0.7", "normal", "heavy>1.5"])
    terc = lambda c: df.groupby("tk")[c].transform(lambda s: np.ceil(s.rank(pct=True) * 3) - 1)   # terciles; all-NaN names stay NaN
    df["skew"] = terc("skew_v").map({0: "flat", 1: "mid", 2: "steep"})
    df["pc_volume"] = terc("pc_v").map({0: "call-heavy", 1: "mid", 2: "put-heavy"})
    spy_pc = df[df.tk == "SPY"].set_index("day").pc_v              # market-wide sentiment: SPY's own put/call volume
    df["spy_pc"] = df.day.map(pd.qcut(spy_pc, 3, labels=["call-heavy", "mid", "put-heavy"])) if spy_pc.notna().any() else np.nan   # QUOTE=15:50: no volume
    df["pc_oi"] = terc("pc_oi_v").map({0: "call-heavy", 1: "mid", 2: "put-heavy"})
    df["oi_trend"] = pd.cut(df.oi_tr, [0, 0.9, 1.1, 99], labels=["falling<0.9", "steady", "rising>1.1"])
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
    _dst = out / "samples.csv"
    _tmp = str(_dst) + ".tmp"
    df.to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
    md = [f"# Event study ({len(df)} name-days, every {a.every} sessions from {a.start})", "", __doc__, ""]
    for col in DIMS:
        md += [f"## {col}", "", md_table(table(df, col), ".2f"), ""]
    _dst = out / "REPORT.md"
    _tmp = _dst.with_name(_dst.name + ".tmp")
    (_tmp).write_text("\n".join(md))
    os.replace(_tmp, _dst)
    print("\n".join(md))
