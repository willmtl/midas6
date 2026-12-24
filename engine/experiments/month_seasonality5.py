"""Round 5 of the month-seasonality study: how to mix "Feb / Jun / Sep below the 10-month MA" with the live stack
("A+3D take 4x, wait", daily equity in engine/.cache/stack_equity.csv from stack_equity_dump.py, 2020-03 to 2026-12).
(1) what the stack earned in flagged months (QQQ and SPY signal); (2) gate the stack: T-bills or half size in flagged
months; (3) the rule as a separate SPY / QQQ sleeve beside the stack (monthly rebalance) vs the same sleeve buy & hold.
Sharpe = daily mean / std * sqrt(252), no risk-free (same as the stack scripts). Cash = 3-month T-bill (^IRX).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/month_seasonality5.py"""
import os
import numpy as np
import pandas as pd
import yfinance as yf
from engine.experiments.month_seasonality import say, lines

OUT = "engine/reports/month_seasonality5.md"
BAD = (2, 6, 9)
E = pd.read_csv("engine/.cache/stack_equity.csv", index_col=0, parse_dates=True)["A+3D take 4x, wait"]
sr = E.pct_change().dropna()
px = yf.download(["QQQ", "SPY", "^IRX"], start="2018-01-01", auto_adjust=True, progress=False)["Close"].ffill()
cash = (px["^IRX"] / 100 / 252).reindex(sr.index).ffill()


def flags(tk):
    """Daily bool: this day's month is flagged (prior month-end close below 10m MA and month in BAD)."""
    me = px[tk].resample("ME").last()
    f = (me < me.rolling(10).mean()).shift(1) & me.index.month.isin(BAD)
    return pd.Series(f.reindex(sr.index.to_period("M").to_timestamp("M")).values, sr.index).fillna(False).astype(bool)


def st(r):
    q = (1 + r).cumprod()
    yrs = len(r) / 252
    return (f"CAGR={q.iloc[-1] ** (1 / yrs) - 1:+.2%} sharpe={r.mean() / r.std() * 252 ** .5:.2f} "
            f"maxDD={(q / q.cummax().clip(lower=1) - 1).min():.1%} worst month={(1 + r).resample('ME').prod().min() - 1:+.1%}")


def block(t):
    say(); say("=" * 110); say(t); say("=" * 110)


block("1. Stack return in flagged months vs the rest")
mr = (1 + sr).resample("ME").prod() - 1
for tk in ("QQQ", "SPY"):
    fm = flags(tk).resample("ME").last()
    fl = mr[fm.reindex(mr.index).fillna(False).astype(bool)]
    say(f"{tk} signal: flagged months " + "  ".join(f"{d:%Y-%m} stack {r * 100:+.1f}% / {tk} "
        f"{((1 + px[tk].pct_change()).resample('ME').prod() - 1).get(d, np.nan) * 100:+.1f}%" for d, r in fl.items()))
    say(f"  stack: flagged n={len(fl)} mean={fl.mean() * 100:+.2f}% | other months mean={mr.drop(fl.index).mean() * 100:+.2f}% "
        f"median={mr.drop(fl.index).median() * 100:+.2f}% down={(mr.drop(fl.index) < 0).mean():.0%}")

block("2. Gate the stack in flagged months (0.1% cost per switch)")
say(f"{'stack alone':<38} {st(sr)}")
for tk in ("QQQ", "SPY"):
    f = flags(tk)
    sw = f.astype(int).diff().abs().fillna(0) * 0.001
    say(f"{f'{tk} flag: T-bills':<38} {st(np.where(f, cash, sr) - sw)}" if False else
        f"{f'{tk} flag: T-bills':<38} {st(pd.Series(np.where(f, cash, sr), sr.index) - sw)}")
    say(f"{f'{tk} flag: half stack, half T-bills':<38} {st(pd.Series(np.where(f, (sr + cash) / 2, sr), sr.index) - sw / 2)}")

block("3. Rule as a sleeve beside the stack, monthly rebalance (sleeve = SPY or QQQ, T-bills when flagged)")
for tk in ("SPY", "QQQ"):
    ur = px[tk].pct_change().reindex(sr.index)
    f = flags(tk)
    rule = pd.Series(np.where(f, cash, ur), sr.index) - f.astype(int).diff().abs().fillna(0) * 0.0005
    say(f"-- {tk}: daily corr with stack, B&H {sr.corr(ur):+.2f}, rule {sr.corr(rule):+.2f}")
    say(f"{f'{tk} B&H alone':<38} {st(ur)}")
    say(f"{f'{tk} rule alone':<38} {st(rule)}")
    for w in (0.2, 0.4):
        # shortcut: daily fixed weights stand in for a monthly rebalance; drift inside a month ignored
        say(f"{f'stack {1 - w:.0%} + {tk} B&H {w:.0%}':<38} {st((1 - w) * sr + w * ur)}")
        say(f"{f'stack {1 - w:.0%} + {tk} rule {w:.0%}':<38} {st((1 - w) * sr + w * rule)}")
    say(f"{f'stack 80% + T-bills 20%':<38} {st(0.8 * sr + 0.2 * cash)}")

_tmp = str(OUT) + ".tmp"
open(_tmp, "w").write("```text\n" + "\n".join(lines) + "\n```\n")
os.replace(_tmp, OUT)
print("wrote", OUT)
