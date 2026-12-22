from django.db import models


class Video(models.Model):
    video_id = models.CharField(max_length=20, primary_key=True)
    week = models.DateField(db_index=True)  # Monday (UTC) of the week it was published
    published_at = models.DateTimeField()
    title = models.TextField()
    description = models.TextField(blank=True)
    transcript = models.TextField(null=True)  # null = not fetched yet, "" = none available
    transcript_lang = models.CharField(max_length=20, blank=True)
    tags = models.TextField(blank=True)  # "|"-separated
    brands = models.JSONField(null=True)  # null = not analyzed yet; [{brand, product, role, sentiment}], see brands command
    main_brand = models.CharField(max_length=200, blank=True, db_index=True)  # brand the whole video is about, "" if none
    main_product = models.CharField(max_length=200, blank=True)
    kind = models.CharField(max_length=20, blank=True)  # review, unboxing, comparison, haul, tutorial, ad, other
    channel = models.TextField()
    views = models.BigIntegerField()  # total views at fetched_at, not views during that week
    fetched_at = models.DateTimeField(auto_now=True)


class Trending(models.Model):
    """A video on a country's YouTube trending list on a given day (our daily snapshot or Kaggle)."""
    video = models.ForeignKey(Video, on_delete=models.CASCADE)
    region = models.CharField(max_length=2)
    date = models.DateField(db_index=True)
    views = models.BigIntegerField()  # total views that day

    class Meta:
        constraints = [models.UniqueConstraint(fields=["video", "region", "date"], name="trending_once_per_day")]


class BackfilledWeek(models.Model):
    """A week backfill already fetched, even if every video was music and none was stored."""
    week = models.DateField(primary_key=True)
