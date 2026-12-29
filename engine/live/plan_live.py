"""Dry-run advisor for the MAIN STRATEGY (engine/techniques.md; reports/goal_round6.md): idle capital to the stack, no leverage,
no shorting, overlays at half size after a prior close with VIX/VIX3M > 1.05. Computes each day's actions and alerts them; it places
NO orders (IBKR read-only, used only for net liquidation and QQQ 1-minute bars).
  open  (before 09:30 ET): backwardation gate (FRED VIXCLS / VXVCLS at the prior close > 1.05 -> overlays x0.5); buyback day trades
        (new 8-K buyback authorization >= 5% of market cap, cap >= $1B, filed since the prior session: market-on-open buy,
        market-on-close sell, 24% of equity split equally); swing trades (pullback10 entries of the 4% rule on volume >= 1.3x and the filtered
        3%-day variant: shares leg 4.3% of equity each, cap 20 open, plus a 30d 0.85/0.20-delta bull call spread from a 4% budget
        (--gross 1.25, needs margin: 5.3% / 32% buyback / 8% bull call / BTC 24-24-48%, stack 100% capped at 125% gross);
        the stack's sleeve 6% each while fewer than 5 are open, halved by the guard; exit +20% limit, else at the close of the
        21st session); BTC sleeve targets (signals manual, techniques.md); the stack takes the rest, at 50% when QQQ 5d realized
        vol > 35% at the prior close
  nb    noise-band QQQ long (weight 0 in the main model, paper only; not scheduled by loop): 40% of equity, band 1 sigma 14 days,
        exit below max(band, VWAP), flat at the close
  loop  open at 09:20, every session
Alerts: printed, appended to engine/live/state/plan.log, and POSTed to $ALERT_WEBHOOK (Slack / Discord / generic) when set.
  deck-stack exec backend -- sh -c 'pip install -q --target /tmp/ib -r engine/live/requirements.txt;
    PYTHONPATH=/app:/app/backend:/tmp/ib python engine/live/plan_live.py open|nb|loop [--equity 100000]'
Needs TWS / IB Gateway on host.docker.internal:7496 (read-only API) unless --equity is given; nb always needs it."""
import argparse
import json
import math
import os
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request
import numpy as np
import pandas as pd
import yfinance as yf
import exchange_calendars as xc

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "backend"))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
from swing_scanner import ST, scan, pit_top, skip_low_vol  # noqa: E402

NY = "America/New_York"
LOG = pathlib.Path(__file__).parent / "state/plan.log"
UA = {"User-Agent": "rotation-research william@webisoft.com"}   # SEC fair access: contact in UA, <10 req/s
QS = ('"new share repurchase program"', '"new stock repurchase program"', '"new share repurchase authorization"',
      '"new stock repurchase authorization"')                    # buyback_authsize.py
AMT = re.compile(r"\$\s?(\d[\d,]*(?:\.\d+)?)\s*(million|billion)", re.I)
CAL = xc.get_calendar("XNYS")


def alert(title, lines):
    txt = f"[{pd.Timestamp.now(tz=NY):%Y-%m-%d %H:%M} ET] {title}\n" + "\n".join(lines)
    print(txt, flush=True)
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a") as f:
        f.write(txt + "\n\n")
    if os.environ.get("ALERT_WEBHOOK"):
        try:
            urllib.request.urlopen(urllib.request.Request(os.environ["ALERT_WEBHOOK"], data=json.dumps({"text": txt, "content": txt[:2000]}).encode(),
                                                          headers={"Content-Type": "application/json"}), timeout=10)
        except Exception as e:
            print("webhook failed:", e, flush=True)


def ib_connect(args):
    try:
        from ib_async import IB
        ib = IB(); ib.connect(args.host, args.port, clientId=args.client, readonly=True, timeout=15)
        return ib
    except Exception as e:
        print("IBKR n/a:", e, flush=True)


def equity(ib, args):
    if args.equity:
        return args.equity
    if ib is None:
        raise SystemExit("no IBKR connection: pass --equity")
    return next(float(v.value) for v in ib.accountSummary() if v.tag == "NetLiquidation")


