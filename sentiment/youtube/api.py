import json, os, urllib.parse, urllib.request

API = "https://www.googleapis.com/youtube/v3/"
MUSIC = "10"  # YouTube categoryId for Music, excluded everywhere


def get(endpoint, **params):
    params["key"] = os.environ["YOUTUBE_API_KEY"]
    with urllib.request.urlopen(API + endpoint + "?" + urllib.parse.urlencode(params)) as r:
        return json.load(r)
