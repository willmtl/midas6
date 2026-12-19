from django.db import models


class Video(models.Model):
    video_id = models.CharField(max_length=20, primary_key=True)
    week = models.DateField(db_index=True)  # Monday (UTC) of the week it was published
    published_at = models.DateTimeField()
    title = models.TextField()
    description = models.TextField(blank=True)
    transcript = models.TextField(null=True)  # null = not fetched yet, "" = none available
    transcript_lang = models.CharField(max_length=20, blank=True)
    channel = models.TextField()
    views = models.BigIntegerField()  # total views at fetched_at, not views during that week
    fetched_at = models.DateTimeField(auto_now=True)
