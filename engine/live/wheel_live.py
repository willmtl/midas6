"""Final QQQ wheel, live on IB Gateway: run once a day near the close; it drafts the day's orders, you transmit them.

Rule (RESEARCH_LOG 2026-12-13, engine/experiments/wheel.py): flat -> sell a 0.20-delta ~7-DTE put sized on cash, none
while AAPL/MSFT/NVDA/AMZN/META/GOOGL report within 10 days; assigned -> sell a 0.50-delta ~7-DTE call on all shares on
down+intra days (adjusted close < EMA50, residual DD score vs SPY < 0, close < open); a put whose stock closes below its
level at the sale while the put's ask < its premium is bought back on the next run and a new put sold (+roll); a short expiring OTM
today is replaced now (exp_same). Signals use the last completed daily bar (the backtest fills at the next close).

Orders are limit at mid, sent with deactivate=True: parked at IBKR, nothing executes until you transmit them in TWS or
Client Portal (transmit=False orders would be lost on Gateway, which has no window). --dry places nothing.

  python wheel_live.py [--port 4002 (paper) | 4001 (live)] [--host 127.0.0.1] [--dry]
  with Gateway + IBC in Docker (engine/live/docker-compose.yml; .env holds IB_USER, IB_PASSWORD, TRADING_MODE,
  EODHD_API_KEY):  docker compose up -d gateway   once (approve the IBKR Mobile push), then daily
                   docker compose run --rm wheel [--dry]
Needs EODHD_API_KEY (earnings calendar). wheel_state.json in the working folder keeps each put's spot at sale (+roll).
"""
import argparse
import datetime as dt
import json
import math
import os
import pathlib
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from ib_async import IB, LimitOrder, Option, Stock, util

TK, PUT_D, CALL_D, DTE, MEGA = "QQQ", 0.20, 0.50, 7, ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL")
STATE = pathlib.Path("wheel_state.json")


def ema(s, n):
    return s.ewm(span=n, adjust=False, min_periods=n).mean()


def call_signal(bars, spy):
    """down+intra per day, as engine rules(); bars: adjusted open/close, spy: adjusted close (engine/indicators.py)."""
    c = bars.close
    r, rm = c.pct_change(), spy.pct_change().reindex(c.index)
    beta = (r.rolling(60).cov(rm) / rm.rolling(60).var()).shift(1)
    resid = r - beta * rm
    eq = np.log((1 + resid).clip(lower=1e-6)).fillna(0.0).cumsum()
    dd = np.exp(eq - eq.rolling(60).max()) - 1
    risk = np.sqrt(ema(resid.clip(upper=0) ** 2, 14)) + (-dd).clip(lower=0) * 0.10
    srt = ema((ema(resid, 14) / risk).where(risk > 1e-8, 0.0).where(risk.notna()), 3)
    return (c < ema(c, 50)) & (srt < 0) & (c < bars.open)


def earnings_soon(d, days=10):
    """A mega cap reports on d..d+days (report day or the day after within d+1..d+days, as earnings_block)."""
    q = urllib.parse.urlencode({"api_token": os.environ["EODHD_API_KEY"], "fmt": "json", "from": d.isoformat(),
                                "to": (d + dt.timedelta(days=days)).isoformat(), "symbols": ",".join(k + ".US" for k in MEGA)})
    ev = json.load(urllib.request.urlopen(f"https://eodhd.com/api/calendar/earnings?{q}", timeout=30))["earnings"]
    return sorted({(e["code"], e["report_date"]) for e in ev})


def bars(ib, c, what="ADJUSTED_LAST", span="3 Y"):
    df = util.df(ib.reqHistoricalData(c, "", span, "1 day", what, True))
    return df.set_index(pd.to_datetime(df.date))[["open", "close"]]


def pick(ib, stk, right, delta, spot, today):
    """Contract nearest the delta in the expiry closest to DTE days, spread <= 10% of mid + 0.05 (backtest pick());
    two expiries equally close (6 and 8 days): the one whose pick has the tighter spread / mid (engine/live/tiebreak.py)."""
    ch = next(c for c in ib.reqSecDefOptParams(TK, "", "STK", stk.conId) if c.exchange == "SMART" and c.tradingClass == TK)
    days = lambda e: (dt.datetime.strptime(e, "%Y%m%d").date() - today).days
    best = min(abs(days(e) - DTE) for e in ch.expirations)
    if best > 3.5:
        return None
    lo, hi = (0.88, 1.0) if right == "P" else (0.97, 1.05)
    ok = []
    for exp in [e for e in ch.expirations if abs(days(e) - DTE) == best]:   # one expiry at a time: ~100 market data lines
        cs = ib.qualifyContracts(*[Option(TK, exp, k, right, "SMART", tradingClass=TK) for k in ch.strikes if lo * spot <= k <= hi * spot])
        ts = [ib.reqMktData(c) for c in cs if c]
        ib.sleep(5)
        for c in cs:
            if c:
                ib.cancelMktData(c)
        g = [t for t in ts if t.modelGreeks and t.bid > 0 and t.ask > 0 and t.ask - t.bid <= 0.10 * (t.bid + t.ask) / 2 + 0.05
             and abs(abs(t.modelGreeks.delta) - delta) <= 0.1]
        if g:
            ok.append(min(g, key=lambda t: abs(abs(t.modelGreeks.delta) - delta)))
    return min(ok, key=lambda t: (t.ask - t.bid) / (t.ask + t.bid)) if ok else None


