import unittest

from mm import Book, Engine, Market, Params, SimExchange, Spot, fair_up, quotes


class QueueTest(unittest.TestCase):
    def test_fifo_queue(self):
        x, b = SimExchange(lat_ms=100), Book()
        b.snapshot([[0.50, 300]], [[0.53, 100]])
        x.send("u", "BUY", 0.50, 50, t=0)
        x.tick("u", b, 50)
        self.assertEqual(x.on_trade("u", 0.50, 100, "SELL", 60), [])  # not live yet
        x.tick("u", b, 100)
        self.assertEqual(x.resting("u", "BUY").ahead, 300)
        x.on_level("u", "BUY", 0.50, 250)                               # a cancel ahead of us... or behind
        self.assertEqual(x.resting("u", "BUY").ahead, 250)
        self.assertEqual(x.on_trade("u", 0.50, 200, "SELL", 200), [])   # 50 still ahead
        (o, f), = x.on_trade("u", 0.50, 80, "SELL", 300)
        self.assertEqual(f, 30)
        (o, f), = x.on_trade("u", 0.49, 100, "SELL", 400)               # traded through us: rest fills
        self.assertEqual(f, 20)

    def test_cancel_latency(self):
        x, b = SimExchange(lat_ms=100), Book()
        x.send("u", "SELL", 0.60, 10, t=0)
        x.tick("u", b, 100)
        x.send("u", "SELL", None, 0, t=150)
        self.assertEqual(len(x.on_trade("u", 0.60, 10, "BUY", 200)), 1)  # cancel not landed yet


class FairTest(unittest.TestCase):
    def spot(self):
        s = Spot(300)
        for sec in range(0, 200):
            s.update(sec * 1000, 100.0 * (1.0001 if sec % 2 else 1.0))
        return s

    def test_at_the_money_near_half(self):
        s = self.spot()
        p = fair_up(s, start=100, end=400, now_s=199)
        self.assertTrue(0.3 < p < 0.7, p)

    def test_settled_side(self):
        s = self.spot()
        s.update(200_000, 101.0)
        self.assertGreater(fair_up(s, start=100, end=400, now_s=200), 0.9)  # the jump itself also lifts the vol estimate

    def test_quotes_skew_and_post_only(self):
        b = Book()
        b.snapshot([[0.48, 10]], [[0.50, 10]])
        q = quotes(Params(), fv=0.50, inv=250, book=b, tick=0.01, cur={})
        self.assertLess(q["BUY"][0], 0.48 + 1e-9)
        self.assertGreater(q["SELL"][0], 0.48)                          # never crosses the bid
        self.assertLess(q["BUY"][1], q["SELL"][1])                      # long: buy less, sell more


class PullTest(unittest.TestCase):
    def test_jump_cancels_and_holds(self):
        x = SimExchange(0)
        eng = Engine(Params(pull_bps=5, pull_ms=1000), x)
        eng.on(0, "mk", {"up": "u", "asset": "btc", "slug": "s", "start": 0, "end": 300})
        x.send("u", "BUY", 0.5, 10, 0)
        eng.on(10, "bn", ["btcusdt", 100.0, 100.0])
        eng.on(20, "bn", ["btcusdt", 100.02, 100.02])  # 2 bp: no pull
        self.assertIsNotNone(x.resting("u", "BUY"))
        eng.on(30, "bn", ["btcusdt", 100.1, 100.1])    # 10 bp: pull
        self.assertIsNone(x.resting("u", "BUY"))
        self.assertEqual(eng.pull["btc"], 1030)


class TakeTest(unittest.TestCase):
    def test_take_fills_book_at_landing_up_to_limit(self):
        eng = Engine(Params(take_edge=0.02, take_fee=0.0, lat_ms=10), SimExchange(10))
        m = Market({"up": "u", "asset": "btc", "slug": "s", "start": 0, "end": 300})
        m.book.snapshot([[0.48, 100]], [[0.50, 30], [0.51, 100]])
        eng._take(m, 0, 0.55)
        self.assertEqual(m.take, ("BUY", 0.50, 50.0, 60))  # 10 ms latency + 50 ms taker delay
        m.book.update([[0.50, 20, "SELL"]])  # someone took 10 first
        eng._exec(m, 60)
        self.assertEqual((m.inv, round(m.cash, 6)), (20.0, -10.0))  # 0.51 is past the limit: killed
        eng._take(m, 500, 0.55)
        self.assertIsNone(m.take)  # cooldown


if __name__ == "__main__":
    unittest.main()
