import json
from datetime import date, timedelta
from unittest import mock

from django.core.management import call_command
from django.test import TestCase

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
