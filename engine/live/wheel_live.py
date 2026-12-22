"""Final QQQ wheel, live on IB Gateway: run once a day near the close; it drafts the day's orders, you transmit them.

Rule (RESEARCH_LOG 2026-12-13, engine/experiments/wheel.py): flat -> sell a 0.20-delta ~7-DTE put sized on cash, none
while AAPL/MSFT/NVDA/AMZN/META/GOOGL report within 10 days; assigned -> sell a 0.50-delta ~7-DTE call on all shares on
down+intra days (adjusted close < EMA50, residual DD score vs SPY < 0, close < open); a put whose stock closes below its
level at the sale while the put's ask < its premium is bought back on the next run and a new put sold (+roll); open expiry-day shorts
retain their collateral until closed or settled. Signals use the last completed daily bar (the backtest fills at the next close).

Orders are limit at mid, sent with deactivate=True: parked at IBKR, nothing executes until you transmit them in TWS or
Client Portal (transmit=False orders would be lost on Gateway, which has no window). --dry places nothing.
--live --max USD transmits instead: only in a session's last 30 minutes (15:30-16:00 New York, 12:30-13:00 on early closes); each order sits at mid for 120 s (--reach x: steps
x of the way to the far side over 90 s; 1 = the far side) and the rest is cancelled; a +roll sells the new put only once the buyback has filled;
puts are capped at --max USD of strike notional; nothing trades if the spot is >10% from the last close or a file
named STOP is in the working folder. --lev x sizes puts on x times the cash (margin account; refused when IBKR's
excess liquidity is under 20% of net liquidation). Cash is USD only (USD cash balance + SGOV); CAD is ignored.
Scheduled, e.g. crontab (MAILTO mails each run's output, failures included):
  MAILTO=you@example.com
  CRON_TZ=America/New_York       (its own line: cronie; on a cron without CRON_TZ set the host clock to New York,
                                  else 15:45 UTC/host time is outside the window and the wheel never trades)
  45 15 * * 1-5  cd engine/live && docker compose run --rm wheel --live --max 210000; docker compose run --rm overlays --live
  45 12 * * 1-5  same line: on a full session both exit before IB (outside the window); on an early close (13:00) they trade
  (overlays after the wheel on one line, not a later cron minute: they read the wheel's legs and must start inside the window)

  python wheel_live.py [--port 4002 (paper) | 4001 (live)] [--host 127.0.0.1] [--dry]
  with Gateway + IBC in Docker (engine/live/docker-compose.yml; .env holds IB_USER, IB_PASSWORD, TRADING_MODE,
  EODHD_API_KEY):  docker compose up -d gateway   once (approve the IBKR Mobile push), then daily
                   docker compose run --rm wheel [--dry]
Needs EODHD_API_KEY (earnings calendar). Legs listed in overlays_state.json (overlays_live.py) and orders with orderRef
"ovl-..." are not the wheel's and are ignored. wheel_state.json in the working folder keeps each put's spot at sale (+roll).

Loop guard (blocked()), however often the script is started: one sale and one buyback a day, filled or not; nothing is
bought back on the day of a sale; a +roll flagged today is bought back on a later day only; 3 buybacks in 7 days stop the
next one (a correct daily run cannot make more). Orders are logged in wheel_state.json before they are sent, and IBKR's
own executions of the day are checked too, so a crash or a lost state file does not repeat an order the same day.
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

import exchange_calendars as xc
import numpy as np
import pandas as pd
from ib_async import IB, LimitOrder, Option, Stock, util

MAX_ROLLS = 3                                                        # buybacks in 7 days; a put lives 2 sessions at least
TK, PUT_D, CALL_D, DTE, MEGA = "QQQ", 0.20, 0.50, 7, ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL")
STATE = pathlib.Path("wheel_state.json")
OVL = pathlib.Path("overlays_state.json")                           # overlays_live.py legs: not the wheel's


NY = ZoneInfo("America/New_York")
CAL = xc.get_calendar("XNYS")
STOP = pathlib.Path("STOP")


def now_ny():
    return dt.datetime.now(NY)


def allowed(today):
    """The session's last 30 minutes: 15:30-16:00 New York, 12:30-13:00 on early-close days (the backtest trades every close)."""
    now = now_ny()
    if STOP.exists() or now.date() != today or not CAL.is_session(today):
        return False
    close = CAL.session_close(today)
    return close - pd.Timedelta(minutes=30) <= now < close