def daily(tickers, period="2y"):
    """{ticker: OHLCV} of completed sessions only (today's partial row dropped before the close)"""
    px = yf.download(tickers, period=period, auto_adjust=True, progress=False, group_by="ticker", threads=True)
    now = pd.Timestamp.now(tz=NY)
    cut = now.normalize().tz_localize(None) if now.hour < 16 else now.normalize().tz_localize(None) + pd.Timedelta(days=1)
    return {t: px[t].dropna(subset=["Close"]).loc[lambda x: x.index < cut] for t in tickers if t in px.columns.get_level_values(0)}


def get(url):                                                   # asr_initial_delivery.py: retry 5xx
    time.sleep(.12)
    for k in range(6):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
        except Exception as e:
            if k == 5 or getattr(e, "code", 500) < 500: raise
            time.sleep(3 ** k)


def auth(txt):                                                  # buyback_authsize.py: the largest $ amount in a buyback sentence
    v = []
    for s in re.split(r"(?<=[.;])\s+(?=[A-Z])", txt):
        if re.search(r"repurchas|buy ?back", s, re.I) and re.search(r"authoriz|approv|program", s, re.I):
            v += [float(n.replace(",", "")) * (1e9 if u.lower() == "billion" else 1e6) for n, u in AMT.findall(s)]
    return max(v) if v else np.nan


def buybacks(since, today):
    """new buyback 8-Ks filed in [since, today): [(ticker, auth $, mcap $, size)], one per ticker per 90 days"""
    H = []
    for q in QS:
        k = 0
        while True:
            h = json.loads(get("https://efts.sec.gov/LATEST/search-index?" + urllib.parse.urlencode(dict(
                q=q, forms="8-K", dateRange="custom", startdt=str((today - pd.Timedelta(days=95)).date()), enddt=str(today.date()),
                **{"from": k}))))["hits"]
            H += [dict(id=x["_id"], cik=x["_source"]["ciks"][0], name=x["_source"]["display_names"][0], filed=x["_source"]["file_date"],
                       ftype=x["_source"].get("file_type", "")) for x in h["hits"]]
            k += 100
            if k >= min(h["total"]["value"], 10000) or not h["hits"]:
                break
    if not H:
        return []
    H = pd.DataFrame(H).drop_duplicates("id")
    H = H[H.ftype.str.startswith(("8-K", "EX-99"))]
    H["ticker"] = H.name.str.extract(r"\(([A-Z]{1,5})[,)]")[0]
    H = H.dropna(subset=["ticker"]).assign(filed=lambda x: pd.to_datetime(x.filed), adsh=lambda x: x.id.str.split(":").str[0])
    def amount(g):                                              # largest authorization $ over a filing's documents
        a = np.nan
        for x in g.itertuples():
            adsh, fn = x.id.split(":")
            try:
                raw = get(f"https://www.sec.gov/Archives/edgar/data/{int(x.cik)}/{adsh.replace('-', '')}/{fn}").decode("utf-8", "ignore")
                a = np.nanmax([a, auth(re.sub(r"\s+", " ", re.sub(r"&nbsp;|&#160;|&#xa0;", " ", re.sub(r"<[^>]+>", " ", raw))))])
            except Exception as e:
                print("doc skip", x.id, e, flush=True)
        return a

    out = []
    for adsh, g in H[(H.filed >= since) & (H.filed < today)].sort_values("filed").groupby("adsh", sort=False):
        t, d = g.ticker.iloc[0], g.filed.min()
        if t in {o[0] for o in out} or not (a := amount(g)) > 0:
            continue
        old = H[(H.ticker == t) & (H.adsh != adsh) & (H.filed < d) & (H.filed > d - pd.Timedelta(days=90))]
        if any(amount(x) > 0 for _, x in old.groupby("adsh")):  # one event per ticker per 90 days
            continue
        try:
            mc = float(yf.Ticker(t).fast_info["marketCap"] or np.nan)
        except Exception:
            mc = np.nan
        if a > 0 and mc >= 1e9 and .05 <= a / mc < 1:
            out.append((t, a, mc, a / mc))
    return out


