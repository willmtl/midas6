"""A+D+S overlays next to the live QQQ wheel (RESEARCH_LOG 2026-12-19 'Take profit, calendar internals' and 'Checks on the 4x
take profit': all-in 45.37 / 2.38 / -10.98 vs the wheel 31.22 / 1.83 / -9.56). Run right after wheel_live.py, in the same
15:30-16:00 window.

A  held-share days (wheel holds >= 100 QQQ, no wheel call open): bull put spread, sell the ~7-DTE 0.10-delta put, buy the
   0.02-delta put of the same expiry; shares covered = min(2 x equity, 15% of equity / width), so the max loss is <= 15%;
   held to expiry, closed on its expiry day when the short is within 0.5% of the money (the backtest closed it at that close,
   no assignment); a new one from the next session.
D  every week: sell the ~7-DTE 0.15-delta put and call, buy the same strikes ~30 DTE (double calendar), net debit 3% of
   equity (the 3x calendar); on the shorts' expiry day all four legs are closed and a new one opened, only when the prior
   VIX close (FRED) is > 13.
S  put spread, buy days = first session of the month, or QQQ >= 3% above the last buy day's spot (re-strike after a rally):
   buy the ~30-DTE put nearest 2% below spot, sell the same expiry nearest 8% below, equity / (100 x spot) spreads; closed on
   the next buy day, on its expiry day, or once its mid is >= 4x the debit paid (then none until the next buy day).
P  QQQ below its 200-day average at the last close (Down regime, RESEARCH_LOG (110) rotation): first session of each week,
   buy the ~7-DTE put nearest 1% below spot, sell 2 x the same expiry's put nearest 4% below, P_UNITS x equity / (100 x spot)
   ratios (backtest weight 0.25 x its 10%-vol scale 2.15); closed on its expiry day. Below 4% the second short is naked.
   Each run also prints the target weights of net liquidation for the sleeves next to the stack (4% pullback swing sleeve,
   BTC sleeves; shell shorts excluded by the user), to be placed by hand; the wheel and overlays take the rest.
H  retired 2026-12-19 (replaced by S): an H still open is only closed, on the next first session or its expiry day.
Equity = USD cash + SGOV + QQQ shares at spot (the wheel's capital, the backtest's e). Needs a margin account (spreads,
calendars); A and D open nothing while IBKR's excess liquidity is under 20% of net liquidation.

Each action is one combo (BAG) order at the legs' mid, orderRef 'ovl-<sleeve>-<action>'; drafts parked at IBKR by default
(deactivate, transmit by hand), --live transmits and works it as wheel_live (--reach), --dry prints only. One order per
sleeve and action a day (state log + IBKR's executions). Legs are kept in overlays_state.json, which wheel_live reads to
leave them alone; quantities always come from IBKR's positions, so a draft not transmitted is simply forgotten next day.
shortcut: pick() is wheel_live's (+-0.1 delta tolerance), a crash-vol 0.02 put may come out nearer 0.10: A skips a spread
narrower than 1% of spot.
  docker compose run --rm overlays [--dry | --live]
"""
import argparse
import datetime as dt
import json
import math
import pathlib
from zoneinfo import ZoneInfo

from ib_async import IB, ComboLeg, Contract, LimitOrder, Option, Stock

import wheel_live as W

TK = W.TK
FILLS = pathlib.Path("overlays_fills.csv")                       # date,ref,ordered,filled,mid,natural,avg fill,reach,legs
PUT_R, CALL_R = (0.70, 1.0), (0.97, 1.20)                            # strike ranges for the overlay picks (x spot)
VIX_MIN = 13                                                         # D opens only when the prior VIX close > 13 (reports/stack_live_fix.md)
P_UNITS = 0.54                                                       # put ratios per $ of equity / (100 x spot)
TARGETS = {True: {"4% pullback swing sleeve (backend/swing_sleeve_live.py, 5 slots x 6%)": .3,   # QQQ > 200d
                  "BTC sleeve (x1.5 while BTC < 1.2x its 155d avg)": .25, "BTC OI reset": .05},
           False: {"4% pullback swing sleeve (backend/swing_sleeve_live.py, 5 slots x 6%)": .3, "put ratio P (this bot)": .25}}


