# Sharpe 2 attempt: blend the no-hindsight mix (PIT10 + POC playbook) with the QQQ options wheel (2020-03+)
import dataclasses, os, numpy as np, pandas as pd
from regime import mix, R, overlay
from mag7 import stats

CSV = "/app/engine/.cache/wheel_daily.csv"
if os.path.exists(CSV):
    rw = pd.read_csv(CSV, index_col=0, parse_dates=True).iloc[:, 0]
else:
    from engine.backtest import Backtest
    from engine.config import Config
    from engine.experiments import wheel as WH
    from engine.live.tiebreak import spread, tied
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    we, _ = WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=208623, puts=~blk, fill=0.5)
    we.index = pd.DatetimeIndex(we.index).tz_localize(None).normalize()
    rw = we.pct_change().dropna()
    _tmp = str(CSV) + ".tmp"
    rw.to_csv(_tmp)
    os.replace(_tmp, CSV)

m = mix[10].reindex(rw.index).fillna(0)
g = R.GLD.reindex(rw.index).fillna(0)
def row(nm, r):
    out = []
    for sl in (slice(None), slice(None, "2023-12-31"), slice("2024-01-01", None)):
        x = r[sl]
        e = (1 + x).cumprod()
        out.append(f"{(e.iloc[-1] ** (252 / len(x)) - 1) * 100:6.1f} {(e / e.cummax().clip(lower=1) - 1).min() * 100:6.1f} {x.mean() / x.std() * np.sqrt(252):5.2f}")
    print(f"{nm:34s} {' | '.join(out)}")

# monthly rebalance, no hindsight: weights drift inside the month
def blend(S, w):
    S = pd.concat(S, axis=1).fillna(0)
    eq, lvl = [], 1.0
    for _, g_ in S.groupby(S.index.to_period("M")):
        p = (1 + g_).cumprod()
        v = (p * w).sum(axis=1)
        eq.append(lvl * v)
        lvl *= v.iloc[-1] * (1 - .001 * .1)
    e = pd.concat(eq)
    return e.pct_change().fillna(e.iloc[0] - 1)
if __name__ == "__main__":
    print(f"daily corr wheel/mix {rw.corr(m):.2f}, monthly {(1 + rw).resample('ME').prod().corr((1 + m).resample('ME').prod()):.2f}; wheel/GLD {rw.corr(g):.2f}")

    print("[2020-03+ | 2020-03..2023 | 2024+] CAGR% DD% Sharpe")
    row("mix PIT10+POC", m)
    row("wheel", rw)
    for k in (90, 80, 70, 60, 50, 40, 30):
        row(f"wheel {k} / mix {100 - k} daily", k / 100 * rw + (1 - k / 100) * m)
    for k in (80, 70, 60, 50):
        row(f"wheel {k} / mix {100 - k} monthly", blend([rw, m], np.array([k, 100 - k]) / 100))
    # inverse-vol (trailing 63d, shifted) wheel/mix, then levered to 15/20% vol target (max 2x, cost BIL)
    S = pd.concat([rw, m], axis=1).fillna(0)
    iv = 1 / S.rolling(63).std().shift(1)
    w = iv.div(iv.sum(axis=1), axis=0).fillna(.5)
    rp = (S * w).sum(axis=1)
    row("risk parity wheel/mix", rp)
    bil = R.BIL.reindex(rp.index).fillna(0)
    for tv in (.15, .20, .25):
        L = (tv / (rp.rolling(21).std().shift(1) * np.sqrt(252))).clip(upper=2).fillna(1)
        row(f"risk parity lev to {int(tv * 100)}% vol", L * rp - (L - 1).clip(lower=0) * bil - L.diff().abs().fillna(0) * .001)
    for k in (70, 60, 50):
        b = k / 100 * rw + (1 - k / 100) * m
        for tv in (.20, .25):
            L = (tv / (b.rolling(21).std().shift(1) * np.sqrt(252))).clip(upper=2).fillna(1)
            row(f"wheel {k}/mix {100 - k} lev {int(tv * 100)}% vol", L * b - (L - 1).clip(lower=0) * bil - L.diff().abs().fillna(0) * .001)