def skip_z():
    """(z of the last completed session's QQQ move, skip threshold): z = |log return| / its 60d std, threshold the 2020-23 q80"""
    lr = np.log(daily(["QQQ"], "10y")["QQQ"].Close).diff()
    z = lr.abs() / lr.rolling(60).std()
    return z.iloc[-1], z["2020":"2023"].quantile(.8)


def swing(D, top, q):
    """swing trades from the last 45 sessions: [(ticker, rule, signal day, trigger index j or None, bars)]; top: {year: names}"""
    out = []
    for t in set().union(*top.values()):
        b = D.get(t)
        if b is None or len(b) < 300:
            continue
        C, h, v = b.Close, b.High.values, b.Volume.values
        sig = [r for r in scan(t, C, 45) if r[2].startswith("BUY") and "4% day" in r[2]]
        for r in scan(t, C, 45, day=.03):                       # swing_dump3.py filters
            s = C.index.get_loc(pd.Timestamp(r[0]))
            if (r[2].startswith("BUY") and "% day" in r[2] and r[5] < .04 and v[s] >= 1.3 * v[s - 50:s].mean() and C.iloc[s] > h[s - 1]
                    and q.asof(C.index[s]) < q[:C.index[s]].iloc[-20:].mean()):
                sig.append((r[0], t, r[2].replace("4% day", "3% day"), *r[3:]))
        for d, _, k, *_ in sig:
            if t not in top.get(d.year, top[max(top)]):        # PIT universe of the signal's year
                continue
            s = C.index.get_loc(pd.Timestamp(d)); c = C.values
            j = next((j for j in range(s + 1, min(s + 11, len(c))) if c[j] <= .97 * c[s]), None)
            if skip_low_vol(k, b.Volume, d, None if j is None else C.index[j]):
                continue
            out.append((t, k, s, j, b))
    return out


# overlay weights by max gross exposure (reports/goal_round6.md no margin; reports/goal_margin.md 1.25 = stack 100% + overlays on top):
# shares leg per trade (weight / 20 slots), buyback, bull call budget, BTC sleeve gated, BTC sleeve, capitulation buying
WEIGHTS = {1.0: (.043, .24, .04, .20, .20, .44), 1.25: (.053, .32, .08, .24, .24, .48)}


def vix_ratio(before):
    """(date, VIX / VIX3M) at the last FRED close before `before` (VIXCLS / VXVCLS, the backtest's source), None when FRED fails"""
    try:
        v = [pd.read_csv(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={i}", index_col=0, parse_dates=True,
                         na_values=".").iloc[:, 0] for i in ("VIXCLS", "VXVCLS")]
        r = (v[0] / v[1]).dropna()
        r = r[r.index < before]
        return r.index[-1], float(r.iloc[-1])
    except Exception as e:
        print(f"VIX / VIX3M from FRED failed ({str(e)[:80]})", flush=True)