def fresh(t):
    stamp = getattr(t, "time", None)
    return (stamp is not None and stamp.tzinfo is not None and getattr(t, "marketDataType", None) == 1
            and 0 <= (now_ny() - stamp).total_seconds() <= 30)


def quoted(t):
    return fresh(t) and 0 < t.bid <= t.ask and math.isfinite(t.ask)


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


def ovl_ids():
    return {i for s in json.loads(OVL.read_text()).get("legs", {}).values() for i, *_ in s["legs"]} if OVL.exists() else set()


def ovl_max_loss(pos):
    """Worst expiry payoff ($, >= 0) of the open overlay legs (overlays_state.json conIds x IBKR's signed positions), longs at
    intrinsic only: an A bull put spread = width x 100 x n; S / D (debits already out of cash) = 0 beyond the debit."""
    legs = [(r, k, p.position) for s in (json.loads(OVL.read_text()).get("legs", {}).values() if OVL.exists() else [])
            for i, r, k, *_ in s["legs"] for p in pos if p.contract.conId == i and p.position]
    if not legs:
        return 0.0
    ks = sorted({k for _, k, _ in legs})
    payoff = lambda S: 100 * sum(q * (max(k - S, 0) if r == "P" else max(S - k, 0)) for r, k, q in legs)
    return max(0.0, -min(payoff(S) for S in [0.0, *ks, 3 * ks[-1]]))


def pick(ib, stk, right, delta, spot, today, rng=None):
    """Contract nearest the delta in the expiry closest to DTE days, spread <= 10% of mid + 0.05 (backtest pick());
    two expiries equally close (6 and 8 days): the one whose pick has the tighter spread / mid (engine/live/tiebreak.py)."""
    ch = next(c for c in ib.reqSecDefOptParams(TK, "", "STK", stk.conId) if c.exchange == "SMART" and c.tradingClass == TK)
    days = lambda e: (dt.datetime.strptime(e, "%Y%m%d").date() - today).days
    best = min(abs(days(e) - DTE) for e in ch.expirations)
    if best > 3.5:
        return None
    lo, hi = rng or ((0.88, 1.0) if right == "P" else (0.97, 1.05))
    ok = []
    for exp in [e for e in ch.expirations if abs(days(e) - DTE) == best]:   # one expiry at a time: ~100 market data lines
        cs = ib.qualifyContracts(*[Option(TK, exp, k, right, "SMART", tradingClass=TK) for k in ch.strikes if lo * spot <= k <= hi * spot])
        ts = [ib.reqMktData(c) for c in cs if c]
        ib.sleep(5)
        for c in cs:
            if c:
                ib.cancelMktData(c)
        g = [t for t in ts if t.modelGreeks and quoted(t) and t.ask - t.bid <= 0.10 * (t.bid + t.ask) / 2 + 0.05
             and t.modelGreeks.delta is not None and abs(abs(t.modelGreeks.delta) - delta) <= 0.1]
        if g:
            ok.append(min(g, key=lambda t: abs(abs(t.modelGreeks.delta) - delta)))
    return min(ok, key=lambda t: (t.ask - t.bid) / (t.ask + t.bid)) if ok else None


def load():
    return json.loads(STATE.read_text()) if STATE.exists() else {}


def save(state):
    tmp = STATE.with_suffix(".tmp"); tmp.write_text(json.dumps(state)); tmp.replace(STATE)


def blocked(ib, action, today):
    """Why this order must not go out now (loop guard), or None. Counts our log and IBKR's executions (yours included)."""
    log, ny = load().get("orders", []), ZoneInfo("America/New_York")
    done = [a for d, a, *_ in log if d == today.isoformat()]
    done += [{"SLD": "SELL", "BOT": "BUY"}.get(f.execution.side) for f in ib.reqExecutions() if f.contract.symbol == TK
             and f.contract.secType == "OPT" and not getattr(f.execution, "orderRef", "").startswith("ovl") and f.execution.time.astimezone(ny).date() == today]
    if action in done:
        return f"a {action} of {TK} options was already sent today"
    if action == "BUY" and "SELL" in done:
        return f"{TK} options were sold today, no buyback on the same day"
    week = [d for d, a, _, f in log if a == "BUY" and f and (today - dt.date.fromisoformat(d)).days < 7]
    if action == "BUY" and len(week) >= MAX_ROLLS:
        return f"{len(week)} buybacks in the last 7 days {week}: check the account by hand"


