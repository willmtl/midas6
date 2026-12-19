import json
from datetime import date
from unittest import mock

from django.core.management import call_command
from django.test import TestCase

from google_trends.models import QueryBrand, WeekQuery


class QueryBrandsTest(TestCase):
    def test_labels_each_query_once(self):
        for q in ["nike air max", "weather"]:
            WeekQuery.objects.create(week=date(2026, 12, 7), list="rising", query=q, value=100)
        tool = {"type": "tool_use", "input": {"branded": [{"i": 0, "brand": "Nike", "product": "Air Max"}, {"i": 9, "brand": "x", "product": ""}]}}

        def call(url, body=None):
            if body:
                assert body["requests"][0]["params"]["messages"][0]["content"] == "0. nike air max\n1. weather"
                return json.dumps({"id": "b", "processing_status": "ended", "results_url": "r"})
            return json.dumps({"custom_id": "0", "result": {"type": "succeeded", "message": {"content": [tool]}}})

        with mock.patch("google_trends.management.commands.query_brands.call", call):
            call_command("query_brands")
        self.assertEqual(dict(QueryBrand.objects.values_list("query", "brand")), {"nike air max": "Nike", "weather": ""})