def do_open(args):
    ib = ib_connect(args)
    try:
        eq = equity(ib, args)
    finally:
        if ib:
            ib.disconnect()
    today = pd.Timestamp.now(tz=NY).normalize().tz_localize(None)
    try:
        P = pit_top()
        top = {y: {t.replace(".", "-") for t in P[y]} - {"QQQ"} for y in (today.year - 1, today.year) if y in P}
    except Exception as e:
        print(f"PIT list n/a ({str(e)[:60]}), ST only", flush=True)
        top = {today.year: set(ST)}
    D = daily(sorted(set().union(*top.values())) + ["QQQ", "^VIX", "^VIX3M"])
    q = D["QQQ"].Close
    last = q.index[-1]
    now = pd.Timestamp.now(tz=NY)
    ref = CAL.next_session(today) if CAL.is_session(today) and now.hour >= 16 else CAL.date_to_session(today, "next")
    vol5 = q.pct_change().iloc[-5:].std() * 252 ** .5
    g = .5 if vol5 > .35 else 1.
    r = (D["^VIX"].Close / D["^VIX3M"].Close).dropna()          # same CBOE closes as FRED, without its one-day lag
    vr = (r.index[-1], float(r.iloc[-1])) if len(r) else vix_ratio(ref)
    m = .5 if vr is None or vr[1] > 1.05 else 1.               # FRED down: half size, the safe side
    sh, bw, bc, b1, b2, b3 = WEIGHTS[args.gross]
    lines = [f"equity ${eq:,.0f}; plan for the {ref.date()} session; prior close {last.date()}; QQQ 5d vol {vol5:.0%}",
             (f"GATE: VIX/VIX3M {vr[1]:.3f} at {vr[0].date()}" if vr else "GATE: VIX/VIX3M n/a (FRED failed)")
             + (": BACKWARDATION, overlays at HALF size" if m < 1 else ": overlays full size")]
    if vr and vr[0] != last:
        lines.append(f"WARNING: FRED VIX/VIX3M ends {vr[0].date()}, not {last.date()}: check the prior close by hand")
    if last != CAL.previous_session(ref):
        lines.insert(0, f"WARNING: daily data ends {last.date()}, expected {CAL.previous_session(ref).date()}: plan is stale, rerun later")

    z, zq = skip_z()
    lines.append(f"NOISE BAND (weight 0 in the main model, paper only) today: "
                 f"{'SKIP (prior-day move z ' + f'{z:.2f} > {zq:.2f})' if z > zq else 'active'}")

    try:
        bb = buybacks(pd.Timestamp(last), today)
    except Exception as e:
        bb = None; lines.append(f"BUYBACK scan FAILED ({str(e)[:80]}): check EDGAR by hand")
    if bb:
        lines.append(f"BUYBACK day trades ({len(bb)}): BUY market-on-open, SELL market-on-close, ${bw * m * eq / len(bb):,.0f} each")
        lines += [f"  {t}: authorization ${a / 1e6:,.0f}M = {sz:.1%} of ${mc / 1e9:,.1f}B cap" for t, a, mc, sz in bb]
    elif bb is not None:
        lines.append("BUYBACK: no qualifying new authorization")

    T = sorted(swing(D, top, q), key=lambda x: (x[4].index[x[3]] if x[3] is not None else pd.Timestamp.max, x[0]))
    buy, hold, sell, watch, slots, legs = [], [], [], [], [], []
    for t, k, s, j, b in T:
        n, o, hi = len(b) - 1, b.Open.values, b.High.values      # n = last completed session
        if j is None:
            if s + 10 > n:
                watch.append(f"  {t} ({k}, {b.index[s].date()}): buy next open if a close <= {.97 * b.Close.iloc[s]:.2f} by "
                             f"{CAL.session_offset(b.index[s], 10).date()}")
            continue
        start, t_in, t_out = j + 1, CAL.next_session(b.index[j]), CAL.session_offset(b.index[j], 21)
        slots = [x for x in slots if x >= t_in]                 # exit session of each open sleeve trade
        legs = [x for x in legs if x >= t_in]                   # same for the shares leg, cap 20
        sleeve, leg = len(slots) < 5, len(legs) < 20
        if j == n:
            if sleeve:
                slots.append(t_out)
            if leg:
                legs.append(t_out)
            buy.append(f"  {t} ({k}, {b.index[s].date()}): BUY at open "
                       + (f"${sh * m * eq:,.0f} shares leg + bull call spread (30d, 0.85/0.20 delta, to expiry)" if leg else "(shares leg full)")
                       + (f" + ${.06 * g * eq:,.0f} stack sleeve" if sleeve else " (stack sleeve full)")
                       + f"; then limit sell at +20% of the fill, time exit at the close of {t_out.date()}")
            continue
        e = o[start]
        hit = np.flatnonzero(hi[start:j + 22] >= 1.2 * e)
        x = start + hit[0] if hit.size else j + 21
        if sleeve:
            slots.append(b.index[x] if x <= n else t_out)
        if leg:
            legs.append(b.index[x] if x <= n else t_out)
        if x <= n:                                              # closed: target hit, or time exit passed
            continue
        line = f"  {t} (in {b.index[start].date()} at {e:.2f}, last {b.Close.iloc[-1]:.2f}, target {1.2 * e:.2f}{', sleeve' if sleeve else ''})"
        (sell if x == n + 1 else hold).append(line + (": SELL market-on-close today (21st session)" if x == n + 1 else ""))
    lines += ["SWING buys:"] + (buy or ["  none"]) + ["SWING exits today:"] + (sell or ["  none"])
    lines += ["SWING open (keep the +20% limit sells working):"] + (hold or ["  none"]) + ["SWING watching:"] + (watch or ["  none"])
    nleg = sum(x >= ref for x in legs)
    u = m * (sh * nleg + bc + (bw if bb else 0))
    i = next(i for i, l in enumerate(lines) if l.startswith("GATE")) + 1
    lines.insert(i + lines[i].startswith("WARNING: FRED"),                         # right below the gate lines
        f"OVERLAYS today: shares leg {nleg} open x {sh * m:.2%}, bull call budget {bc * m:.0%}"
        + (f", buyback {bw * m:.0%}" if bb else "") + f" = {u:.0%}; BTC targets x position (signals manual, techniques.md): "
        f"sleeve gated {b1 * m:.0%}, sleeve {b2 * m:.0%}, capitulation buying {b3 * m:.0%}\n"
        f"STACK: wheel, held-shares put spread, weekly double calendar (15:30), 2%/8% put spread on "
        + (f"(1 - {u:.0%} - BTC held) at {g:.0%} size" if args.gross == 1 else
           f"min(100%, {args.gross:.0%} - {u:.0%} - BTC held) at {g:.0%} size, MARGIN: borrows what exceeds equity")
        + ("  (GUARD ON: half size, rest in bills)" if g < 1 else "")
        + f"; overlays above {args.gross:.0%} of equity are cut pro rata")
    alert("PLAN open (dry run, no orders placed)", lines)


