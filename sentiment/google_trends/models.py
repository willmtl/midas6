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
