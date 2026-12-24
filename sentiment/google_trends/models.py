from django.db import models


class Search(models.Model):
    """A trending US search from Google Trends' daily feed."""
    query = models.CharField(max_length=300)
    date = models.DateField()
    week = models.DateField(db_index=True)  # Monday of date
    traffic = models.IntegerField()  # approx searches, lower bound ("200K+")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["query", "date"], name="search_once_per_day")]


class Interest(models.Model):
    """Weekly US search interest (0-100, relative to the term's 5-year peak)."""
    term = models.CharField(max_length=200)
    week = models.DateField()
    value = models.IntegerField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["term", "week"], name="interest_once_per_week")]


class WeekQuery(models.Model):
    """Google Trends' top and rising US searches of a week (history back to 2004)."""
    week = models.DateField(db_index=True)  # Monday; the week searched is Monday-Sunday
    category = models.IntegerField(default=0)  # Google Trends category id, 0 = all searches
    list = models.CharField(max_length=10)  # "top": value is volume 0-100 vs the week's #1; "rising": value is growth % ("Breakout" > 5000); "none": week had no data
    query = models.CharField(max_length=300)
    value = models.IntegerField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["week", "category", "list", "query"], name="week_query_once")]


class QueryBrand(models.Model):
    """Brand a search query is about (Claude Haiku); brand "" = no brand. One row per distinct query."""
    query = models.CharField(max_length=300, primary_key=True)
    brand = models.CharField(max_length=200, blank=True, db_index=True)
    product = models.CharField(max_length=200, blank=True)


class BrandTicker(models.Model):
    """US stock ticker of the brand's parent company (Claude Haiku); ticker "" = private or not US-listed."""
    brand = models.CharField(max_length=200, primary_key=True)
    ticker = models.CharField(max_length=10, blank=True)
    company = models.CharField(max_length=200, blank=True)
    # owner per period since 2004, oldest first: [{"from": "2017-06-13", "ticker": "VZ", "company": "Verizon"}, ...];
    # ticker "" while private or not US-traded. Each period runs until the next one's "from".
    owners = models.JSONField(default=list)


class SpikeWhy(models.Model):
    """Why a rising query spiked: Trends' rising related queries around the spike week, and a reason label (Claude
    Haiku). Rows are queued by engine/experiments/brand_successes.py (grp: success / failure / middle at 60d)."""
    query = models.CharField(max_length=300)
    week = models.DateField()
    brand = models.CharField(max_length=200)
    grp = models.CharField(max_length=10)
    related = models.JSONField(null=True)  # [[query, rise], ...]; null = not fetched yet
    reason = models.CharField(max_length=20, blank=True)
    why = models.CharField(max_length=300, blank=True)  # one-line event, e.g. "E. coli outbreak at Chipotle stores"

    class Meta:
        unique_together = [("query", "week")]


class SpikeDay(models.Model):
    """Daily Trends interest of a spiking query, 30 days before to 37 days after its spike week, to find the spike
    day. Rows are queued by engine/experiments/spike_day_entry.py."""
    query = models.CharField(max_length=300)
    week = models.DateField()
    daily = models.JSONField(null=True)  # {"YYYY-MM-DD": 0-100}; null = not fetched yet

    class Meta:
        unique_together = [("query", "week")]
