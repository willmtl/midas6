"""Label brands in videos with Claude Haiku via the Message Batches API (half price, results within 24h).

Only videos whose transcript was already fetched (transcript not null), so each video is analyzed once.
shortcut: waits for each batch in-process; if killed mid-wait that batch's results are dropped and re-bought next run.
"""
import json, os, time, urllib.request

from django.core.management.base import BaseCommand

from youtube.models import Video

API = "https://api.anthropic.com/v1/messages/batches"
MODEL = "claude-haiku-5-5"
CHUNK = 5000  # requests per batch, ~60 MB (limit 256 MB)
KINDS = ["review", "unboxing", "comparison", "haul", "tutorial", "ad", "other"]
SYSTEM = ("You label YouTube videos for brand analysis. List every commercial brand or product mentioned "
          "(companies, products, apps, games, films, shows; not people or places unless they are the brand). "
          "role=main only for the one brand the whole video is about (review, unboxing, ad, launch, etc.); "
          "sponsor for a paid sponsorship or ad read; mention otherwise. "
          "sentiment is how the video talks about that brand.")
TOOL = {"name": "label", "description": "Brands in the video", "input_schema": {
    "type": "object", "required": ["brands", "kind"], "properties": {
        "brands": {"type": "array", "items": {"type": "object", "required": ["brand", "product", "role", "sentiment"], "properties": {
            "brand": {"type": "string", "description": "canonical brand name, e.g. Apple"},
            "product": {"type": "string", "description": "specific product, e.g. iPhone 16 Pro, or empty"},
            "role": {"enum": ["main", "sponsor", "mention"]},
            "sentiment": {"enum": ["positive", "neutral", "negative"]}}}},
        "kind": {"enum": KINDS, "description": "format of the video"}}}}


def call(url, body=None):
    req = urllib.request.Request(url, json.dumps(body).encode() if body else None, {
        "x-api-key": os.environ["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01", "content-type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return r.read().decode()


def request(v):
    text = (f"Title: {v.title}\nChannel: {v.channel}\nTags: {v.tags}\n\nDescription:\n{v.description[:3000]}\n\n"
            f"Transcript (start):\n{(v.transcript or '')[:8000]}")
    return {"custom_id": v.video_id, "params": {
        "model": MODEL, "max_tokens": 2048, "system": SYSTEM, "tools": [TOOL],
        "tool_choice": {"type": "tool", "name": "label"}, "messages": [{"role": "user", "content": text}]}}


class Command(BaseCommand):
    help = "Fill Video.brands/main_brand/main_product/kind with Claude Haiku"

    def handle(self, **_):
        while True:
            videos = list(Video.objects.filter(brands__isnull=True, transcript__isnull=False)[:CHUNK])
            if not videos:
                return
            batch = json.loads(call(API, {"requests": [request(v) for v in videos]}))
            self.stdout.write(f"batch {batch['id']}: {len(videos)} videos")
            while batch["processing_status"] != "ended":
                time.sleep(60)
                batch = json.loads(call(f"{API}/{batch['id']}"))
            done = 0
            for line in call(batch["results_url"]).splitlines():
                r = json.loads(line)
                if r["result"]["type"] != "succeeded":
                    continue  # errored/expired: stays null, retried next run
                try:
                    out = next(c["input"] for c in r["result"]["message"]["content"] if c["type"] == "tool_use")
                    main = next((b for b in out["brands"] if b["role"] == "main"), {})
                    brands, kind = out["brands"], out["kind"]
                except (TypeError, KeyError, AttributeError, StopIteration):
                    continue  # malformed or cut-off tool output: stays null, retried next run
                Video.objects.filter(video_id=r["custom_id"]).update(
                    brands=brands, kind=kind, main_brand=main.get("brand", "")[:200],
                    main_product=main.get("product", "")[:200])
                done += 1
            self.stdout.write(f"batch {batch['id']}: {done} labeled")
            if not done:
                return  # whole batch failed: don't loop forever
