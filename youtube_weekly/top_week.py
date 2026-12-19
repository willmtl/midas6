"""Most-viewed YouTube videos published in the last 7 days (YouTube Data API v3).

Usage: YOUTUBE_API_KEY=... python3 top_week.py [N]   (N <= 50, default 25)
"""
import json, os, sys, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone

API = "https://www.googleapis.com/youtube/v3/"


def get(endpoint, **params):
    params["key"] = os.environ["YOUTUBE_API_KEY"]
    with urllib.request.urlopen(API + endpoint + "?" + urllib.parse.urlencode(params)) as r:
        return json.load(r)


def main(n=25):
    since = (datetime.now(timezone.utc) - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    # search.list costs 100 quota units (10k/day free); videos.list adds real view counts
    ids = [i["id"]["videoId"] for i in get("search", part="id", type="video", order="viewCount",
                                           publishedAfter=since, maxResults=n)["items"]]
    vids = get("videos", part="snippet,statistics", id=",".join(ids))["items"]
    vids.sort(key=lambda v: -int(v["statistics"].get("viewCount", 0)))
    for rank, v in enumerate(vids, 1):
        s = v["snippet"]
        print(f"{rank:>2}. {int(v['statistics'].get('viewCount', 0)):>13,}  {s['channelTitle']} - {s['title']}"
              f"  https://youtu.be/{v['id']}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 25)
