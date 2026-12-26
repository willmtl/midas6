"""Market-making core shared by backtest, paper and live: order book, fair value, quoter, queue-aware
simulated exchange, and the event-driven engine. All prices are in Up-token terms (0..1)."""
import math
from collections import deque
from dataclasses import dataclass, field


@dataclass
class Params:
    half_spread: float = 0.02     # quote fv -/+ this (probability units)
    skew: float = 0.03            # reservation price shift at max inventory (Avellaneda-Stoikov style)
    size: float = 50.0            # shares per side at zero inventory
    max_inv: float = 500.0        # |Up shares| cap; size on the side that adds risk shrinks to 0 there
    requote_ticks: int = 2        # keep the resting order (and its queue place) unless price moved this much
    step_ahead_queue: float = 0   # >0: if more than this many shares wait at our price, improve one tick
    min_edge: float = 0.005       # never quote closer than this to fair value
    stop_before_end_s: float = 10.0  # pull quotes this long before the window ends
    lat_ms: int = 150             # order/cancel takes effect this long after we send it
    bn_lead_ms: int = 0           # backtest only: deliver Binance this much earlier (a faster feed)
    vol_halflife_s: float = 300.0
    rebate_per_share: float = 0.0  # maker rebate; Polymarket pays it from taker fees, unknown in advance
    pull_bps: float = 0.0         # >0: cancel all quotes on an asset when its pull_src mid moves this much within pull_ms
    pull_ms: int = 1000           # move window, and how long quotes stay pulled after a jump
    pull_src: str = "bn"          # "bn" spot or "bf" perpetuals (recorded from 2026-12-25)
    take_edge: float = 0.0        # >0: taker mode, no quotes: hit the book when it is this far past fair value after the fee
    take_size: float = 50.0       # shares per take
    take_delay_ms: int = 50       # Polymarket's taker delay on 5m/15m crypto, added to lat_ms
    take_fee: float = 0.05        # Polymarket fee rate: $/share = take_fee * p * (1 - p) (docs.polymarket.com/trading/fees, BTC 5m/15m)
    take_cool_ms: int = 1000      # one take per market per this long: the recorded book never shows our own fills
    take_and_quote: int = 0       # 1: keep quoting in taker mode too (what wallet 0x9efda3d6 does)
    take_last_s: float = 0.0      # >0: take only this close to the window end
    oracle_s: float = 0.0         # backtest only: fair value = official outcome in the last this many seconds (upper bound for reading Chainlink)


def phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


class Book:
    def __init__(self):
        self.bids, self.asks = {}, {}

    def snapshot(self, bids, asks):
        self.bids = {p: s for p, s in bids if s > 0}
        self.asks = {p: s for p, s in asks if s > 0}

    def update(self, levels):
        for p, s, side in levels:
            d = self.bids if side == "BUY" else self.asks
            if s > 0:
                d[p] = s
            else:
                d.pop(p, None)

    def best_bid(self):
        return max(self.bids, default=None)

    def best_ask(self):
        return min(self.asks, default=None)

    def mid(self):
        b, a = self.best_bid(), self.best_ask()
        return (a + b) / 2 if a is not None and b is not None else None


class Spot:
    """Binance mid per asset: 1 Hz samples for the TWAPs and an EWMA variance per second."""

    def __init__(self, halflife_s):
        self.lam = 0.5 ** (1 / halflife_s)
        self.samples = deque()  # (sec, mid), last 15 min
        self.var = None
        self.mid = None

    def update(self, t_ms, mid):
        self.mid = mid
        sec = t_ms // 1000
        if self.samples and self.samples[-1][0] == sec:
            return
        if self.samples:
            s0, m0 = self.samples[-1]
            r2 = math.log(mid / m0) ** 2 / (sec - s0)
            self.var = r2 if self.var is None else self.lam ** (sec - s0) * self.var + (1 - self.lam ** (sec - s0)) * r2
        self.samples.append((sec, mid))
        while self.samples[0][0] < sec - 960:
            self.samples.popleft()

    def twap(self, start_s, end_s):
        """Time-weighted mean over [start_s, end_s), carrying each sample forward; None if no data."""
        tot, last, prev = 0.0, None, start_s
        for s, m in self.samples:
            if s >= end_s:
                break
            if s <= start_s:
                last = m
                continue
            if last is not None:
                tot += last * (s - prev)
            prev, last = s, m
        if last is None:
            return None
        tot += last * (end_s - prev)
        return tot / (end_s - start_s) if self.samples[0][0] <= start_s else None