def work_order(ib, args, today, c, o, tr, px, far, state, persist, reference):
    """Monitor one submitted order. Never release the next leg on a cancellation timeout."""
    terminal = {"Filled", "Cancelled", "ApiCancelled"}
    for second in range(1, 121):
        if tr.orderStatus.status in terminal:
            break
        ib.sleep(1)
        if tr.orderStatus.status in terminal or not allowed(today):
            break
        if second in (30, 60, 90) and args.reach and tr.orderStatus.status == "Submitted":
            o.lmtPrice = round(px + (far - px) * args.reach * second / 90, 2)
            ib.placeOrder(c, o)
    if tr.orderStatus.status not in terminal:
        ib.cancelOrder(o)
        for _ in range(15):
            if tr.orderStatus.status in terminal:
                break
            ib.sleep(1)
        if tr.orderStatus.status not in terminal:
            state["unconfirmed"] = [today.isoformat(), reference]
            persist(state)
            raise RuntimeError("Cancellation unconfirmed. Reconcile broker fills and local state before resuming.")


def draft(ib, args, action, n, t, why, today, record=None):
    """Draft at mid; with --live, transmit and work it: mid, then 3 steps --reach of the way to the far side, 30 s each, cancel the rest.
    record: state entries saved with the order log before anything is sent (a put's spot at sale), so a crash or an
    unconfirmed cancellation after a fill cannot lose them. Returns (contracts filled, average price)."""
    if not quoted(t):
        print("Invalid or stale option quote.")
        return 0, 0.0
    px = round((t.bid + t.ask) / 2, 2)
    c = t.contract
    why_not = blocked(ib, action, today)
    if why_not:
        print(f"LOOP GUARD: {why_not}. {action} {n} {TK} {c.strike} {c.right} not sent."); return 0, 0.0
    print(f"{'ORDER' if args.live else 'DRAFT'} {action} {n} {TK} {c.lastTradeDateOrContractMonth} {c.strike} {c.right} @ {px} "
          f"(bid {t.bid} ask {t.ask}{f' delta {t.modelGreeks.delta:.2f}' if t.modelGreeks and t.modelGreeks.delta is not None else ''}): {why}")
    if args.dry:
        return n, px
    o = LimitOrder(action, n, px, tif="DAY", deactivate=not args.live, orderRef="wheel", account=args.account)
    if args.live or record:                                          # logged before it is sent: a crash cannot repeat it
        state = load()
        if record:                                                   # a new put: any older +roll flag is moot
            state = {k: v for k, v in state.items() if k != "roll"} | record
        if args.live:
            state["orders"] = state.get("orders", [])[-50:] + [[today.isoformat(), action, c.conId, 0]]
        save(state)
    if STOP.exists() or (args.live and not allowed(today)) or not quoted(t):
        return 0, 0.0
    tr = ib.placeOrder(c, o)
    if not args.live:
        print("Draft parked. Confirm fills with broker before continuing.")
        return 0, 0.0
    far = t.bid if action == "SELL" else t.ask
    work_order(ib, args, today, c, o, tr, px, far, state, save, [action, c.conId])
    f, avg = int(tr.orderStatus.filled), tr.orderStatus.avgFillPrice
    state["orders"][-1][3] = f; save(state)
    print(f"{'FILLED' if f == n else 'PARTIAL' if f else 'UNFILLED'} {f}/{n} @ {avg}")
    return f, avg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1"); ap.add_argument("--port", type=int, default=4002)
    ap.add_argument("--client", type=int, default=17); ap.add_argument("--dry", action="store_true")
    ap.add_argument("--live", action="store_true", help="transmit orders instead of drafting them")
    ap.add_argument("--reach", type=float, default=0, help="share of the half-spread an order may give up (0 = mid only, as backtested)")
    ap.add_argument("--lev", type=float, default=1.0, help="puts sized on lev x USD cash (1 = cash-secured; >1 needs a margin account)")
    ap.add_argument("--max", type=float, default=0, help="cap on put strike notional, USD (required with --live)")
    args = ap.parse_args()
    now = now_ny()
    if STOP.exists():
        raise SystemExit("STOP file present: nothing done.")
    if not (0 <= args.reach <= 1 and 0 < args.lev < math.inf and 0 <= args.max < math.inf):
        ap.error("Require 0 <= reach <= 1, positive leverage and nonnegative finite cap")
    if args.live and not args.max:
        ap.error("--live needs --max")
    if args.live and not allowed(now.date()):
        raise SystemExit(f"--live runs only in the session's last 30 minutes (15:30-16:00 New York, 12:30-13:00 on early closes; now {now:%a %H:%M}).")
    ib = IB(); ib.connect(args.host, args.port, clientId=args.client)
    ib.reqMarketDataType(1)
    run(ib, args, now.date())
    ib.sleep(2); ib.disconnect()