def draft(ib, args, action, n, t, why):
    px = round((t.bid + t.ask) / 2, 2)
    c = t.contract
    print(f"DRAFT {action} {n} {TK} {c.lastTradeDateOrContractMonth} {c.strike} {c.right} @ {px} (bid {t.bid} ask {t.ask}"
          f"{f' delta {t.modelGreeks.delta:.2f}' if t.modelGreeks else ''}): {why}")
    if not args.dry:
        ib.placeOrder(c, LimitOrder(action, n, px, tif="DAY", deactivate=True, orderRef="wheel"))
    return px


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1"); ap.add_argument("--port", type=int, default=4002)
    ap.add_argument("--client", type=int, default=17); ap.add_argument("--dry", action="store_true")
    args = ap.parse_args()
    ib = IB(); ib.connect(args.host, args.port, clientId=args.client)
    ib.reqMarketDataType(1)
    run(ib, args, dt.datetime.now(ZoneInfo("America/New_York")).date())
    ib.sleep(2); ib.disconnect()


def run(ib, args, today):
    state = json.loads(STATE.read_text()) if STATE.exists() else {}

    open_ = [o for o in ib.reqAllOpenOrders() if o.contract.symbol == TK]
    if open_:
        print("Open QQQ orders already at IBKR (transmit or cancel them first):")
        for o in open_:
            print(" ", o.contract.localSymbol, o.order.action, o.order.totalQuantity, o.order.lmtPrice, o.orderStatus.status)
        return
    stk, spy = ib.qualifyContracts(Stock(TK, "SMART", "USD"), Stock("SPY", "SMART", "USD"))
    q, s = bars(ib, stk), bars(ib, spy)
    sig = call_signal(q, s.close)
    done = q.index[q.index.date < today]                             # today's bar is still forming
    d = done[-1]
    st = ib.reqMktData(stk); ib.sleep(2)
    spot = st.marketPrice() if not math.isnan(st.marketPrice()) else q.close.iloc[-1]

    pos = ib.positions()
    sh = sum(p.position for p in pos if p.contract.symbol == TK and p.contract.secType == "STK")
    shorts = [p for p in pos if p.contract.symbol == TK and p.contract.secType == "OPT" and p.position < 0]
    cash = sum(float(v.value) for v in ib.accountValues() if v.tag == "CashBalance" and v.currency == "USD")
    cash += sum(p.marketValue for p in ib.portfolio() if p.contract.symbol == "SGOV")
    print(f"{today}: {TK} {spot:.2f}, {sh:.0f} shares, cash+SGOV ${cash:,.0f}, shorts "
          f"{[(p.contract.localSymbol, p.position) for p in shorts]}; down+intra {d.date()}: {bool(sig[d])}")
    if len(shorts) > 1:
        print("More than one short QQQ option: not the wheel's state, nothing drafted."); return

    short, sig_day = shorts[0] if shorts else None, d
    if short:
        c = ib.qualifyContracts(short.contract)[0]
        exp, k, n = dt.datetime.strptime(c.lastTradeDateOrContractMonth, "%Y%m%d").date(), c.strike, -int(short.position)
        if exp <= today:                                           # expires today: OTM -> replace it now (exp_same)
            if (c.right == "P" and spot < k) or (c.right == "C" and spot > k):
                print(f"{c.localSymbol} expires in the money today: assignment, nothing to draft."); return
            short, sig_day = None, q.index[-1]                       # signal on today's forming bar, as the backtest's close
        # the backtest has no quote on expiry day, so a roll flagged for it lets the put settle instead
        elif state.get("roll") == str(c.conId):                       # flagged on the last run's close: buy back now
            t = ib.reqMktData(c); ib.sleep(3)
            if t.bid > 0 and t.ask > 0:
                cash -= draft(ib, args, "BUY", n, t, "+roll flagged on the last close") * 100 * n
                short = None
            else:
                print(f"No quote for {c.localSymbol}: +roll not drafted, holding.")
        elif c.right == "P":                                         # +roll check on this close, bought back next run
            t = ib.reqMktData(c); ib.sleep(3)
            sold, prem = state.get(str(c.conId), (None, None))       # spot and bid at the sale (the backtest's premium)
            if sold is None:
                print(f"No spot at sale for {c.localSymbol} in {STATE}: +roll not checked.")
            elif spot < sold and 0 < t.ask < prem:
                print(f"+roll flagged: {spot:.2f} < {sold:.2f} at sale, ask {t.ask} < bid at sale {prem}; next run buys it back.")
                if not args.dry:
                    STATE.write_text(json.dumps(state | {"roll": str(c.conId)}))
            else:
                print(f"Holding {c.localSymbol}: bid at sale {prem}, ask {t.ask}, spot {spot:.2f} vs {sold} at sale.")
        else:
            print(f"Holding {c.localSymbol}.")
    if short:
        return

    if sh >= 100:
        if not sig[sig_day]:
            print(f"Shares held, no call signal on {sig_day.date()}: let them run."); return
        t = pick(ib, stk, "C", CALL_D, spot, today)
        if t is None:
            print("No liquid 0.50-delta call near 7 DTE."); return
        draft(ib, args, "SELL", int(sh // 100), t, f"down+intra on {sig_day.date()}")
    else:
        ev = earnings_soon(sig_day.date())
        if ev:
            print(f"No put: mega-cap earnings within 10 days {ev}."); return
        t = pick(ib, stk, "P", PUT_D, spot, today)
        if t is None:
            print("No liquid 0.20-delta put near 7 DTE."); return
        n = int(cash // (t.contract.strike * 100))
        if not n:
            print(f"Cash ${cash:,.0f} secures no put at {t.contract.strike}."); return
        draft(ib, args, "SELL", n, t, f"cash-secured on ${cash:,.0f}")
        if not args.dry:
            STATE.write_text(json.dumps({k: v for k, v in state.items() if k != "roll"} | {str(t.contract.conId): (spot, t.bid)}))


if __name__ == "__main__":
    main()
