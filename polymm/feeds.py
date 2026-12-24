"""Live feeds: Polymarket up/down market discovery, CLOB market websocket, Binance bookTicker.

Every event is a tuple (t_ms, src, payload) with t_ms = local receive time:
  ("mk", meta)  new market: slug, asset, dur, start, end, up, down (token ids)
  ("pm", msg)   raw Polymarket market-channel message (book / price_change / last_trade_price / ...)
  ("bn", [sym, bid, ask])  Binance best bid/ask, only when it changes
  ("res", {"slug", "up_won"})  official resolution, read from gamma after the window closes
"""
import asyncio
import json
import time
import urllib.request

from ws import WS

GAMMA = "https://gamma-api.polymarket.com/events?slug="
PM_WS = "wss://ws-subscriptions-clob.polymarket.com/ws/market"
BN_WS = "wss://stream.binance.com:9443/stream?streams="
ASSETS = {"btc": "btcusdt", "eth": "ethusdt", "sol": "solusdt", "xrp": "xrpusdt"}
DURS = {"5m": 300, "15m": 900}  # shortcut: hourly markets use a different slug scheme, not covered


def now_ms():
    return int(time.time() * 1000)


def _get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "polymm"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)


def fetch_market(asset, dur, start):
    """Meta for one window, or None if gamma does not list it (yet)."""
    slug = f"{asset}-updown-{dur}-{start}"
    ev = _get(GAMMA + slug)
    if not ev:
        return None
    m = ev[0]["markets"][0]
    up, down = json.loads(m["clobTokenIds"])
    if json.loads(m["outcomes"])[0] != "Up":
        up, down = down, up
    return {"slug": slug, "asset": asset, "dur": dur, "start": start, "end": start + DURS[dur],
            "up": up, "down": down, "tick": float(m.get("orderPriceMinTickSize") or 0.01),
            "min_size": float(m.get("orderMinSize") or 5)}


def fetch_resolution(slug):
    """True if Up won, False if Down won, None while unresolved."""
    ev = _get(GAMMA + slug)
    if not ev:
        return None
    m = ev[0]["markets"][0]
    prices = [float(p) for p in json.loads(m.get("outcomePrices") or "[]")]
    if not m.get("closed") or sorted(prices) != [0.0, 1.0]:
        return None
    return (prices[0] == 1.0) == (json.loads(m["outcomes"])[0] == "Up")


async def _pm_conn(ids, q, stop):
    w = await WS.connect(PM_WS)
    await w.send(json.dumps({"assets_ids": ids, "type": "market"}))

    async def ping():  # the market channel drops idle clients
        while not stop.is_set():
            await asyncio.sleep(10)
            await w.send("PING")

    p = asyncio.create_task(ping())
    try:
        while not stop.is_set():
            m = await asyncio.wait_for(w.recv(), 60)
            if m[:1] in "[{":
                t = now_ms()
                for it in (json.loads(m) if m[0] == "[" else [json.loads(m)]):
                    await q.put((t, "pm", it))
    finally:
        p.cancel()
        w.close()


async def _bn(q, stop):
    url = BN_WS + "/".join(f"{s}@bookTicker" for s in ASSETS.values())
    while not stop.is_set():
        try:
            w = await WS.connect(url)
            last = {}
            while not stop.is_set():
                d = json.loads(await asyncio.wait_for(w.recv(), 30))["data"]
                v = (d["b"], d["a"])
                if last.get(d["s"]) != v:
                    last[d["s"]] = v
                    await q.put((now_ms(), "bn", [d["s"].lower(), float(v[0]), float(v[1])]))
        except (OSError, ConnectionError, asyncio.TimeoutError, asyncio.IncompleteReadError) as e:
            print("binance reconnect:", e, flush=True)
            await asyncio.sleep(2)


async def _markets(q, stop, assets, durs):
    """Discovers current + next windows every 15 s; restarts the PM socket when the token set changes."""
    known, pending, conn, conn_stop = {}, set(), None, None
    while not stop.is_set():
        t = int(time.time())
        for a in assets:
            for d in durs:
                for start in (t // DURS[d] * DURS[d], t // DURS[d] * DURS[d] + DURS[d]):
                    slug = f"{a}-updown-{d}-{start}"
                    if slug in known:
                        continue
                    try:
                        m = await asyncio.to_thread(fetch_market, a, d, start)
                    except OSError as e:
                        print("gamma:", slug, e, flush=True)
                        continue
                    if m:
                        known[slug] = m
                        await q.put((now_ms(), "mk", m))
        for slug, m in list(known.items()):  # resolutions, then forget old windows
            if m["end"] < t - 30 and slug not in pending:
                try:
                    r = await asyncio.to_thread(fetch_resolution, slug)
                except OSError:
                    r = None
                if r is not None:
                    pending.add(slug)
                    await q.put((now_ms(), "res", {"slug": slug, "up_won": r}))
            if m["end"] < t - 3600:
                known.pop(slug)
                pending.discard(slug)
        ids = sorted(i for m in known.values() if m["end"] > t for i in (m["up"], m["down"]))
        if conn is None or conn.done() or ids != conn.ids:
            new_stop = asyncio.Event()
            new = asyncio.create_task(_pm_loop(ids, q, new_stop))
            new.ids = ids
            await asyncio.sleep(1)  # overlap so the switch drops no messages
            if conn_stop:
                conn_stop.set()
            conn, conn_stop = new, new_stop
        await asyncio.sleep(15)
    if conn_stop:
        conn_stop.set()


async def _pm_loop(ids, q, stop):
    while not stop.is_set():
        try:
            await _pm_conn(ids, q, stop)
        except (OSError, ConnectionError, asyncio.TimeoutError, asyncio.IncompleteReadError) as e:
            print("polymarket reconnect:", e, flush=True)
            await asyncio.sleep(2)


def start(q, stop, assets=tuple(ASSETS), durs=tuple(DURS)):
    """Starts all feeds writing into asyncio.Queue q; returns the tasks."""
    return [asyncio.create_task(_bn(q, stop)), asyncio.create_task(_markets(q, stop, assets, durs))]
