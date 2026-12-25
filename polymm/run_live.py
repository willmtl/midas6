"""Runs the engine on live feeds. Default: paper fills (same queue model as the backtest).

    python3 run_live.py [--assets btc] [--half_spread 0.02 ...]           paper
    python3 run_live.py --live --max_loss 50 [...]                        real orders (see README first)

Paper writes fills and settled windows to paper/fills.jsonl and paper/windows.jsonl.
--live needs POLYMM_PK (wallet private key) and POLYMM_FUNDER (proxy wallet address) in the environment
and the py-clob-client package (security-scan it before installing). UNTESTED against the real exchange.
"""
import argparse
import asyncio
import json
import os
import queue
import threading
import time

import feeds
from backtest import add_param_flags, params_from
from mm import Engine, Order, SimExchange

HERE = os.path.dirname(os.path.abspath(__file__))


class LiveExchange:
    """Same interface as SimExchange; sends real GTC limit orders from a worker thread and polls fills.
    A SELL of Up with no Up held is sent as a BUY of Down at 1 - price (same exposure, no short sale)."""

    def __init__(self, eng):
        from py_clob_client.client import ClobClient
        from py_clob_client.clob_types import OrderArgs, OrderType
        self.OrderArgs, self.GTC = OrderArgs, OrderType.GTC
        self.c = ClobClient("https://clob.polymarket.com", key=os.environ["POLYMM_PK"], chain_id=137,
                            signature_type=1, funder=os.environ["POLYMM_FUNDER"])
        self.c.set_api_creds(self.c.create_or_derive_api_creds())
        self.eng, self.orders, self.cmds, self.fills_q = eng, {}, queue.Queue(), queue.Queue()
        self.ids = {}  # id(Order) -> (exchange order id, token, matched so far)
        threading.Thread(target=self._worker, daemon=True).start()
        threading.Thread(target=self._poll, daemon=True).start()

    def send(self, up, side, px, size, t):
        lst = self.orders.setdefault((up, side), [])
        for o in lst:
            self.cmds.put(("cancel", o))
        lst.clear()
        if px is not None and size > 0:
            o = Order(side, px, size, t, ahead=0.0, ahead0=0.0)
            lst.append(o)
            self.cmds.put(("place", (up, o)))

    def resting(self, up, side):
        lst = self.orders.get((up, side))
        return lst[-1] if lst else None

    def tick(self, up, book, t):
        pass

    def on_level(self, up, side, px, size):
        pass

    def on_trade(self, up, px, size, taker_side, t):
        return []  # real fills come from _poll

    def _worker(self):
        while True:
            cmd, arg = self.cmds.get()
            try:
                if cmd == "cancel" and id(arg) in self.ids:
                    self.c.cancel(order_id=self.ids[id(arg)][0])
                elif cmd == "place":
                    up, o = arg
                    m = self.eng.mk[up]
                    token, side, px = up, o.side, o.px
                    if side == "SELL" and m.inv < o.size:
                        token, side, px = m.meta["down"], "BUY", round(1 - px, 6)
                    r = self.c.post_order(self.c.create_order(self.OrderArgs(
                        price=px, size=o.size, side=side, token_id=token)), self.GTC)
                    self.ids[id(o)] = [r["orderID"], up, 0.0, o]
            except Exception as e:  # one rejected order must not stop the loop
                print("order error:", cmd, e, flush=True)

    def _poll(self):
        while True:
            time.sleep(1)
            for key, rec in list(self.ids.items()):
                try:
                    r = self.c.get_order(rec[0])
                except Exception as e:
                    print("poll error:", e, flush=True)
                    continue
                matched = float(r.get("size_matched") or 0)
                if matched > rec[2]:
                    self.fills_q.put((rec[1], rec[3], matched - rec[2]))
                    rec[2] = matched
                if r.get("status") not in ("LIVE", "live"):
                    self.ids.pop(key, None)

    def cancel_all(self):
        self.c.cancel_all()


def mtm(eng):
    """Realised + open PnL, open inventory marked at the Up mid."""
    return sum(w["pnl"] for w in eng.windows) + sum(
        m.cash + m.inv * (m.book.mid() or 0.5) for m in eng.mk.values() if not m.settled)


async def main(a):
    prm = params_from(a)
    eng = Engine(prm, None)
    eng.x = LiveExchange(eng) if a.live else SimExchange(prm.lat_ms)
    os.makedirs(os.path.join(HERE, "paper"), exist_ok=True)
    fl_f = open(os.path.join(HERE, "paper", "fills.jsonl"), "a")
    w_f = open(os.path.join(HERE, "paper", "windows.jsonl"), "a")
    q, stop = asyncio.Queue(), asyncio.Event()
    feeds.start(q, stop, a.assets.split(","), a.durs.split(","))
    nf, nw, last = 0, 0, time.time()
    try:
        while True:
            t, src, p = await q.get()
            eng.on(t, src, p)
            if a.live:
                while not eng.x.fills_q.empty():
                    up, o, f = eng.x.fills_q.get()
                    eng._fill(eng.mk[up], o, f, t)
            for f in eng.fills[nf:]:
                fl_f.write(json.dumps(f) + "\n")
            for w in eng.windows[nw:]:
                w_f.write(json.dumps(w) + "\n")
            nf, nw = len(eng.fills), len(eng.windows)
            if time.time() - last > 60:
                last = time.time()
                fl_f.flush(), w_f.flush()
                pnl = mtm(eng)
                print(time.strftime("%H:%M:%S"), f"fills {nf} windows {nw} pnl {pnl:+.2f}", flush=True)
                if pnl < -a.max_loss:  # kill switch
                    print("max loss hit, stopping", flush=True)
                    break
    finally:
        if a.live:
            eng.x.cancel_all()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", default=",".join(feeds.ASSETS))
    ap.add_argument("--durs", default=",".join(feeds.DURS))
    ap.add_argument("--live", action="store_true")
    ap.add_argument("--max_loss", type=float, default=50.0)
    add_param_flags(ap)
    asyncio.run(main(ap.parse_args()))
