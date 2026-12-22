"""Label brands in videos with Claude Haiku via the Message Batches API (half price, results within 24h).

Only videos whose transcript was already fetched (transcript not null), so each video is analyzed once.
shortcut: waits for each batch in-process; if killed mid-wait that batch's results are dropped and re-bought next run.
"""
import json, os, re, time, urllib.error, urllib.request

from django.core.management.base import BaseCommand

from youtube.models import Video

API = "https://api.anthropic.com/v1/messages/batches"
MODEL = "claude-haiku-5-5"
CHUNK = 500  # requests per batch: full transcripts reach ~400 KB each (batch limit 256 MB)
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


def spread(b, t, slices=10):
    """Mentions of the brand (or its product) in the FULL transcript, and the share of the video's tenths they fall in:
    ~1.0 = the video is about it, 0.1 = said once."""
    if not t:
        return {}  # no transcript: unknown, not "never said"
    names = "|".join(re.escape(x.lower()) for x in (b["brand"], b["product"]) if x)
    tl = t.lower()   # lower() can change length (e.g. "İ"): positions and length from the same string
    hits = [m.start() for m in re.finditer(rf"(?<!\w)(?:{names})(?!\w)", tl)] if names else []
    return {"count": len(hits), "share": len({h * slices // len(tl) for h in hits}) / slices}


def request(v):
    text = (f"Title: {v.title}\nChannel: {v.channel}\nTags: {v.tags}\n\nDescription:\n{v.description[:3000]}\n\n"
            f"Full transcript:\n{(v.transcript or '')[:400_000]}")   # ~100k tokens: a 10-hour stream at most
    return {"custom_id": v.video_id, "params": {
        "model": MODEL, "max_tokens": 4096, "system": SYSTEM, "tools": [TOOL],
        "tool_choice": {"type": "tool", "name": "label"}, "messages": [{"role": "user", "content": text}]}}


class Command(BaseCommand):
    help = "Fill Video.brands/main_brand/main_product/kind with Claude Haiku"

    def add_arguments(self, parser):
        parser.add_argument("--batch", help="collect an already-bought batch (e.g. after a crash) before buying new ones")

    def handle(self, batch=None, **_):
        failed = set()  # this run's failures: not bought again in the next batch, retried next run
        while True:
            if batch:
                batch = json.loads(call(f"{API}/{batch}"))
            else:
                videos = list(Video.objects.filter(brands__isnull=True, transcript__isnull=False).exclude(video_id__in=failed)[:CHUNK])
                if not videos:
                    return
                batch = json.loads(call(API, {"requests": [request(v) for v in videos]}))
                self.stdout.write(f"batch {batch['id']}: {len(videos)} videos")
            while batch["processing_status"] != "ended":
                time.sleep(60)
                try:
                    batch = json.loads(call(f"{API}/{batch['id']}"))
                except urllib.error.URLError as e:   # network blip: the paid batch is still there, keep waiting
                    self.stderr.write(f"poll {batch['id']}: {e}")
            done = 0
            for line in call(batch["results_url"]).splitlines():
                r = json.loads(line)
                failed.add(r["custom_id"])
                if r["result"]["type"] != "succeeded" or r["result"]["message"].get("stop_reason") == "max_tokens":
                    continue  # errored/expired/cut off: stays null, retried next run
                try:
                    out = next(c["input"] for c in r["result"]["message"]["content"] if c["type"] == "tool_use")
                    brands = out.get("brands")
                    brands = json.loads(brands) if isinstance(brands, str) else brands   # Haiku sometimes sends the list as text
                    brands = [b for b in brands if isinstance(b, dict) and b.get("brand") and isinstance(b["brand"], str)]
                except (TypeError, ValueError, KeyError, AttributeError, StopIteration):
                    continue  # malformed or cut-off tool output: stays null, retried next run
                t = Video.objects.values_list("transcript", flat=True).get(video_id=r["custom_id"]) or ""
                out["brands"] = [{**b, **spread({"product": "", **b}, t)} for b in brands]
                main = next((b for b in out["brands"] if b.get("role") == "main"), {})
                Video.objects.filter(video_id=r["custom_id"]).update(
                    brands=out["brands"], kind=str(out.get("kind") or "")[:20], main_brand=str(main.get("brand") or "")[:200],
                    main_product=str(main.get("product") or "")[:200])   # Haiku sometimes sends null
                failed.discard(r["custom_id"])
                done += 1
            self.stdout.write(f"batch {batch['id']}: {done} labeled")
            batch = None
            if not done:
                return  # whole batch failed: don't loop forever
