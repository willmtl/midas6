"""Other pre-market actions (Cboe 7:30-9:25 ET QQQ options session), on the final wheel with the live tie rule:
  morning sell: a put due to be sold at the next close is sold at that session's open instead, when the open is at
      least g below the signal close (g = -1: every day). Strike re-picked at the open: the same expiration's put whose
      delta at the open spot (the contract's IV at that close) is nearest the target.
  hedge: on an open gapping at least g below the prior close while a short put is held, buy the same-expiration put about
      off x open spot below the short strike (turns it into a put spread to expiry) instead of buying the short back.
Open prices are Black-Scholes at the open spot with the contract's IV at that close, fill 0.5 = mid, 0 = the far side of
twice that close's spread (pre-market is thin). No intraday option quotes: the IV at the open is a guess either way.

  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/live/morning.py
"""
import pandas as pd

from engine.live import gapdown as G
from engine.live.gapdown import Backtest, Config, WH, dataclasses, spread, tied, vol

T_OPEN = 6.5 / 24 / 365.25          # 9:30 to 16:00 in years
HEDGE_CODE = '''
        if HEDGE and short and short["right"] == "P" and long is None and i and short["day"] < d < short["exp_s"] and d not in t.splits and O[d] < S[sess[i - 1]] * (1 - HEDGE[0]):
            w = t.surface(d, "P", bt.rate[d])
            w = w[(w.expiration == short["expiration"]) & (w.strike < short["strike"])] if w is not None else []
            if len(w):
                w = w.iloc[(w.strike - (short["strike"] - HEDGE[1] * O[d])).abs().argmin()]
                cash -= (vol.bs_price(O[d], w.strike, w["T"] + T_OPEN, w.iv * IVM, "P", bt.rate[d]) + (1 - 2 * HEDGE[2]) * (w.ask - w.bid)) * 100 * short["n"]
                long = dict(strike=w.strike, n=short["n"], exp_s=short["exp_s"]); log.append((d, "hedge"))
'''
SELL_AT = '                if row is not None:\n'
MORN_CODE = '''                mpx = None
                if row is not None and MORN and right == "P" and f != d and O[f] < S[d] * (1 - MORN[0]):
                    row, mpx = morning(t, bt, f, row, dl)
'''
CREDIT = "cash += (row.bid + fill * (row.ask - row.bid)) * 100 * n"
src = G.src.replace(G.ANCHOR, G.GAP_CODE.strip("\n") + "\n" + HEDGE_CODE.strip("\n") + "\n" + G.ANCHOR).replace(SELL_AT, MORN_CODE + SELL_AT) \
    .replace(CREDIT, "cash += (mpx if mpx is not None else row.bid + fill * (row.ask - row.bid)) * 100 * n")
assert src.count("HEDGE[0]") == 1 and src.count("morning(") == 1 and src.count("mpx if") == 1
exec(src, WH.__dict__)


def morning(t, bt, f, row, dl):
    """The open's put: same expiration, delta at the open spot nearest dl; its price sold at the open."""
    s = t.surface(f, "P", bt.rate[f]); s = s[s.expiration == row.expiration]
    dt = abs(vol.bs_delta(WH.O[f], s.strike, s["T"] + T_OPEN, s.iv, "P", bt.rate[f]))
    r = s.iloc[abs(dt - dl).argmin()]
    return r, vol.bs_price(WH.O[f], r.strike, r["T"] + T_OPEN, r.iv * WH.IVM, "P", bt.rate[f]) - (1 - 2 * WH.MORN[1]) * (r.ask - r.bid)


def main():
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
    WH.vol, WH.O, WH.T_OPEN, WH.morning = vol, bt.t["QQQ"].bars["open"], T_OPEN, morning
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    call = WH.rules(bt, "QQQ")["down+intra"]
    runs = [(None, None, None, 1.0)] + [(m, h, g, ivm) for ivm in (0.8, 1.0, 1.2) for m, h, g in
            (((-1, 0.5), None, None), ((0.01, 0.5), None, None), (None, (0.01, 0.02, 0.5), None), (None, (0.03, 0.02, 0.5), None), (None, None, (0.02, False, 0.5)))]
    for WH.MORN, WH.HEDGE, WH.GAP, WH.IVM in runs:
        e, log = WH.wheel(bt, "QQQ", call, True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~blk, fill=0.5)
        s = WH.stats(e)
        print("iv x", WH.IVM, "morning", WH.MORN, "hedge", WH.HEDGE, "gap", WH.GAP, f"hedges {sum(x[1] == 'hedge' for x in log)}",
              " ".join(f"{k} {v * (1 if k == 'sharpe' else 100):.2f}" for k, v in s.items()), flush=True)


if __name__ == "__main__":
    main()
