import json
from datetime import date, timedelta
from unittest import mock

from django.core.management import call_command
from django.test import TestCase, TransactionTestCase

from google_trends.models import QueryBrand, WeekQuery


class QueryBrandsTest(TestCase):
    def test_labels_each_query_once(self):
        for q in ["nike air max", "weather"]:
            WeekQuery.objects.create(week=date(2026, 12, 7), list="rising", query=q, value=100)
        tool = {"type": "tool_use", "input": {"branded": [{"query": "Nike Air Max", "brand": "Nike", "product": "Air Max"}, {"query": "not asked", "brand": "x", "product": ""}]}}

        def call(url, body=None):
            if body:
                assert body["requests"][0]["params"]["messages"][0]["content"] == "nike air max\nweather"
                return json.dumps({"id": "b", "processing_status": "ended", "results_url": "r"})
            return json.dumps({"custom_id": "0", "result": {"type": "succeeded", "message": {"content": [tool]}}})

        with mock.patch("google_trends.management.commands.query_brands.call", call):
            call_command("query_brands")
        self.assertEqual(dict(QueryBrand.objects.values_list("query", "brand")), {"nike air max": "Nike", "weather": ""})


class HistoryTest(TestCase):
    def test_each_week_gets_its_related_queries(self):
        def get(path, req, **_):
            items = json.loads(req)
            if path == "explore":  # one RELATED_QUERIES widget per comparison item, in reverse to check matching
                return {"widgets": [{"id": f"RELATED_QUERIES_{i}", "token": "t",
                                     "request": {"restriction": {"time": c["time"]}}} for i, c in enumerate(items["comparisonItem"])][::-1]}
            week = items["restriction"]["time"][:10]
            return {"default": {"rankedList": [{"rankedKeyword": [{"query": f"q {week}", "value": 100}]}, {"rankedKeyword": []}]}}

        with mock.patch("google_trends.api.client", return_value=get), \
                mock.patch("google_trends.management.commands.history.CATEGORIES", {0: "All"}), \
                mock.patch("google_trends.management.commands.history.PAUSE", 0), \
                mock.patch("google_trends.management.commands.history.date") as d:
            d.side_effect = date
            d.today.return_value = date(2004, 2, 9)  # last complete week 2004-02-02: 5 weeks back to 2004-01-05
            call_command("history")
        self.assertEqual(sorted(WeekQuery.objects.values_list("week", "query")),
                         [(date(2004, 1, 5) + timedelta(weeks=i), f"q {date(2004, 1, 5) + timedelta(weeks=i)}") for i in range(5)])


class HistoryProxyTest(TransactionTestCase):  # worker threads write through their own connections
    def test_dead_proxy_is_dropped_and_its_week_retried(self):
        def client(proxy):
            def get(path, req, **_):
                if proxy == "1.1.1.1:80":
                    raise OSError("dead proxy")
                if path == "explore":
                    return {"widgets": [{"id": "RELATED_QUERIES", "token": "t", "request": json.loads(req)}]}
                week = json.loads(req)["comparisonItem"][0]["time"][:10]
                return {"default": {"rankedList": [{"rankedKeyword": [{"query": f"q {week}", "value": 100}]}, {"rankedKeyword": []}]}}
            return get

        listing = mock.MagicMock()
        listing.__enter__.return_value.read.return_value = b"1.1.1.1:80\n<script>\n2.2.2.2:80\n"
        with mock.patch("google_trends.api.client", side_effect=client), \
                mock.patch("urllib.request.urlopen", return_value=listing), \
                mock.patch("google_trends.management.commands.history.CATEGORIES", {0: "All"}), \
                mock.patch("google_trends.management.commands.history.PAUSE", 0), \
                mock.patch("google_trends.management.commands.history.date") as d:
            d.side_effect = date
            d.today.return_value = date(2004, 2, 9)
            call_command("history", proxies=1)
        self.assertEqual(WeekQuery.objects.count(), 5)


class VideoBrandSpreadTest(TestCase):
    def test_share_of_video(self):
        from youtube.management.commands.brands import spread
        t = "nike shoes " + "x" * 980 + " talk about nike"   # 1000 chars: nike in the first and last tenth
        self.assertEqual(spread({"brand": "Nike", "product": ""}, t), {"count": 2, "share": 0.2})
        self.assertEqual(spread({"brand": "Apple", "product": ""}, t)["count"], 0)
        self.assertEqual(spread({"brand": "Yahoo!", "product": ""}, "i use yahoo! daily")["count"], 1)   # \b misses names ending in a symbol
        self.assertEqual(spread({"brand": "Nike", "product": ""}, ""), {})   # no transcript: unknown, not 0


