"""RSI(2) dip-buy carved out of the stack (RESEARCH_LOG 2026-12-23 'RSI2 carve-out on the live stack alone': 43.96 / 2.42 / -9.97
vs the stack 44.90 / 2.36 / -10.98; OOS 40.02 / 2.20 vs 42.52 / 2.17). Run after overlays_live.py, in the same 15:30-16:00 window.

15 ETFs; one is bought when its RSI(2) < 10 and it is above its 200-day average, with 1/15 of the capital (USD cash + SGOV + QQQ
shares + these ETFs), and sold once it closes above its 5-day average. Today's price stands in for today's close, as in wheel_live.
The money comes out of the wheel's cash, so the wheel and the overlays size smaller while an ETF is held (the carve-out).
QQQM stands in for QQQ: QQQ shares belong to the wheel. Every share of these tickers in the account is taken as this sleeve's.

One order per ETF a day at the mid, orderRef 'rsi2-<ETF>-<buy|sell>'; drafts parked at IBKR by default (transmit by hand),
--live transmits, --dry prints only. Buys are skipped while IBKR's excess liquidity is under 20% of net liquidation; when USD
cash cannot pay for them, an SGOV sell for the shortfall is drafted next to them.
shortcut: capital leaves out the wheel's short options (overlays_live deducts their intrinsic); off by under a slot when deep ITM.
  docker compose run --rm rsi2 [--dry | --live]
"""
import argparse
import datetime as dt
import math

import pandas as pd
from ib_async import IB, LimitOrder, Stock

import wheel_live as W

ETFS = ["SPY", "QQQM", "XLU", "XLP", "XLV", "IWM", "DIA", "XLK", "XLF", "XLI", "XLB", "XLY", "XLE", "EFA", "EEM"]


def signal(closes, held):
    """closes: daily closes ending with today's price. -> 'buy', 'sell' or None (backtest: long_only_streams2.mr)."""
    d = closes.diff(); u = d.clip(lower=0).ewm(alpha=.5).mean(); v = (-d).clip(lower=0).ewm(alpha=.5).mean()
    rsi2, x = (100 - 100 / (1 + u / v)).iloc[-1], closes.iloc[-1]
    if held:
        return "sell" if x > closes.iloc[-5:].mean() else None
    return "buy" if len(closes) >= 200 and rsi2 < 10 and x > closes.iloc[-200:].mean() else None


def order(ib, args, today, c, side, n, t, why):
    ref = f"rsi2-{c.symbol}-{side.lower()}"
    if any(getattr(f.execution, "orderRef", "") == ref and f.execution.time.astimezone(W.NY).date() == today for f in ib.reqExecutions()):
        print(f"LOOP GUARD: {ref} already sent today."); return
    if n <= 0 or not W.quoted(t):
        print(f"{c.symbol}: {side} {n} skipped (no size or no live quote)."); return
    mid = round((t.bid + t.ask) / 2, 2)
    print(f"{c.symbol}: {side} {n} @ {mid:.2f} ({why})")
    if args.dry or W.STOP.exists() or (args.live and not W.allowed(today)):
        return
    ib.placeOrder(c, LimitOrder(side, n, mid, tif="DAY", deactivate=not args.live, orderRef=ref, account=args.account))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1"); ap.add_argument("--port", type=int, default=4002)
    ap.add_argument("--client", type=int, default=19); ap.add_argument("--dry", action="store_true")
    ap.add_argument("--live", action="store_true", help="transmit orders instead of drafting them")
    args = ap.parse_args()
    now = W.now_ny()
    if W.STOP.exists():
        raise SystemExit("STOP file present: nothing done.")
    if args.live and not W.allowed(now.date()):
        raise SystemExit(f"--live runs only in the session's last 30 minutes (now {now:%a %H:%M}).")
    ib = IB(); ib.connect(args.host, args.port, clientId=args.client)
    ib.reqMarketDataType(1)
    run(ib, args, now.date())
    ib.sleep(2); ib.disconnect()


def run(ib, args, today):
    accounts = ib.managedAccounts()
    if len(accounts) != 1 or not accounts[0]:
        raise RuntimeError("rsi2 requires one account")
    args.account = accounts[0]
    open_ = [o for o in ib.reqAllOpenOrders() if o.contract.symbol in ETFS + ["SGOV"]]
    if open_:
        print("Open orders in these ETFs or SGOV at IBKR (transmit or cancel them first):", [o.contract.symbol for o in open_]); return
    balances, assets = ib.accountValues(), ib.portfolio()
    if any(v.account != args.account for v in [*balances, *assets]):
        raise RuntimeError("Account mismatch in rsi2 data")
    cash = sum(float(v.value) for v in balances if v.tag == "CashBalance" and v.currency == "USD")
    held = {p.contract.symbol: p.position for p in assets if p.contract.secType == "STK" and p.contract.symbol in ETFS and p.position}
    cap = cash + sum(p.marketValue for p in assets if p.contract.secType == "STK" and p.contract.symbol in ETFS + ["QQQ", "SGOV"])
    av = {v.tag: float(v.value) for v in balances if v.tag in ("ExcessLiquidity", "NetLiquidation")}
    thin = av.get("ExcessLiquidity", 0) < 0.20 * av.get("NetLiquidation", 1e18)
    print(f"{today}: capital ${cap:,.0f}, USD cash ${cash:,.0f}, held {held}, margin thin {thin}")
    if not 0 < cap < math.inf:
        print("No capital figure. Nothing done."); return

    buys = []
    for tk in ETFS:
        c = ib.qualifyContracts(Stock(tk, "SMART", "USD"))[0]
        b = W.bars(ib, c)
        b = b[b.index.date < today].close
        t = ib.reqMktData(c); ib.sleep(2)
        spot = t.marketPrice()
        if b.empty or b.index[-1].date() < today - dt.timedelta(days=5) or not W.fresh(t) or not 0 < spot < math.inf \
                or abs(spot / b.iloc[-1] - 1) > 0.10:
            print(f"{tk}: missing, stale or >10% off quote. Skipped."); continue
        s = signal(pd.concat([b, pd.Series([spot])], ignore_index=True), tk in held)
        if s == "sell":
            order(ib, args, today, c, "SELL", int(held[tk]), t, "close above its 5-day average")
        elif s == "buy" and not thin:
            buys.append((c, int(cap / len(ETFS) // spot), t))
        elif s == "buy":
            print(f"{tk}: buy signal, margin thin: skipped.")
    need = sum(n * (t.bid + t.ask) / 2 for _, n, t in buys) - cash
    if buys and need > 0:
        g = ib.qualifyContracts(Stock("SGOV", "SMART", "USD"))[0]; gt = ib.reqMktData(g); ib.sleep(2)
        if W.quoted(gt):
            order(ib, args, today, g, "SELL", math.ceil(need / gt.bid), gt, f"pays the ETF buys (${need:,.0f} short of USD cash)")
        else:
            print(f"SGOV: no live quote, ${need:,.0f} of the buys would run on margin.")
    for c, n, t in buys:
        order(ib, args, today, c, "BUY", n, t, "RSI(2) < 10 above its 200-day average")


if __name__ == "__main__":
    main()