def vix_prev(today):
    """Last VIX close before today (FRED VIXCLS, the backtest's source), None when FRED does not answer."""
    try:
        v = W.pd.read_csv("https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS", index_col=0, na_values=".").iloc[:, 0].dropna()
        return float(v[v.index < str(today)].iloc[-1])
    except Exception as x:
        print(f"VIX from FRED failed ({x}): D gate off today")


def load():
    return json.loads(W.OVL.read_text()) if W.OVL.exists() else {"legs": {}, "sent": []}


def save(st):
    tmp = W.OVL.with_suffix(".tmp"); tmp.write_text(json.dumps(st)); tmp.replace(W.OVL)


def a_contracts(eq, spot, sk, lk):
    """A spread count: shares covered min(2 x equity, 15% of equity / width), in 100s (backtest kA)."""
    return int(min(2, 0.15 * spot / (sk - lk)) * eq / spot // 100)


def s_buy_day(first, last, spot):
    """S buy day: first session of the month, no buy day yet (first run), or spot >= 3% above the last buy day's spot."""
    return first or last is None or spot >= 1.03 * last


def bid(t):
    """The bid, 0 when there is none (no bid: 0, -1 or NaN)."""
    return t.bid if t.bid > 0 else 0.0


def buyable(t):
    """A leg we buy (close a short) needs a fresh ask only: an expiring OTM short often shows no bid at all."""
    return W.quoted(t) or (W.fresh(t) and not t.bid > 0 and 0 < t.ask < math.inf)


def opt(ib, right, k, exp, buy=False):
    c = ib.qualifyContracts(Option(TK, exp, k, right, "SMART", tradingClass=TK))
    if not c or not c[0]:
        return None
    t = ib.reqMktData(c[0]); ib.sleep(3)
    return t if (buyable(t) if buy else W.quoted(t)) else None


def near(ib, stk, right, k, dte, today):
    """Quote for the strike nearest k that the expiry nearest dte days lists (ch.strikes merges all expiries: monthlies
    have $5 strikes only), trying the 6 nearest."""
    ch = next(c for c in ib.reqSecDefOptParams(TK, "", "STK", stk.conId) if c.exchange == "SMART" and c.tradingClass == TK)
    exp = min(ch.expirations, key=lambda e: abs((dt.datetime.strptime(e, "%Y%m%d").date() - today).days - dte))
    return next((t for s in sorted(ch.strikes, key=lambda s: abs(s - k))[:6] if (t := opt(ib, right, s, exp))), None)


def send(ib, args, st, sleeve, tag, legs, n, why, today):
    """One combo of legs [(ticker, +1 buy / -1 sell)] x n at mid, worked as wheel_live.draft. Returns contracts filled."""
    ref, ny = f"ovl-{sleeve}-{tag}", ZoneInfo("America/New_York")
    done = [d for d, r in st["sent"] if r == ref and d == today.isoformat()]
    done += [f for f in ib.reqExecutions() if getattr(f.execution, "orderRef", "") == ref and f.execution.time.astimezone(ny).date() == today]
    if done:
        print(f"LOOP GUARD: {ref} already sent today."); return 0
    if n <= 0 or not legs or not all(buyable(t) if s > 0 else W.quoted(t) for t, s in legs):
        print(f"{ref}: invalid size or quote")
        return 0
    mid = round(sum(s * (bid(t) + t.ask) / 2 for t, s in legs), 2)
    far = sum(s * (t.ask if s > 0 else t.bid) for t, s in legs)
    desc = ", ".join(f"{s:+d} {t.contract.lastTradeDateOrContractMonth} {t.contract.strike}{t.contract.right}" for t, s in legs)
    print(f"{'ORDER' if args.live else 'DRAFT'} {ref} {n} x [{desc}] @ {mid:+.2f} ({'debit' if mid > 0 else 'credit'}): {why}")
    if args.dry:
        return n
    bag = Contract(symbol=TK, secType="BAG", currency="USD", exchange="SMART", comboLegs=[
        ComboLeg(conId=t.contract.conId, ratio=abs(s), action="BUY" if s > 0 else "SELL", exchange="SMART") for t, s in legs])
    o = LimitOrder("BUY", n, mid, tif="DAY", deactivate=not args.live, orderRef=ref, account=args.account)
    st["sent"] = st["sent"][-100:] + [[today.isoformat(), ref]]
    save(st)                                                         # logged before it is sent: a crash cannot repeat it
    if W.STOP.exists() or (args.live and not W.allowed(today)):
        return 0
    tr = ib.placeOrder(bag, o)
    if not args.live:
        return None  # parked, track candidate legs but never confirm a close
    W.work_order(ib, args, today, bag, o, tr, mid, far, st, save, ref)
    f = int(tr.orderStatus.filled)
    print(f"{'FILLED' if f == n else 'PARTIAL' if f else 'UNFILLED'} {f}/{n} @ {tr.orderStatus.avgFillPrice}")
    with FILLS.open("a") as fh:                                      # fill vs mid per combo: the calendar paper-trade measure
        fh.write(f"{today},{ref},{n},{f},{mid},{far:.2f},{tr.orderStatus.avgFillPrice if f else ''},{args.reach},\"{desc}\"\n")
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1"); ap.add_argument("--port", type=int, default=4002)
    ap.add_argument("--client", type=int, default=18); ap.add_argument("--dry", action="store_true")
    ap.add_argument("--live", action="store_true", help="transmit orders instead of drafting them")
    ap.add_argument("--reach", type=float, default=0, help="share of the half-spread an order may give up (0 = mid only)")
    args = ap.parse_args()
    if not 0 <= args.reach <= 1:
        ap.error("--reach must be between zero and one")
    now = W.now_ny()
    if pathlib.Path("STOP").exists():
        raise SystemExit("STOP file present: nothing done.")
    if args.live and not W.allowed(now.date()):
        raise SystemExit(f"--live runs only in the session's last 30 minutes (15:30-16:00 New York, 12:30-13:00 on early closes; now {now:%a %H:%M}).")
    ib = IB(); ib.connect(args.host, args.port, clientId=args.client)
    ib.reqMarketDataType(1)
    run(ib, args, now.date())
    ib.sleep(2); ib.disconnect()


def run(ib, args, today):
    st = load()
    accounts = ib.managedAccounts()
    if len(accounts) != 1 or not accounts[0] or st.get("account", accounts[0]) != accounts[0]:
        raise RuntimeError("Overlays require one matching account")
    if st.get("unconfirmed"):
        raise RuntimeError("Reconcile unconfirmed overlay order before resuming")
    args.account = st["account"] = accounts[0]
    open_ = [o for o in ib.reqAllOpenOrders() if o.contract.symbol == TK]
    if open_:
        print("Open QQQ orders at IBKR (wheel or overlays; transmit or cancel them first):")
        for o in open_:
            print(" ", o.contract.localSymbol, o.order.action, o.order.totalQuantity, o.order.lmtPrice, o.order.orderRef)
        return
    stk = ib.qualifyContracts(Stock(TK, "SMART", "USD"))[0]
    q = W.bars(ib, stk, "TRADES", "1 Y")
    completed = q.index[q.index.date < today]
    if not len(completed) or not W.CAL.is_session(today) or completed[-1].date() != W.CAL.previous_session(today).date():
        print("Missing previous session data. No overlay orders.")
        return
    last = completed[-1]
    first = last.month != today.month                                # first session of the month
    new_week = last.date().isocalendar()[:2] != today.isocalendar()[:2]
    c = q.close[completed]
    regime = None if len(c) < 200 else bool(c.iloc[-1] > c.iloc[-200:].mean())   # True: QQQ above its 200d (Up)
    t = ib.reqMktData(stk); ib.sleep(2)
    spot = t.marketPrice()
    if not W.fresh(t) or not (0 < spot < math.inf and 0 < q.close[last] < math.inf):
        print("Missing or stale live market data. No overlay orders.")
        return
    if abs(spot / q.close[last] - 1) > 0.10:
        print(f"Spot {spot:.2f} is >10% from the last close {q.close[last]:.2f}: bad quote? Nothing done."); return

    positions, balances, assets = ib.positions(), ib.accountValues(), ib.portfolio()
    if any(v.account != args.account for v in [*positions, *balances, *assets]):
        raise RuntimeError("Account mismatch in overlay data")
    pos = {p.contract.conId: p for p in positions if p.contract.symbol == TK}
    sh = sum(p.position for p in pos.values() if p.contract.secType == "STK")
    cash = sum(float(v.value) for v in balances if v.tag == "CashBalance" and v.currency == "USD")
    cash += sum(p.marketValue for p in assets if p.contract.symbol == "SGOV")
    av = {v.tag: float(v.value) for v in balances if v.tag in ("ExcessLiquidity", "NetLiquidation")}  # base currency
    thin = av.get("ExcessLiquidity", 0) < 0.20 * av.get("NetLiquidation", 1e18)
    ov = {i for s in st["legs"].values() for i, *_ in s["legs"]}
    # the backtest marks the wheel's short option at intrinsic: deduct it so the sleeves size off the same equity
    itm = sum(-p.position * 100 * max(0.0, (p.contract.strike - spot) if p.contract.right == "P" else (spot - p.contract.strike))
              for c, p in pos.items() if p.position < 0 and p.contract.secType == "OPT" and c not in ov)
    eq = cash + sh * spot - itm
    wheel_call = any(p.position < 0 and p.contract.secType == "OPT" and p.contract.right == "C" and c not in ov for c, p in pos.items())
    print(f"{today}: {TK} {spot:.2f}, {sh:.0f} shares, equity ${eq:,.0f}, wheel call open {wheel_call}, first of month {first}, "
          f"margin thin {thin} {av}")

    nl = av.get("NetLiquidation", 0)
    if regime is not None and nl > 0:
        tw = TARGETS[regime]
        print(f"Regime {'Up' if regime else 'Down'} (QQQ vs 200d), targets of net liq ${nl:,.0f}: "
              + ", ".join(f"{k} {w:.0%} ${w * nl:,.0f}" for k, w in tw.items()) + ", wheel + overlays the rest")
    else:
        print("Regime unknown (< 200 sessions of QQQ bars or no net liq): no P, no targets.")

    held = {}                                                        # sleeve -> contracts held now (from IBKR)
    for s, rec in list(st["legs"].items()):
        qty = [pos[i].position if i in pos else 0 for i, *_ in rec["legs"]]
        if not any(qty):
            if rec["day"] < today.isoformat():                      # expired, closed by hand, or a draft never transmitted
                del st["legs"][s]
            continue
        units = [abs(x) / abs(sg) for x, (*_, sg) in zip(qty, rec["legs"])]   # P holds 2 shorts per long
        if len(set(units)) > 1 or any(x * sg < 0 for x, (*_, sg) in zip(qty, rec["legs"])):
            print(f"{s}: legs {qty} do not match {rec['legs']}: fix by hand, {s} left alone."); held[s] = -1; continue
        if rec.get("draft") and s == "S":
            st["s_last"] = rec["spot"]
            st.pop("s_due", None)
        rec["draft"] = False
        held[s] = int(units[0])
    if not args.dry:
        save(st)

    def legs_now(s):
        return [(opt(ib, r, k, x, buy=True) if sg < 0 else opt(ib, r, k, x), -sg) for _, r, k, x, sg in st["legs"][s]["legs"]]

    def close(s, why):
        lg = legs_now(s)
        if any(t is None for t, _ in lg):
            print(f"{s}: missing quote, keep all legs tracked and review expiry manually.")
            return False
        filled = send(ib, args, st, s, "close", lg, held[s], why, today)
        if filled != held[s]:
            return False
        if not args.dry:
            st["legs"].pop(s, None)
            save(st)
        return True

    def taken(s):
        return {i for k, r in st["legs"].items() if k != s for i, *_ in r["legs"]}

    def opened(s, lg, n, why, **details):
        if any(t.contract.conId in pos and t.contract.conId not in ov for t, _ in lg):
            print(f"{s}: a leg is the wheel's own contract (positions would net): skipped."); return
        if any(t.contract.conId in taken(s) for t, _ in lg):
            print(f"{s}: a leg is another overlay's contract (positions would net): skipped."); return
        f = send(ib, args, st, s, "open", lg, n, why, today)
        if (f or f is None) and not args.dry:
            if s == "S" and f:
                st["s_last"] = spot
                st.pop("s_due", None)
            st["legs"][s] = {**details, "draft": f is None, "day": today.isoformat(), "legs": [[t.contract.conId, t.contract.right, t.contract.strike,
                                                                 t.contract.lastTradeDateOrContractMonth, sg] for t, sg in lg]}
            save(st)

    exp_today = lambda s: st["legs"][s]["legs"][0][3] == today.strftime("%Y%m%d")

    # H: retired, close only
    if held.get("H", 0) > 0 and (first or exp_today("H")):
        if close("H", "first session of the month" if first else "expires today"):
            st["legs"].pop("H", None)

    # S: 2%/8% OTM put spread, re-struck after a 3% rally, sold at 4x its debit
    bought_today = st["legs"].get("S", {}).get("day") == today.isoformat()
    buy = not bought_today and (st.get("s_due") or s_buy_day(first, st.get("s_last"), spot))
    if buy and not args.dry:
        st["s_due"] = True
        save(st)
    if held.get("S", 0) > 0 and not bought_today:
        lg = legs_now("S")
        val = sum(-sg * (bid(t) + t.ask) / 2 for t, sg in lg) if all(t is not None for t, _ in lg) else 0.0
        why = "buy day" if buy else "expires today" if exp_today("S") else \
            f"worth {val:.2f} >= 4x debit {st['legs']['S']['debit']:.2f}" if val >= 4 * st["legs"]["S"]["debit"] else None
        if why and close("S", why):
            st["legs"].pop("S", None)
    if buy and 0 < eq < math.inf:
        lo, so = near(ib, stk, "P", 0.98 * spot, 30, today), near(ib, stk, "P", 0.92 * spot, 30, today)
        if lo and lo.contract.conId in taken("S"):                   # e.g. D's long put: a strike lower instead
            lo = opt(ib, "P", lo.contract.strike - 1, lo.contract.lastTradeDateOrContractMonth) \
                or opt(ib, "P", lo.contract.strike - 5, lo.contract.lastTradeDateOrContractMonth)   # monthly: $5 strikes
        if "S" in st["legs"]:
            print("S: old spread not closed yet, no new one.")
        elif lo and so and lo.contract.lastTradeDateOrContractMonth == so.contract.lastTradeDateOrContractMonth \
                and lo.contract.strike > so.contract.strike and lo.bid + lo.ask > so.bid + so.ask:
            debit = (lo.bid + lo.ask) / 2 - (so.bid + so.ask) / 2
            opened("S", [(lo, 1), (so, -1)], max(1, round(eq / (100 * spot))), f"2%/8% OTM put spread, debit {debit:.2f}, 1x equity",
                   debit=debit, spot=spot)
        else:
            print("S: no ~30-DTE 2%/8% OTM put pair in one expiry at a debit.")

    # D: weekly double calendar
    if held.get("D", 0) > 0 and exp_today("D"):
        if close("D", "shorts expire today"):
            st["legs"].pop("D", None); held.pop("D")
    vix = vix_prev(today) if "D" not in st["legs"] else None
    if vix is not None and vix <= VIX_MIN:
        print(f"D: prior VIX close {vix:.2f} <= {VIX_MIN}, no new calendar")
    elif "D" not in st["legs"] and not thin and 0 < eq < math.inf:
        p, c = W.pick(ib, stk, "P", 0.15, spot, today, PUT_R), W.pick(ib, stk, "C", 0.15, spot, today, CALL_R)
        if p and c and p.contract.lastTradeDateOrContractMonth == c.contract.lastTradeDateOrContractMonth:
            lp, lc = near(ib, stk, "P", p.contract.strike, 30, today), near(ib, stk, "C", c.contract.strike, 30, today)
            if lp and lc:                                             # monthly long has $5 strikes only: short moved to it
                ex7 = p.contract.lastTradeDateOrContractMonth           # re-quoted either way: pick()'s snapshot is cancelled
                p = opt(ib, "P", lp.contract.strike, ex7)               # and can be > 30 s old by now (send() needs fresh quotes)
                c = opt(ib, "C", lc.contract.strike, ex7)
            if (lp and lc and p and c and lp.contract.strike == p.contract.strike and lc.contract.strike == c.contract.strike
                    and lp.contract.lastTradeDateOrContractMonth == lc.contract.lastTradeDateOrContractMonth
                    and lp.contract.lastTradeDateOrContractMonth > ex7):
                lg = [(p, -1), (c, -1), (lp, 1), (lc, 1)]
                debit = 100 * sum(s * (t.bid + t.ask) / 2 for t, s in lg)
                n = int(0.03 * eq // debit) if debit > 0 else 0
                if n:
                    opened("D", lg, n, f"double calendar, debit ${debit:,.0f} each, 3% of equity")
                else:
                    print(f"D: debit ${debit:,.0f} per calendar, none fits 3% of equity.")
            else:
                print("D: no ~30-DTE long at the short strikes.")
        else:
            print("D: no 0.15-delta put and call in one ~7-DTE expiry.")

    # P: weekly 1x2 put ratio, Down regime only, held to its expiry day
    if held.get("P", 0) > 0 and exp_today("P"):
        if close("P", "expires today"):
            st["legs"].pop("P", None)
    if regime is False and new_week and "P" not in st["legs"] and not thin and 0 < eq < math.inf:
        lo, so = near(ib, stk, "P", 0.99 * spot, 7, today), near(ib, stk, "P", 0.96 * spot, 7, today)
        n = int(P_UNITS * eq / (100 * spot))
        if lo and so and lo.contract.lastTradeDateOrContractMonth == so.contract.lastTradeDateOrContractMonth \
                and lo.contract.strike > so.contract.strike and n:
            opened("P", [(lo, 1), (so, -2)], n, f"QQQ below 200d: put ratio 1x2, {P_UNITS} x equity")
        else:
            print("P: no ~7-DTE 1%/4% OTM put pair in one expiry, or no size.")

    # A: bull put spread on held-share days
    a_closed = held.get("A", 0) > 0 and exp_today("A") and spot < st["legs"]["A"]["legs"][0][2] * 1.005 \
        and close("A", "short put near the money at expiry: no assignment")
    if "A" not in st["legs"] and not a_closed and sh >= 100 and not wheel_call and not thin and 0 < eq < math.inf:
        s, lng = W.pick(ib, stk, "P", 0.10, spot, today, PUT_R), W.pick(ib, stk, "P", 0.02, spot, today, PUT_R)
        if s and lng and s.contract.lastTradeDateOrContractMonth == lng.contract.lastTradeDateOrContractMonth \
                and s.contract.strike - lng.contract.strike >= 0.01 * spot:
            ex = s.contract.lastTradeDateOrContractMonth              # re-quoted as D: pick()'s snapshots are cancelled, the short's
            s, lng = opt(ib, "P", s.contract.strike, ex), opt(ib, "P", lng.contract.strike, ex)   # is > 30 s old after the 2nd pick
            n = a_contracts(eq, spot, s.contract.strike, lng.contract.strike) if s and lng else 0
            if not (s and lng):
                print("A: no fresh quote on a leg after re-quoting, no spread.")
            elif n:
                opened("A", [(s, -1), (lng, 1)], n, f"held shares, no call: max loss ${n * 100 * (s.contract.strike - lng.contract.strike):,.0f}")
        else:
            print("A: no 0.10/0.02-delta put pair (same expiry, width >= 1% of spot).")


if __name__ == "__main__":
    main()
