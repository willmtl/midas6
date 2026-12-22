"""Jason Kelly's 9Sig: TQQQ + bond fund (AGG), start 60/40. Each quarter end the TQQQ sleeve's target is last
quarter's TQQQ balance x 1.09; a shortfall is bought with AGG (as far as AGG lasts), an excess is sold into AGG.
"30 down, stick around": a quarter closing TQQQ more than 30% under its 2-year high skips the next 2 sell signals.
Bond cap: AGG above 60% of the portfolio at a quarter end -> back to 60/40. Total return (dividends reinvested),
no tax or trading costs; quarter-end close fills. Compared with QQQ / TQQQ buy-hold and a quarterly 60/40 rebalance.
  deck-stack exec backend -- python -m engine.experiments.nine_sig"""
import os
import pandas as pd
from engine.experiments.income_etfs import total_return
from engine.experiments.wheel import stats
from engine.run import OUT


def nine_sig(stock, bond, growth=1.09, stick=True, cap=0.6, hi=None):
    s_val, b_val = 0.6, 0.4
    hi2 = stock.rolling(504, min_periods=1).max() if hi is None else hi   # hi: 2y high from the full history
    q_ends = set(stock.groupby(stock.index.to_period("Q")).tail(1).index[:-1])
    skip, was_down, eq, trades = 0, False, [], []
    for i, d in enumerate(stock.index):
        if i:
            s_val *= stock.iloc[i] / stock.iloc[i - 1]
            b_val *= bond.iloc[i] / bond.iloc[i - 1]
        if d in q_ends and i:
            diff = s_val - last_s * growth
            if diff > 0 and skip:
                skip -= 1
                diff = 0
            diff = max(diff, -b_val)  # buy only what the bond sleeve can pay
            s_val, b_val = s_val - diff, b_val + diff
            down = stock.iloc[i] < 0.7 * hi2.iloc[i]
            if stick and down and not was_down:  # once per drawdown, so later profits still refill bonds
                skip = 2
            was_down = down
            if cap and b_val > cap * (s_val + b_val):
                s_val, b_val = 0.6 * (s_val + b_val), 0.4 * (s_val + b_val)
            trades.append(dict(date=d, trade=-diff, tqqq=s_val, agg=b_val))
        if i == 0 or d in q_ends:
            last_s = s_val
        eq.append(s_val + b_val)
    return pd.Series(eq, stock.index), pd.DataFrame(trades)


def sixty_forty(stock, bond):
    r = 0.6 * stock.pct_change() + 0.4 * bond.pct_change()  # shortcut: daily-rebalanced 60/40, not quarterly
    return (1 + r.fillna(0)).cumprod()


if __name__ == "__main__":
    tq, agg, qqq = (total_return(tk, "2010-01-01")[0] for tk in ("TQQQ", "AGG", "QQQ"))
    idx = tq.index.intersection(agg.index).intersection(qqq.index)
    tq, agg, qqq = tq[idx], agg[idx], qqq[idx]
    rows = []
    for start in (idx[0], "2020-03-02", "2021-12-31"):  # each window starts the strategy fresh
        t, a, hi = tq[start:], agg[start:], tq.rolling(504, min_periods=1).max()[start:]
        runs = {"9Sig": nine_sig(t, a, hi=hi)[0], "9Sig no stick-around": nine_sig(t, a, hi=hi, stick=False)[0],
                "9Sig no bond cap": nine_sig(t, a, hi=hi, cap=None)[0], "TQQQ/AGG 60/40": sixty_forty(t, a),
                "TQQQ buy-hold": t, "QQQ buy-hold": qqq[start:]}
        for name, e in runs.items():
            rows.append(dict(window=f"{e.index[0]:%Y-%m}+", strategy=name) | stats(e / e.iloc[0]))
    out = OUT / "nine_sig"; out.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows); df.to_csv(out / "summary.csv", index=False)
    _dst = out / "trades.csv"
    _tmp = str(_dst) + ".tmp"
    nine_sig(tq, agg)[1].to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
    pd.set_option("display.width", 200)
    print(df.round(3).to_string(index=False))
