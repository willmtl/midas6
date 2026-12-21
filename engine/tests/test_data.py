import tempfile
import unittest
from pathlib import Path
from unittest import mock

from engine import data

MS = 86_400_000


class BarsEodhdFillTest(unittest.TestCase):
    def test_days_before_polygon_come_from_eodhd_split_adjusted(self):
        polygon = [{"t": 17_000 * MS, "o": 10, "h": 11, "l": 9, "c": 10, "v": 1}]   # 2016-07-18 (day 17000)
        eod = [{"date": "2016-07-14", "open": 20, "high": 22, "low": 18, "close": 20, "volume": 5},
               {"date": "2016-07-15", "open": 40, "high": 44, "low": 36, "close": 40, "volume": 5}]
        splits = [{"date": "2016-07-15", "split": "2.000000/1.000000"}, {"date": "2020-01-02", "split": "1.000000/2.000000"}]
        eodhd = lambda path, **_: eod if path.startswith("eod/") else splits
        with tempfile.TemporaryDirectory() as d, mock.patch.object(data, "ROOT", Path(d)), \
                mock.patch.object(data, "_polygon", lambda *a, **k: polygon), mock.patch.object(data, "_eodhd", eodhd):
            b = data.bars("XYZ", start="2016-07-01", end="2016-07-20")
        self.assertEqual(list(b.index.strftime("%Y-%m-%d")), ["2016-07-14", "2016-07-15", "2016-07-18"])
        # 2016-07-14: before both splits, ratios 2 and 1/2 cancel; 2016-07-15: only before the 1:2 reverse split
        self.assertEqual(list(b["adj_close"]), [20.0, 80.0, 10.0])
        self.assertEqual(list(b["close"]), [20, 40, 10])

    def test_eodhd_history_of_another_company_is_dropped(self):
        polygon = [{"t": 17_000 * MS, "o": 10, "h": 11, "l": 9, "c": 10, "v": 1}]   # the symbol's holder then
        eod = [{"date": "2016-07-15", "open": 40, "high": 44, "low": 36, "close": 40, "volume": 5},
               {"date": "2016-07-18", "open": 30, "high": 31, "low": 29, "close": 30, "volume": 5}]   # today's holder
        eodhd = lambda path, **_: eod if path.startswith("eod/") else []
        with tempfile.TemporaryDirectory() as d, mock.patch.object(data, "ROOT", Path(d)), \
                mock.patch.object(data, "_polygon", lambda *a, **k: polygon), mock.patch.object(data, "_eodhd", eodhd):
            b = data.bars("XYZ", start="2016-07-01", end="2016-07-20")
        self.assertEqual(list(b["close"]), [10])
