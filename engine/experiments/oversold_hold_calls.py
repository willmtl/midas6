"""Covered call on the RSI(14) < 30 oversold hold (wheel_combo_rsi30.py, candidate): which strike and expiration earn most?

Episodes as in wheel_combo_rsi30.pick_once: the first close with QQQ RSI(14) < 30 buys equal weight the 3 lowest own-RSI(14)
names among the point-in-time top 10 by market cap (engine/.cache/top10_pit.json, built by top10_pit.py) inside the hand-kept
Nasdaq-100 filter; names stay fixed and are sold at the first later close with QQQ RSI(14) >= 30.
On the entry close sell 1 call per 100 shares: strike at delta 0.50 (nearest the close), 0.30 or 0.20 (Black-Scholes delta
from the mid's implied vol, rsi2_atm_call.pick), expiration nearest a target of T calendar days. 15:50 chains only.
Fills: sell at the bid, buy back at the ask (touch) and both at the mid. Call open on the exit close: bought back with the
shares. Call expiring first: ITM = shares called away at the strike; OTM = shares held uncovered to the exit.
Early assignment: on the session before an ex-dividend date an ITM call whose ask minus intrinsic is under the dividend is
assigned at that close. Return = (stock P&L + dividends + call P&L) / entry close; each variant is compared with no call on
the trades where it has quotes. Names without cached 15:50 chains (MU; TSLA 2026) are counted, never fetched.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/oversold_hold_calls.py"""
import json
import os

os.environ["CHAIN"] = "1550"
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.rsi2_atm_call import chains, pick

NDX = {'AAPL', 'MSFT', 'AMZN', 'GOOGL', 'META', 'NVDA', 'AVGO', 'TSLA', 'MU'}
TARGETS = [1, 2, 3, 5, 7, 14, 30]
DELTAS = [.5, .3, .2]
KEYS = [(dl, T) for dl in DELTAS for T in TARGETS]


def rsi(c):
    d = c.diff()
    return 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14).mean())


def episodes():
    q = rsi(data.bars('QQQ', '2019-01-01').adj_close)
    RS = pd.DataFrame({t: rsi(data.bars(t, '2019-01-01').adj_close) for t in NDX}).reindex(q.index)
    top = {pd.Timestamp(k): [x for x in v if x in NDX] for k, v in json.load(open('engine/.cache/top10_pit.json')).items()}
    top = pd.Series(top).sort_index().reindex(q.index, method='ffill')
    out, i, idx = [], 0, q.index
    while i < len(idx):
        if q.iloc[i] < 30 and idx[i] >= pd.Timestamp('2020-01-02') and isinstance(top.iloc[i], list):
            j = next((k for k in range(i + 1, len(idx)) if q.iloc[k] >= 30), None)
            if j is None:   # still open at the data end
                break
            out.append((idx[i], idx[j], sorted(top.iloc[i], key=lambda t: RS.iloc[i][t])[:3])); i = j + 1
        else:
            i += 1
    return out


def variant(ch, day, S, div, d0, d1, sess, dl, T):
    """(touch return, mid return, dte, called) or None when quotes are missing."""
    exps = day.index.get_level_values(0).unique()
    e = exps[np.argmin(np.abs((exps - d0).days - T))]
    k = pick(day, e, S[d0], d0, dl) if (e - d0).days >= 1 else None
    if k is None or not day.loc[(e, k)].bid > 0:
        return None
    q0 = day.loc[(e, k)]; s0 = S[d0]; mid0 = (q0.bid + q0.ask) / 2
    end, val, called, buy_t, buy_m = d1, S[d1], False, 0.0, 0.0
    for i, t in enumerate(sess[1:], 1):
        st = S[t]
        q = ch.loc[(t, e, k)] if (t, e, k) in ch.index else None
        nxt = sess[i + 1] if i + 1 < len(sess) else None
        if t >= e or (S.index[S.index > t][:1] > e).all():   # expiry close (or the last session before it)
            if st > k:
                end, val, called = t, k, True
            break
        if nxt is not None and div.get(nxt, 0) and st > k and q is not None and q.ask - (st - k) < div[nxt]:
            end, val, called = t, k, True; break   # early assignment before the ex-date
        if t == d1:
            if q is None or not q.ask > 0:
                return None
            buy_t, buy_m = q.ask, (q.bid + q.ask) / 2
    dv = div[(div.index > d0) & (div.index <= end)].sum()
    return (val + dv - s0 + q0.bid - buy_t) / s0, (val + dv - s0 + mid0 - buy_m) / s0, (e - d0).days, called