class IsMusicTest(TestCase):
    def test_music_outside_music_category(self):
        from youtube.api import is_music
        self.assertTrue(is_music("YG - Sign Language (Official Video)", "YG"))
        self.assertTrue(is_music("LANDREW (Official Music Video)", "Andrew Davila"))
        self.assertTrue(is_music("Anything", "TaylorSwiftVEVO"))
        self.assertFalse(is_music("WHY SML GOT SWATTED!!! (Official Video)", "Lance Thirtyacre"))
        self.assertFalse(is_music("REACTING TO SIDEMEN - CHRISTMAS DRILLINGS (OFFICIAL VIDEO)", "SidemenReacts"))
        self.assertFalse(is_music("iPhone 16 Pro review", "MKBHD"))


class BrandTickersTest(TestCase):
    def test_unknown_brand_saved_once(self):
        from google_trends.models import BrandTicker
        QueryBrand.objects.bulk_create([QueryBrand(query="nike shoes", brand="Nike"), QueryBrand(query="xyz", brand="Xyzzy")])
        answer = {"stop_reason": "tool_use", "content": [{"type": "tool_use", "input": {"brands": [
            {"brand": "Nike", "owners": [{"from": "2004-01-01", "ticker": "nke", "company": "Nike"}]}]}}]}
        call = mock.Mock(return_value=json.dumps(answer))
        with mock.patch("google_trends.management.commands.brand_tickers.call", call):
            call_command("brand_tickers")
            call_command("brand_tickers")   # nothing left to ask
        self.assertEqual(call.call_count, 1)
        self.assertEqual(dict(BrandTicker.objects.values_list("brand", "ticker")), {"Nike": "NKE", "Xyzzy": ""})
        self.assertEqual(BrandTicker.objects.get(brand="Xyzzy").owners, [])


class SpikeWhyTest(TransactionTestCase):  # the fetch runs in worker threads with their own connections
    def test_fetch_then_label(self):
        from google_trends.models import SpikeWhy
        SpikeWhy.objects.create(query="chipotle", week=date(2015, 11, 2), brand="Chipotle", grp="failure")
        widget = {"RELATED_QUERIES": {"request": {}, "token": "t"}}
        ranked = {"default": {"rankedList": [{"rankedKeyword": [{"query": "chipotle menu", "formattedValue": "100"}]},
                                             {"rankedKeyword": [{"query": "chipotle e coli", "formattedValue": "Breakout"}]}]}}
        result = {"custom_id": "1", "result": {"type": "succeeded", "message": {"content": [
            {"type": "tool_use", "input": {"reason": "recall_safety", "why": "E. coli outbreak"}}]}}}
        result["custom_id"] = str(SpikeWhy.objects.get().pk)

        def call(url, body=None):
            if body:
                self.assertIn("chipotle e coli", body["requests"][0]["params"]["messages"][0]["content"])
                return json.dumps({"id": "b", "processing_status": "ended", "results_url": "r"})
            return json.dumps(result)
        with mock.patch("google_trends.api.client", return_value=lambda path, **_: ranked), \
                mock.patch("google_trends.api.widgets", return_value=widget), \
                mock.patch("google_trends.management.commands.spike_why.call", call):
            call_command("spike_why", threads=1)
        s = SpikeWhy.objects.get()
        self.assertEqual((s.related["rising"], s.reason, s.why), ([["chipotle e coli", "Breakout"]], "recall_safety", "E. coli outbreak"))


class SpikeDayTest(TransactionTestCase):  # the fetch runs in worker threads with their own connections
    def test_daily(self):
        from google_trends.models import SpikeDay
        SpikeDay.objects.create(query="chipotle", week=date(2015, 11, 2))
        points = {"default": {"timelineData": [{"time": "1446422400", "value": [100]}, {"time": "1446508800", "value": [40]}]}}
        with mock.patch("google_trends.api.client", return_value=lambda path, **_: points), \
                mock.patch("google_trends.api.widgets", return_value={"TIMESERIES": {"request": {}, "token": "t"}}):
            call_command("spike_day", threads=1)
        self.assertEqual(SpikeDay.objects.get().daily, {"2015-11-02": 100, "2015-11-03": 40})