def nb_state(B, now):
    """noise_band_perfect.run (freq 60, exit 'paper', long only) replayed on today's completed 1m bars B (NY index, open /
    close / volume / average): (position, actions, closes, band, VWAP), or None before today's first bar"""
    B = B[B.index + pd.Timedelta(minutes=1) <= now].between_time("09:30", "15:59")   # completed bars only
    m = B.index.hour * 60 + B.index.minute - 570
    C = pd.DataFrame({"d": B.index.date, "m": m, "x": B.close.values}).pivot(index="d", columns="m", values="x").ffill(axis=1)
    if C.index[-1] != now.date():
        return None
    O = pd.Series(B.open.values, B.index).groupby(B.index.date).first()
    H = C.iloc[:-1][C.iloc[:-1].notna().sum(axis=1) == 390].iloc[-14:]
    sig = H.div(O[H.index], axis=0).sub(1).abs().mean().values
    td = B[B.index.date == now.date()]
    mm = range(m[-1] + 1)                                       # by minute of the day: a missing bar keeps the prior one
    vw = ((td.average * td.volume).cumsum() / td.volume.cumsum()).set_axis(m[-len(td):]).reindex(mm).ffill().values
    c = C.iloc[-1].reindex(mm).values
    ub = (1 + sig[:len(c)]) * max(O.iloc[-1], C.iloc[-2].dropna().iloc[-1])   # prior close (half days too)
    pos, acts = 0, []
    for k in range(29, min(360, len(c)), 60):
        at = f"{(pd.Timestamp('09:31') + pd.Timedelta(minutes=k)):%H:%M}"
        ex, en = pos and c[k] < max(ub[k], vw[k]), c[k] > ub[k]   # run(): exit, then re-enter at the same check
        if ex and en:
            acts.append(f"{at} HOLD (close {c[k]:.2f} < VWAP {vw[k]:.2f} but > band {ub[k]:.2f}: exit and re-entry net out)")
        elif ex:
            pos = 0; acts.append(f"{at} SELL (close {c[k]:.2f} < max(band {ub[k]:.2f}, VWAP {vw[k]:.2f}))")
        elif not pos and en:
            pos = 1; acts.append(f"{at} BUY (close {c[k]:.2f} > band {ub[k]:.2f})")
    return pos, acts, c, ub, vw