def fair_up(spot, start, end, now_s):
    """P(Up). Resolution: 60 s TWAP at the end >= 60 s TWAP at the start (Chainlink; Binance stands in).
    shortcut: assumes the start TWAP covers [start-60, start); check against recorded resolutions."""
    if spot.var is None or spot.mid is None:
        return None
    k = spot.twap(start - 60, start)
    if k is None:
        return None
    tau, s, var = end - now_s, spot.mid, spot.var
    if tau >= 60:
        mean, v = s, var * (tau - 60 + 20)  # Brownian average over 60 s has variance 60/3
    elif tau > 0:
        w = tau / 60
        mean, v = (1 - w) * spot.twap(end - 60, now_s) + w * s, var * tau / 3 * w * w
    else:
        return 1.0 if spot.twap(end - 60, end) >= k else 0.0
    return phi((mean - k) / (s * math.sqrt(v))) if v > 0 else float(mean >= k)


def quotes(prm, fv, inv, book, tick, cur):
    """Target {"BUY": (px, size), "SELL": (px, size)}; keeps the current order where it is still good."""
    r = fv - prm.skew * inv / prm.max_inv
    out = {}
    for side, sign in (("BUY", -1), ("SELL", 1)):
        px = r + sign * prm.half_spread
        px = math.floor(px / tick + 1e-9) * tick if side == "BUY" else math.ceil(px / tick - 1e-9) * tick
        px = min(px, fv - prm.min_edge) if side == "BUY" else max(px, fv + prm.min_edge)
        lvl = book.bids if side == "BUY" else book.asks
        if prm.step_ahead_queue and lvl.get(round(px, 6), 0) > prm.step_ahead_queue:
            better = px - sign * tick
            if (side == "BUY" and better <= fv - prm.min_edge) or (side == "SELL" and better >= fv + prm.min_edge):
                px = better
        opp = book.best_ask() if side == "BUY" else book.best_bid()
        if opp is not None and (px >= opp if side == "BUY" else px <= opp):  # post-only: never cross
            px = opp + sign * tick
        size = prm.size * (1 - inv / prm.max_inv if side == "BUY" else 1 + inv / prm.max_inv)
        px = round(min(max(px, tick), 1 - tick), 6)
        old = cur.get(side)
        if old and abs(old[0] - px) < prm.requote_ticks * tick - 1e-9 and (
                (side == "BUY" and old[0] <= fv - prm.min_edge) or (side == "SELL" and old[0] >= fv + prm.min_edge)):
            px = old[0]  # keep the queue place
        out[side] = (px, max(0.0, min(size, 2 * prm.size)))
    return out


@dataclass
class Order:
    side: str
    px: float
    size: float
    live_t: int         # exchange accepts it at this time
    ahead: float = None  # shares queued before us at px, set when live
    ahead0: float = None
    dead_t: int = 1 << 62  # cancel lands at this time


class SimExchange:
    """Paper fills with a FIFO queue: we join behind everything resting at our price, move up only as
    trades consume the level, and cancels are assumed to come from behind us (conservative).
    Our own orders do not change other traders' behaviour (no market impact)."""

    def __init__(self, lat_ms):
        self.lat = lat_ms
        self.orders = {}   # (up, side) -> [Order]; old orders stay live until the replacement lands
        self.fills = []

    def send(self, up, side, px, size, t):
        lst = self.orders.setdefault((up, side), [])
        if px is None or size <= 0:
            for o in lst:
                o.dead_t = min(o.dead_t, t + self.lat)
            return
        if lst and lst[-1].px == px and abs(lst[-1].size - size) < 1e-9:
            return
        for o in lst:
            o.dead_t = min(o.dead_t, t + self.lat)
        lst.append(Order(side, px, size, t + self.lat))

    def resting(self, up, side):
        lst = self.orders.get((up, side)) or []
        return lst[-1] if lst and lst[-1].dead_t == 1 << 62 else None

    def tick(self, up, book, t):
        """Activate orders whose latency has passed; drop dead ones."""
        for side in ("BUY", "SELL"):
            lst = self.orders.get((up, side)) or []
            lst[:] = [o for o in lst if o.dead_t > t and o.size > 1e-9]
            for o in lst:
                if o.ahead is None and o.live_t <= t:
                    o.ahead = o.ahead0 = (book.bids if side == "BUY" else book.asks).get(o.px, 0.0)

    def on_level(self, up, side, px, size):
        for o in self.orders.get((up, side)) or []:
            if o.ahead is not None and o.px == px:
                o.ahead = min(o.ahead, size)

    def on_trade(self, up, px, size, taker_side, t):
        """Returns [(Order, filled)] for our orders this trade reached."""
        side = "BUY" if taker_side == "SELL" else "SELL"  # the resting side that got hit
        out = []
        for o in self.orders.get((up, side)) or []:
            if o.ahead is None or o.live_t > t or o.dead_t <= t:
                continue
            better = px < o.px if side == "BUY" else px > o.px  # trade went through our price: we were first
            if better:
                f = min(o.size, size)
            elif px == o.px:
                f = min(o.size, max(0.0, size - o.ahead))
                o.ahead = max(0.0, o.ahead - size)
            else:
                continue
            if f > 0:
                o.size -= f
                size -= f
                out.append((o, f))
        return out