def run():
    eps = episodes()
    names = sorted({t for *_, ns in eps for t in ns})
    print(f"{len(eps)} episodes, {sum(len(ns) for *_, ns in eps)} name-trades, names {names}", flush=True)
    rows, miss = [], []
    cache = {}
    for d0, d1, ns in eps:
        for tk in ns:
            if not (data.ROOT / "chain_1550" / tk).exists():   # uncached: the loader would fetch from ThetaData
                miss.append((d0, tk, "no 15:50 chain")); continue
            if tk not in cache:
                b = data.bars(tk, "2019-01-01"); dvd = data.dividends(tk)
                dvd = pd.Series(dvd.cash_amount.values, pd.to_datetime(dvd.ex_dividend_date)).groupby(level=0).sum() if len(dvd) else pd.Series(dtype=float, index=pd.DatetimeIndex([]))
                ch = chains(tk)
                cache[tk] = (b["close"], dvd, ch, set(ch.index.get_level_values(0)) if len(ch) else set())
            S, dvd, ch, days = cache[tk]
            if d0 not in days:
                miss.append((d0, tk, "no chain on entry day")); continue
            sess = S.index[(S.index >= d0) & (S.index <= d1)]
            base = (S[d1] + dvd[(dvd.index > d0) & (dvd.index <= d1)].sum() - S[d0]) / S[d0]
            r = dict(tk=tk, d0=d0, d1=d1, sess=len(sess) - 1, base=base)
            day = ch.loc[d0]
            for dl, T in KEYS:
                v = variant(ch, day, S, dvd, d0, d1, sess, dl, T)
                r |= dict(zip([("t", dl, T), ("m", dl, T), ("dte", dl, T), ("c", dl, T)], v if v else [np.nan] * 4))
            rows.append(r)
    return pd.DataFrame(rows), eps, miss


def tails(x):
    x = x.dropna().sort_values()
    return f"{len(x):4d} {x.median()*100:6.2f} {(x > 0).mean()*100:4.0f} {x.iloc[0]*100:7.2f} {x.iloc[-1]*100:6.2f} {x.sum()*100:7.1f} {(x.sum() - x.iloc[-1])*100:7.1f}"


if __name__ == "__main__":
    df, eps, miss = run()
    os.makedirs("engine/reports/data", exist_ok=True)
    df.to_csv("engine/reports/data/oversold_hold_calls.csv", index=False)
    print(f"name-trades with a 15:50 entry chain {len(df)}, skipped {len(miss)}: " + ", ".join(f"{d.date()} {t} ({w})" for d, t, w in miss))
    print(f"median hold {df.sess.median():.0f} sessions; episodes:")
    for d0, d1, ns in eps:
        print(f"  {d0.date()}..{d1.date()} {' '.join(ns)}")
    lab = lambda f, dl, T: f"delta {dl:.2f} {T:>2}d {'touch' if f == 't' else 'mid'}"
    print("\nPER TRADE, return %: n median win% worst best sum sum-without-best (each variant vs no call on its own trades)")
    for dl, T in KEYS:
        ok = df[("t", dl, T)].notna()
        print(f"{'no call':>22} {tails(df.base[ok])}")
        for f in "tm":
            print(f"{lab(f, dl, T):>22} {tails(df[(f, dl, T)])}" + (f"   called {df[('c', dl, T)][ok].mean()*100:3.0f}%  dte {df[('dte', dl, T)].median():.0f}" if f == "t" else ""))
    print("\nCALL P&L ONLY (variant minus no call, % of entry): n median win% worst best sum sum-without-best")
    for dl, T in KEYS:
        for f in "tm":
            print(f"{lab(f, dl, T):>22} {tails(df[(f, dl, T)] - df.base)}")
    # per episode: equal weight across the names with quotes for that variant
    ep = lambda c: (df[c] - df.base).groupby(df.d0).mean()
    print("\nPER EPISODE CALL P&L (equal weight, %): n median win% worst best sum sum-without-best | IS 2020-24 sum, OOS 2025-26 sum")
    for dl, T in KEYS:
        for f in "tm":
            x = ep((f, dl, T)).dropna()
            print(f"{lab(f, dl, T):>22} {tails(x)} | {x[x.index.year < 2025].sum()*100:6.1f} {x[x.index.year >= 2025].sum()*100:6.1f}")
    print("\nPER EPISODE no-call basket %, and call P&L % at touch for delta 0.50 / 0.30 / 0.20, expiration 7d")
    b = df.base.groupby(df.d0).mean()
    print(pd.DataFrame({"no call": b, **{f"d{dl:.2f} 7d": ep(("t", dl, 7)) for dl in DELTAS}}).mul(100).round(2).to_string())
    print("\nsplit by stock outcome (touch call P&L sum %, 7d): trades where shares fell vs rose")
    print(pd.DataFrame({f"d{dl:.2f}": (df[("t", dl, 7)] - df.base).groupby(df.base > 0).sum() * 100 for dl in DELTAS}).round(1).rename(index={False: "down", True: "up"}).to_string())