def do_nb(args):
    ib = ib_connect(args)
    if ib is None:
        raise SystemExit("noise band needs IBKR 1-minute bars")
    from ib_async import Stock, util
    from engine import data
    now = pd.Timestamp.now(tz=NY)
    try:
        eq = equity(ib, args)
        qqq = Stock("QQQ", "SMART", "USD"); ib.qualifyContracts(qqq)

        def ib1m(day):                                          # noise_band_paper.py: same request, same cache
            def build():
                ib.sleep(1)                                     # IBKR pacing
                df = util.df(ib.reqHistoricalData(qqq, f"{day:%Y%m%d} 16:00:00 US/Eastern", "1 D", "1 min", "TRADES", True, formatDate=2))
                df = None if df is None else df.to_pandas()
                if df is None:
                    return pd.DataFrame(columns=["open", "high", "low", "close", "volume", "average"])
                return df.set_index(pd.to_datetime(df.date, utc=True).dt.tz_convert(NY))[["open", "high", "low", "close", "volume", "average"]]
            return data._cached(f"ib1m/QQQ/TRADES/{day:%Y-%m-%d}", build, final=day.date() < now.date() or now.hour >= 17)

        days = CAL.sessions_in_range(now.normalize().tz_localize(None) - pd.Timedelta(days=35), now.normalize().tz_localize(None))
        B = pd.concat([ib1m(d) for d in days]).astype(float)
    finally:
        ib.disconnect()
    st = nb_state(B, now)
    if st is None:
        return alert("PLAN noise band", ["no bars today yet"])
    pos, acts, c, ub, vw = st
    z, zq = skip_z()
    if z > zq:
        return alert("PLAN noise band (dry run)", [f"SKIP today: prior-day QQQ move z {z:.2f} > {zq:.2f}; stay flat"])
    k = len(c) - 1
    head = (f"NOW: {'LONG' if pos else 'FLAT'} QQQ {math.floor(.4 * eq / c[-1]) if pos else 0} shares (40% of ${eq:,.0f}); "
            f"last {c[-1]:.2f}, band {ub[k]:.2f}, VWAP {vw[k]:.2f}" + ("; exit market-on-close if still long after 15:00" if pos else ""))
    alert("PLAN noise band (dry run)", [head] + (acts or ["no signal yet today"]))


def loop(args):
    while True:
        now = pd.Timestamp.now(tz=NY)
        day = now.normalize().tz_localize(None)
        if not CAL.is_session(day):
            day = CAL.date_to_session(day, "next")
        sched = [("open", day + pd.Timedelta(hours=9, minutes=20))]
        todo = [(m, t.tz_localize(NY)) for m, t in sched if now < t.tz_localize(NY) < CAL.session_close(day)]
        if not todo:
            time.sleep((day + pd.Timedelta(days=1) - now.tz_localize(None)).total_seconds() + 60); continue
        m, t = todo[0]
        time.sleep(max(0, (t - pd.Timestamp.now(tz=NY)).total_seconds()))
        try:
            (do_open if m == "open" else do_nb)(args)
        except (Exception, SystemExit) as e:
            alert(f"PLAN {m} failed", [repr(e)[:300]])


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("open", "nb", "loop"))
    ap.add_argument("--gross", type=float, default=1.0, choices=sorted(WEIGHTS),
                    help="max gross exposure: 1.0 = main model, no margin; 1.25 = stack 100%% + overlays on top (needs margin)")
    ap.add_argument("--equity", type=float, help="account equity; default IBKR net liquidation")
    ap.add_argument("--host", default="host.docker.internal")
    ap.add_argument("--port", type=int, default=7496)
    ap.add_argument("--client", type=int, default=78)
    a = ap.parse_args()
    {"open": do_open, "nb": do_nb, "loop": loop}[a.mode](a)
