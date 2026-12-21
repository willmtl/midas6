import unittest
import pandas as pd
from engine.experiments.auditor_scan import deal_flag, paper_net, parse_hit, ticker_on, short_returns, split_error


class AuditorScanTest(unittest.TestCase):
    def test_parse_hit(self):
        h = {"_id": "0001213900-26-116308:x.htm", "_source": {"file_date": "2026-11-03", "ciks": ["0000095572"],
             "display_names": ["KiNRG, Inc.  (BYOP)  (CIK 0000095572)"]}}
        self.assertEqual(parse_hit(h)["ticker"], "BYOP")
        h["_source"]["display_names"] = ["Gone Corp  (CIK 0000000001)"]
        self.assertIsNone(parse_hit(h)["ticker"])

    def test_short_returns(self):
        idx = pd.bdate_range("2026-01-01", periods=200)
        stock = pd.DataFrame({"open": 10.0, "adj_open": 10.0, "adj_close": 10.0, "close": 10.0}, idx)
        stock.loc[idx[6]:, "adj_close"] = 8.0                       # -20% from the entry day (idx[1]) on
        spy = pd.DataFrame({"adj_open": 100.0, "adj_close": 100.0}, idx)
        r = short_returns(stock, spy, "2026-01-01")
        self.assertAlmostEqual(r["short_5"], 0.2)
        self.assertAlmostEqual(r["excess_126"], 0.2)
        self.assertEqual(short_returns(stock, spy, "2025-06-01"), {})   # no bars near the filing

    def test_deal_flag(self):
        self.assertTrue(deal_flag({"sic": "6770", "changes": []}, "2024-01-01"))
        self.assertTrue(deal_flag({"sic": "2834", "changes": ["2024-06-01"]}, "2024-01-01"))
        self.assertFalse(deal_flag({"sic": "2834", "changes": ["2020-06-01"]}, "2024-01-01"))

    def test_split_error(self):
        idx = pd.bdate_range("2026-01-01", periods=5)
        b = pd.DataFrame({"adj_close": [1.0, 1, 10, 10, 10]}, idx)               # 10x on 2026-01-05
        self.assertTrue(split_error(b, ["2026-01-06"]))
        self.assertFalse(split_error(b, []))                                     # a real squeeze stays

    def test_ticker_on(self):
        rows = [("CCXI", "2026-11-05"), ("AGLT", None), ("OLD", "2020-01-01")]
        self.assertEqual(ticker_on(rows, "2026-11-06"), "AGLT")                 # SPAC symbol gone, new one active
        self.assertEqual(ticker_on(rows, "2026-10-01"), "CCXI")
        self.assertEqual(ticker_on(rows, "2019-06-01"), "OLD")                  # delisted name still found
        self.assertIsNone(ticker_on([], "2026-01-01"))


    def test_paper_net(self):
        idx = pd.date_range("2026-01-02", periods=3)
        px = pd.DataFrame({"adj_open": [10.0, 9, 8], "adj_close": [9.0, 8, 5]}, idx)
        spy = pd.DataFrame({"adj_open": [100.0, 100, 100], "adj_close": [100.0, 101, 110]}, idx)
        net, h = paper_net(px, spy, fee=36.5, hold=1)       # stock -20%, SPY +1%, 1 day of fee
        self.assertEqual(h, 1)
        self.assertAlmostEqual(net, 0.01 + 0.2 - 0.001)


if __name__ == "__main__":
    unittest.main()
