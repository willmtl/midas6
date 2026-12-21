import urllib.request
import xml.etree.ElementTree as ET
from datetime import timedelta
from email.utils import parsedate_to_datetime

from django.core.management.base import BaseCommand

from google_trends.models import Search

RSS = "https://trends.google.com/trending/rss?geo=US"
HT = "{https://trends.google.com/trending/rss}"


def traffic(s):  # "200K+" -> 200000
    s = (s or "").rstrip("+").replace(",", "")
    if not s:
        return 0   # item without approx_traffic
    return int(float(s[:-1]) * {"K": 1_000, "M": 1_000_000}[s[-1]]) if s[-1] in "KM" else int(s)


class Command(BaseCommand):
    help = "Store Google Trends' current US trending searches (feed shows ~10, so run often)."

    def handle(self, **opts):
        with urllib.request.urlopen(RSS) as r:
            items = ET.parse(r).findall("channel/item")
        for i in items:
            date = parsedate_to_datetime(i.findtext("pubDate")).date()
            Search.objects.update_or_create(
                query=i.findtext("title"), date=date,
                defaults={"week": date - timedelta(days=date.weekday()),
                          "traffic": traffic(i.findtext(HT + "approx_traffic"))})
        self.stdout.write(f"{len(items)} searches")