@dataclass
class Market:
    meta: dict
    book: Book = field(default_factory=Book)
    inv: float = 0.0
    cash: float = 0.0
    last_q: int = 0
    mids: dict = field(default_factory=dict)  # sec -> Up mid, for markouts
    settled: bool = False
    take: tuple = None  # pending taker order: (side, limit px, size, lands at t)
    last_take: int = -(1 << 62)


class Engine:
    """Feeds events (t_ms, src, payload) in time order; quotes every market; settles at resolution."""

    def __init__(self, prm, exch):
        self.prm, self.x = prm, exch
        self.mk, self.spot, self.fills, self.windows = {}, {}, [], []
        self.ref, self.pull = {}, {}  # asset -> (t, mid) at window start; asset -> pulled until t
        self.oracle = {}  # slug -> up_won, filled by the backtest when oracle_s is set

    def on(self, t, src, p):
        if src == self.prm.pull_src and self.prm.pull_bps:
            self._jump(t, p[0][:-4], (p[1] + p[2]) / 2)
        if src == "mk":
            if p["up"] not in self.mk:
                self.mk[p["up"]] = Market(p)
        elif src == "bn":
            sym, b, a = p
            self.spot.setdefault(sym[:-4], Spot(self.prm.vol_halflife_s)).update(t, (a + b) / 2)
            for m in self.mk.values():
                if m.meta["asset"] == sym[:-4]:
                    self._quote(m, t)
        elif src in ("bk", "pc", "tr") and p[0] in self.mk:
            m = self.mk[p[0]]
            if src == "bk":
                m.book.snapshot(p[1], p[2])
                for side, lv in (("BUY", m.book.bids), ("SELL", m.book.asks)):
                    for o in self.x.orders.get((p[0], side)) or []:
                        if o.ahead is not None:
                            o.ahead = min(o.ahead, lv.get(o.px, 0.0))
            elif src == "pc":
                m.book.update(p[1])
                for px, size, side in p[1]:
                    self.x.on_level(p[0], side, px, size)
            else:
                for o, f in self.x.on_trade(p[0], p[1], p[2], p[3], t):
                    self._fill(m, o, f, t)
            mid = m.book.mid()
            if mid is not None:
                m.mids[t // 1000] = mid
            self._quote(m, t)
        elif src == "res":
            for m in self.mk.values():
                if m.meta["slug"] == p["slug"]:
                    self._settle(m, 1.0 if p["up_won"] else 0.0, "official")

    def _jump(self, t, asset, mid):
        """shortcut: move measured from the start of a tumbling pull_ms window, not a sliding one."""
        ref = self.ref.get(asset)
        if ref is None or t - ref[0] > self.prm.pull_ms:
            self.ref[asset] = ref = (t, mid)
        if abs(mid / ref[1] - 1) * 1e4 < self.prm.pull_bps:
            return
        self.ref[asset], self.pull[asset] = (t, mid), t + self.prm.pull_ms
        for m in self.mk.values():
            if m.meta["asset"] == asset and not m.settled:
                for side in ("BUY", "SELL"):
                    if self.x.resting(m.meta["up"], side):
                        self.x.send(m.meta["up"], side, None, 0, t)

    def _fill(self, m, o, f, t):
        sgn = 1 if o.side == "BUY" else -1
        m.inv += sgn * f
        m.cash += -sgn * o.px * f + self.prm.rebate_per_share * f
        s = self.spot.get(m.meta["asset"])
        fv = fair_up(s, m.meta["start"], m.meta["end"], t / 1000) if s else None
        self.fills.append({"t": t, "slug": m.meta["slug"], "up": m.meta["up"], "side": o.side, "px": o.px,
                           "size": f, "ahead0": o.ahead0, "tau": m.meta["end"] - t / 1000, "fv": fv,
                           "inv": m.inv})

    def _quote(self, m, t):
        self.x.tick(m.meta["up"], m.book, t)
        if m.take and t >= m.take[3]:
            self._exec(m, t)
        if t - m.last_q < 50 or m.settled:  # throttle: at most 20 quote decisions per second per market
            return
        m.last_q = t
        now, meta, up = t / 1000, m.meta, m.meta["up"]
        s = self.spot.get(meta["asset"])
        fv = fair_up(s, meta["start"], meta["end"], now) if s and now >= meta["start"] else None
        if fv is not None and meta["end"] - now < self.prm.oracle_s and meta["slug"] in self.oracle:
            fv = float(self.oracle[meta["slug"]])
        pulled = t < self.pull.get(meta["asset"], 0)
        if fv is None or now > meta["end"] - self.prm.stop_before_end_s or (pulled and not self.prm.take_edge):
            for side in ("BUY", "SELL"):
                if self.x.resting(up, side):
                    self.x.send(up, side, None, 0, t)
            return
        if self.prm.take_edge:  # with pull_bps set, a jump is the signal to take, not to stand aside
            if (self.prm.pull_bps and not pulled) or (self.prm.take_last_s and meta["end"] - now > self.prm.take_last_s):
                return
            self._take(m, t, fv)
            if not self.prm.take_and_quote:
                return
        cur = {sd: (o.px, o.size) for sd in ("BUY", "SELL") if (o := self.x.resting(up, sd))}
        for side, (px, size) in quotes(self.prm, fv, m.inv, m.book, meta["tick"], cur).items():
            if size < meta["min_size"]:
                px, size = None, 0
            old = cur.get(side)
            if old and px == old[0] and old[1] >= meta["min_size"]:
                continue  # a partly filled order keeps its queue place
            if (px, size) != (old or (None, 0)):
                self.x.send(up, side, px, size, t)

    def _take(self, m, t, fv):
        """Sends a fill-and-kill order at the stale price; it lands lat_ms + take_delay_ms later."""
        prm = self.prm
        if m.take or t - m.last_take < prm.take_cool_ms:
            return
        fee = lambda p: prm.take_fee * p * (1 - p)
        a, b, lands = m.book.best_ask(), m.book.best_bid(), t + prm.lat_ms + prm.take_delay_ms
        if a is not None and fv - a - fee(a) >= prm.take_edge and m.inv < prm.max_inv:
            m.take = ("BUY", a, min(prm.take_size, prm.max_inv - m.inv), lands)
        elif b is not None and b - fv - fee(b) >= prm.take_edge and m.inv > -prm.max_inv:
            m.take = ("SELL", b, min(prm.take_size, prm.max_inv + m.inv), lands)

    def _exec(self, m, t):
        """Fills against the book as it is when the order lands, up to the limit price; the rest is killed."""
        side, px, size, _ = m.take
        m.take, m.last_take = None, t
        lv = m.book.asks if side == "BUY" else m.book.bids
        got = cost = 0.0
        for p in sorted(lv, reverse=side == "SELL"):
            if got >= size or (p > px if side == "BUY" else p < px):
                break
            f = min(size - got, lv[p])
            got, cost = got + f, cost + f * p
        if got > 0:
            avg = cost / got
            self._fill(m, Order(side, avg, got, t, ahead0=0.0), got, t)
            m.cash -= self.prm.take_fee * avg * (1 - avg) * got + self.prm.rebate_per_share * got

    def _settle(self, m, payout, how):
        if m.settled:
            return
        m.settled = True
        for side in ("BUY", "SELL"):
            self.x.send(m.meta["up"], side, None, 0, 0)
        s = self.spot.get(m.meta["asset"])
        bn_up = fair_up(s, m.meta["start"], m.meta["end"], m.meta["end"]) if s else None  # stand-in check
        self.windows.append({"slug": m.meta["slug"], "asset": m.meta["asset"], "dur": m.meta["dur"],
                             "start": m.meta["start"], "pnl": m.cash + m.inv * payout, "inv": m.inv,
                             "payout": payout, "how": how, "bn_up": bn_up})

    def finish(self):
        """Settles windows with no recorded resolution on the Binance TWAP stand-in."""
        for m in self.mk.values():
            s = self.spot.get(m.meta["asset"])
            if not m.settled and s and s.samples and s.samples[-1][0] >= m.meta["end"]:
                fv = fair_up(s, m.meta["start"], m.meta["end"], m.meta["end"])
                if fv is not None:
                    self._settle(m, fv, "binance")