def run(ib, args, today):
    state = load()
    if state.get("unconfirmed"):
        raise RuntimeError("Unconfirmed order in wheel_state.json. Reconcile with broker before resuming.")
    accounts = ib.managedAccounts()
    if len(accounts) != 1 or not accounts[0]:
        raise RuntimeError("Wheel requires exactly one managed account")
    args.account = accounts[0]
    if state.get("account", args.account) != args.account:
        raise RuntimeError("Wheel state belongs to another account")
    if not args.dry and "account" not in state:
        state["account"] = args.account
        save(state)
    roll = state.get("roll")
    roll = roll if isinstance(roll, dict) else {}                    # a flag without a day (older versions) is checked again

    open_ = [o for o in ib.reqAllOpenOrders() if o.contract.symbol == TK and not o.order.orderRef.startswith("ovl")]
    if open_:
        print("Open QQQ orders already at IBKR (transmit or cancel them first):")
        for o in open_:
            print(" ", o.contract.localSymbol, o.order.action, o.order.totalQuantity, o.order.lmtPrice, o.orderStatus.status)
        return
    stk, spy = ib.qualifyContracts(Stock(TK, "SMART", "USD"), Stock("SPY", "SMART", "USD"))
    q, s = bars(ib, stk), bars(ib, spy)
    sig = call_signal(q, s.close)
    done = q.index[q.index.date < today]                             # today's bar is still forming
    expected = CAL.previous_session(today).date() if CAL.is_session(today) else None
    if not len(done) or done[-1].date() != expected or done[-1] not in s.index:
        print("Missing previous session data. No order.")
        return
    d = done[-1]
    st = ib.reqMktData(stk); ib.sleep(2)
    spot = st.marketPrice()
    if not fresh(st) or not (0 < spot < math.inf and 0 < q.close[d] < math.inf):
        print("Missing or stale live market data. No order.")
        return

    if abs(spot / q.close[d] - 1) > 0.10:
        print(f"Spot {spot:.2f} is >10% from the last close {q.close[d]:.2f}: bad quote? Nothing done."); return

    pos = ib.positions()
    balances, portfolio = ib.accountValues(), ib.portfolio()
    if any(v.account != args.account for v in [*pos, *balances, *portfolio]):
        raise RuntimeError("Account mismatch in broker data")
    sh = sum(p.position for p in pos if p.contract.symbol == TK and p.contract.secType == "STK")
    ov = ovl_ids()
    shorts = [p for p in pos if p.contract.symbol == TK and p.contract.secType == "OPT" and p.position < 0 and p.contract.conId not in ov]
    cash = sum(float(v.value) for v in balances if v.tag == "CashBalance" and v.currency == "USD")
    cash += sum(p.marketValue for p in portfolio if p.contract.symbol == "SGOV")
    ovl_risk = ovl_max_loss([p for p in pos if p.contract.symbol == TK and p.contract.secType == "OPT"])
    cash -= ovl_risk                                                  # overlay legs' max loss is not free to secure a put
    print(f"{today}: {TK} {spot:.2f}, {sh:.0f} shares, cash+SGOV less overlay max loss ${ovl_risk:,.0f}: ${cash:,.0f}, shorts "
          f"{[(p.contract.localSymbol, p.position) for p in shorts]}; down+intra {d.date()}: {bool(sig[d])}")
    if sh < 0:                                                        # e.g. an overlay long put exercised at expiry
        print(f"Short {-sh:.0f} {TK} shares: not the wheel's state (cash holds the short sale), nothing drafted."); return
    if len(shorts) > 1:
        print("More than one short QQQ option: not the wheel's state, nothing drafted."); return

    short, sig_day = shorts[0] if shorts else None, d
    if short:
        c = ib.qualifyContracts(short.contract)[0]
        exp, k, n = dt.datetime.strptime(c.lastTradeDateOrContractMonth, "%Y%m%d").date(), c.strike, -int(short.position)
        if roll.get("id") == str(c.conId) and roll["day"] < today.isoformat() and exp > today:   # flagged on an earlier day's close: buy back now; on expiry day let it expire (backtest wheel.py)
            t = ib.reqMktData(c); ib.sleep(3)
            if quoted(t):
                f, px = draft(ib, args, "BUY", n, t, "+roll flagged on the last close", today)
                cash -= px * 100 * f
                if f < n:
                    print(f"Buyback {f}/{n} filled: no new put until it is closed (the next session's run goes on, or finish it by hand)."); return
                short = None
            else:
                print(f"No quote for {c.localSymbol}: +roll not drafted, holding.")
        elif exp <= today:
            print(f"{c.localSymbol} still open. Wait for settlement before replacing.")
            return
        elif c.right == "P":                                         # +roll check on this close, bought back next run
            t = ib.reqMktData(c); ib.sleep(3)
            sold, prem, *on = state.get(str(c.conId), (None, None))   # spot and bid at the sale (the backtest's premium), day
            if sold is None:
                print(f"No spot at sale for {c.localSymbol} in {STATE}: +roll not checked.")
            elif on == [today.isoformat()]:
                print(f"{c.localSymbol} was sold today: +roll is checked from the next session.")
            elif quoted(t) and spot < sold and t.ask < prem:
                print(f"+roll flagged: {spot:.2f} < {sold:.2f} at sale, ask {t.ask} < bid at sale {prem}; the next session's run buys it back.")
                if not args.dry:
                    save(state | {"roll": {"id": str(c.conId), "day": today.isoformat()}})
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
        draft(ib, args, "SELL", int(sh // 100), t, f"down+intra on {sig_day.date()}", today)
    else:
        ev = earnings_soon(sig_day.date())
        if ev:
            print(f"No put: mega-cap earnings within 10 days {ev}."); return
        t = pick(ib, stk, "P", PUT_D, spot, today)
        if t is None:
            print("No liquid 0.20-delta put near 7 DTE."); return
        n = int(cash * args.lev // (t.contract.strike * 100))
        if args.lev > 1:                                              # margin: refuse when IBKR's cushion is already thin
            av = {v.tag: float(v.value) for v in balances if v.tag in ("ExcessLiquidity", "NetLiquidation")}  # base currency, as overlays_live
            if av.get("ExcessLiquidity", 0) < 0.20 * av.get("NetLiquidation", 1e18):
                print(f"Excess liquidity {av} under 20% of net liquidation: no put on margin."); return
        if args.max:
            n = min(n, int(args.max // (t.contract.strike * 100)))
        if n <= 0:                                                    # negative cash (overlay debits) must not become a negative order
            print(f"Cash ${cash:,.0f} secures no put at {t.contract.strike}."); return
        # spot and bid at sale saved before the order goes out (parked drafts too: the +roll check must run on a put
        # transmitted by hand; a crash or unconfirmed cancel after a fill must not lose it)
        draft(ib, args, "SELL", n, t, f"cash-secured on ${cash:,.0f}{f' x{args.lev:g} margin' if args.lev > 1 else ''}", today,
              record={str(t.contract.conId): (spot, t.bid, today.isoformat())})


if __name__ == "__main__":
    main()
